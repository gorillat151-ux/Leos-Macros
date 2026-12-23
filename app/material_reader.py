"""Screen-only material recognition. All screenshots remain in memory."""
import re
from concurrent.futures import ThreadPoolExecutor

from PyQt6.QtCore import Qt, QRect, QPoint
from PyQt6.QtGui import QImage, QPainter, QColor, QPen
from PyQt6.QtWidgets import QWidget

MAX_MATERIALS = 500


def parse_result(result):
    candidates = []
    for _, text, score in result or []:
        text = str(text).strip()
        if text.casefold() in {"max", "maximum"} and float(score) >= 0.45:
            candidates.append((float(score), MAX_MATERIALS))
        if re.fullmatch(r"[0-9]{1,4}", text) and float(score) >= 0.65:
            # Fortnite's material cap is 500. OCR sometimes reads HUD digits
            # as values such as 9053 or 9999, which otherwise inflate builds.
            candidates.append((float(score), min(int(text), MAX_MATERIALS)))
    return max(candidates)[1] if candidates else None


class RegionPicker(QWidget):
    def __init__(self, screen, finished):
        super().__init__()
        self.screen = screen
        # Capture before opening the picker so the game HUD stays visible.
        self.snapshot = screen.grabWindow(0)
        self.finished = finished
        self.regions = []
        self.start = None
        self.selection = QRect()
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
        self.setGeometry(screen.geometry())
        self.showFullScreen()
        self.activateWindow()

    def paintEvent(self, event):
        p = QPainter(self)
        if not self.snapshot.isNull():
            p.drawPixmap(self.rect(), self.snapshot)
        else:
            p.fillRect(self.rect(), QColor("#18212e"))
        for x, y, w, h in self.regions:
            p.setPen(QPen(QColor("#52dbc2"), 2))
            p.drawRect(int(x*self.width()), int(y*self.height()),
                       int(w*self.width()), int(h*self.height()))
        p.setPen(QPen(QColor("#52dbc2"), 2))
        p.drawRect(self.selection)
        p.setPen(QColor("white"))
        name = ("Holz", "Stein", "Metall")[min(len(self.regions), 2)]
        p.fillRect(10, 10, 450, 42, QColor("#18212e"))
        p.drawText(20, 36, f"{name}: Zahl mit Maus markieren · Esc = Abbruch")

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.start = event.position().toPoint()

    def mouseMoveEvent(self, event):
        if self.start is not None:
            self.selection = QRect(self.start, event.position().toPoint()).normalized()
            self.update()

    def mouseReleaseEvent(self, event):
        if self.start is None:
            return
        r = QRect(self.start, event.position().toPoint()).normalized().intersected(self.rect_widget())
        self.start = None
        self.selection = QRect()
        if r.width() < 5 or r.height() < 5:
            self.update()
            return
        self.regions.append([r.x()/self.width(), r.y()/self.height(),
                             r.width()/self.width(), r.height()/self.height()])
        if len(self.regions) == 3:
            self.hide()
            self.finished(self.regions)
            self.deleteLater()
        else:
            self.update()

    def rect_widget(self):
        return QWidget.rect(self)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.hide()
            self.finished(None)
            self.deleteLater()


class MaterialReader:
    def __init__(self):
        self.pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix="materials")
        self.future = None
        self.engine = None
        self.detector = None
        self.regions = []
        self.values = (0, 0, 0)
        self.last_read = [0, 0, 0]
        self.misses = [0, 0, 0]
        self.error = None
        self.status = "Set screen regions"

    def configure(self, regions):
        if self.future is not None:
            self.future.cancel()
            self.future = None
        self.regions = regions
        self.values = (0, 0, 0)
        self.last_read = [0, 0, 0]
        self.misses = [0, 0, 0]
        self.error = None
        self.status = "Waiting for screen capture"

    def recognize(self, crops):
        import cv2
        if self.engine is None:
            from rapidocr_onnxruntime import RapidOCR
            self.engine = RapidOCR(use_angle_cls=False, use_text_det=False)
        values = []
        for crop in crops:
            height, width = crop.shape[:2]
            scale = min(4, max(1, 64 / max(1, height)))
            enlarged = cv2.resize(crop, None, fx=scale, fy=scale,
                                  interpolation=cv2.INTER_CUBIC)
            value = parse_result(self.engine(enlarged)[0])
            if value is None:
                if self.detector is None:
                    from rapidocr_onnxruntime import RapidOCR
                    self.detector = RapidOCR(use_angle_cls=False)
                value = parse_result(self.detector(enlarged)[0])
            if value is None:
                # A selected area may contain the material icon as well as
                # the number. Find groups of bright, horizontally aligned
                # glyphs and recognize those smaller crops separately.
                gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)
                hsv = cv2.cvtColor(crop, cv2.COLOR_BGR2HSV)
                mask = cv2.inRange(hsv, (0, 0, 170), (179, 110, 255))
                mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE,
                                       cv2.getStructuringElement(cv2.MORPH_RECT, (7, 2)))
                contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
                boxes = sorted((cv2.boundingRect(c) for c in contours),
                               key=lambda b: b[2]*b[3], reverse=True)
                for x, y, w, h in boxes[:5]:
                    if h < 8 or w < 8 or w/h < 0.65 or h > height*0.9:
                        continue
                    part = crop[max(0,y-3):min(height,y+h+3),
                                max(0,x-3):min(width,x+w+3)]
                    part = cv2.resize(part, None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC)
                    value = parse_result(self.engine(part)[0])
                    if value is not None:
                        break
            values.append(value)
        return tuple(values)

    def poll(self, screen, capture, game_window=None):
        if self.future is not None and self.future.done():
            try:
                values = self.future.result()
                self.error = None
                missing = []
                for index, value in enumerate(values):
                    if value is None:
                        self.misses[index] += 1
                        missing.append(("Holz", "Stein", "Metall")[index])
                        if self.misses[index] >= 2:
                            self.last_read[index] = 0
                    else:
                        self.last_read[index] = value
                        self.misses[index] = 0
                self.values = tuple(self.last_read)
                if missing:
                    self.status = "OCR-Aussetzer: " + ", ".join(missing)
                    if any(self.misses[index] == 1 for index, value in enumerate(values)
                           if value is None):
                        self.status += " · letzter Wert bleibt kurz sichtbar"
                    if all(self.misses[index] >= 2 for index, value in enumerate(values)
                           if value is None):
                        self.status += " · nicht erkannte Werte sind 0"
                else:
                    self.status = "Erkennung aktiv"
            except Exception as exc:
                self.error = str(exc)
                self.misses = [0, 0, 0]
                self.last_read = [0, 0, 0]
                self.values = (0, 0, 0)
                self.status = "OCR-Fehler, Builds auf 0 gesetzt: " + str(exc)
            self.future = None
        if not self.regions:
            self.values = (0, 0, 0)
            self.status = "Keine Bildschirmbereiche festgelegt"
            return
        if not game_window:
            if self.future is not None:
                self.future.cancel()
                self.future = None
            self.last_read = [0, 0, 0]
            self.misses = [0, 0, 0]
            self.values = (0, 0, 0)
            self.status = "Fortnite ist nicht im Vordergrund"
            return
        if not capture:
            return
        if self.future is not None:
            return
        import numpy as np
        pix = screen.grabWindow(game_window)
        if pix.isNull():
            self.last_read = [0, 0, 0]
            self.misses = [0, 0, 0]
            self.values = (0, 0, 0)
            self.status = "Bildschirmaufnahme fehlgeschlagen"
            return
        image = pix.toImage().convertToFormat(QImage.Format.Format_RGB888)
        ptr = image.bits()
        ptr.setsize(image.sizeInBytes())
        rgb = np.frombuffer(ptr, dtype=np.uint8).reshape(image.height(), image.bytesPerLine())
        rgb = rgb[:, :image.width()*3].reshape(image.height(), image.width(), 3)
        crops = []
        for x, y, w, h in self.regions:
            left, top = int(x*image.width()), int(y*image.height())
            right, bottom = int((x+w)*image.width()), int((y+h)*image.height())
            crop = rgb[top:bottom, left:right]
            if not crop.size:
                self.last_read = [0, 0, 0]
                self.misses = [0, 0, 0]
                self.values = (0, 0, 0)
                self.status = "Materialbereich nicht im Bild, Builds auf 0 gesetzt"
                return
            crops.append(crop[:, :, ::-1].copy())
        self.future = self.pool.submit(self.recognize, crops)

    def close(self):
        self.pool.shutdown(wait=False, cancel_futures=True)
