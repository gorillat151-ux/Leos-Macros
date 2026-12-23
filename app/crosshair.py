"""Lightweight Custom Crosshair Overlay + Designer."""

from __future__ import annotations

import json
import math
from pathlib import Path

from PyQt6.QtCore import Qt, QPointF, QRect, pyqtSignal
from PyQt6.QtGui import QColor, QPainter, QPen, QBrush, QPixmap
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QFormLayout, QLabel, QComboBox,
    QSpinBox, QSlider, QPushButton, QColorDialog, QCheckBox, QGroupBox,
    QFileDialog, QMessageBox,
)

SHAPES = (
    "Cross",
    "Dot",
    "Circle",
    "Cross + Dot",
    "T-Shape",
    "Plus Thin",
    "Chevron",
)

DEFAULT_CROSSHAIR = {
    "enabled": False,
    "shape": "Cross",
    "size": 12,
    "thickness": 2,
    "gap": 4,
    "outline": True,
    "outline_thickness": 1,
    "outline_color": "#000000",
    "color": "#00FF88",
    "opacity": 0.95,
    "center_dot": True,
    "center_dot_size": 2,
    "rotation": 0,
    "offset_x": 0,
    "offset_y": 14,
}


def draw_crosshair(painter: QPainter, cx: float, cy: float, cfg: dict):
    size = cfg["size"]
    thick = cfg["thickness"]
    gap = cfg["gap"]
    outline = cfg["outline"]
    ol_thick = cfg["outline_thickness"]
    color = QColor(cfg["color"])
    color.setAlphaF(max(0.0, min(1.0, cfg["opacity"])))
    ol_color = QColor(cfg["outline_color"])
    ol_color.setAlphaF(color.alphaF())
    shape = cfg["shape"]
    rot = cfg["rotation"]
    center_dot = cfg.get("center_dot", True)
    dot_size = cfg.get("center_dot_size", 2)

    painter.save()
    painter.translate(cx + cfg.get("offset_x", 0), cy + cfg.get("offset_y", 0))
    if rot:
        painter.rotate(rot)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

    def set_pen(c: QColor, w: float):
        pen = QPen(c)
        pen.setWidthF(w)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)

    def line(x1, y1, x2, y2, c, w):
        set_pen(c, w)
        painter.drawLine(QPointF(x1, y1), QPointF(x2, y2))

    def circle(r, c, w, fill=False):
        if fill:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QBrush(c))
        else:
            set_pen(c, w)
            painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawEllipse(QPointF(0, 0), r, r)

    if outline and ol_thick > 0:
        ot = thick + ol_thick * 2
        if shape in ("Cross", "Cross + Dot", "Plus Thin", "T-Shape"):
            line(-size - gap, 0, -gap, 0, ol_color, ot)
            line(gap, 0, size + gap, 0, ol_color, ot)
            if shape == "T-Shape":
                line(0, -size - gap, 0, -gap, ol_color, ot)
            else:
                line(0, -size - gap, 0, -gap, ol_color, ot)
                line(0, gap, 0, size + gap, ol_color, ot)
        elif shape == "Circle":
            circle(size, ol_color, ot)
        elif shape == "Chevron":
            line(-size, size * 0.6, 0, -size * 0.4, ol_color, ot)
            line(0, -size * 0.4, size, size * 0.6, ol_color, ot)

    if shape in ("Cross", "Cross + Dot", "Plus Thin"):
        t = 1 if shape == "Plus Thin" else thick
        line(-size - gap, 0, -gap, 0, color, t)
        line(gap, 0, size + gap, 0, color, t)
        line(0, -size - gap, 0, -gap, color, t)
        line(0, gap, 0, size + gap, color, t)
    elif shape == "T-Shape":
        line(-size - gap, 0, size + gap, 0, color, thick)
        line(0, -size - gap, 0, -gap, color, thick)
    elif shape == "Dot":
        circle(max(1, size * 0.35), color, 0, fill=True)
    elif shape == "Circle":
        circle(size, color, thick)
    elif shape == "Chevron":
        line(-size, size * 0.6, 0, -size * 0.4, color, thick)
        line(0, -size * 0.4, size, size * 0.6, color, thick)

    if center_dot and shape in ("Cross", "Cross + Dot", "Plus Thin", "T-Shape", "Chevron"):
        r = max(1, dot_size)
        if outline and ol_thick > 0:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QBrush(ol_color))
            painter.drawEllipse(QPointF(0, 0), r + ol_thick, r + ol_thick)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(color))
        painter.drawEllipse(QPointF(0, 0), r, r)

    painter.restore()


class CrosshairOverlay(QWidget):
    """Minimal always-on-top, click-through overlay. Redraws only on config change."""

    def __init__(self):
        super().__init__()
        self.cfg = DEFAULT_CROSSHAIR.copy()
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
            | Qt.WindowType.WindowTransparentForInput
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

    def apply(self, cfg: dict):
        updated = {**DEFAULT_CROSSHAIR, **cfg}
        if updated == self.cfg and self.isVisible() == bool(updated["enabled"]):
            return
        self.cfg = updated
        if not self.cfg.get("enabled", False):
            self.hide()
            return
        screen = self.screen()
        if screen is None:
            from PyQt6.QtWidgets import QApplication
            screen = QApplication.primaryScreen()
        area = screen.geometry()
        # Bound the translucent window around the drawing, including rotation
        # and pen widths. Offsets move the window itself.
        extent = (self.cfg["size"] + self.cfg["gap"]
                  + self.cfg["thickness"] + 2 * self.cfg["outline_thickness"]
                  + self.cfg["center_dot_size"])
        radius = math.ceil(math.sqrt(2) * extent) + 4
        cx = area.x() + area.width() // 2 + self.cfg["offset_x"]
        cy = area.y() + area.height() // 2 + self.cfg["offset_y"]
        self.setGeometry(QRect(cx - radius, cy - radius, 2 * radius, 2 * radius))
        self.show()
        self.update()

    def paintEvent(self, _event):
        if not self.cfg.get("enabled", False):
            return
        p = QPainter(self)
        local_cfg = {**self.cfg, "offset_x": 0, "offset_y": 0}
        draw_crosshair(p, self.width() / 2, self.height() / 2, local_cfg)
        p.end()


class CrosshairPreview(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.cfg = DEFAULT_CROSSHAIR.copy()
        self.setFixedSize(220, 220)
        self.setStyleSheet("background: #101b24; border: 1px solid #354b59; border-radius: 8px;")

    def set_config(self, cfg: dict):
        self.cfg = {**DEFAULT_CROSSHAIR, **cfg}
        self.update()

    def paintEvent(self, _event):
        p = QPainter(self)
        p.fillRect(self.rect(), QColor("#101b24"))
        pen = QPen(QColor("#263b48"))
        pen.setWidth(1)
        p.setPen(pen)
        for x in range(0, self.width(), 20):
            p.drawLine(x, 0, x, self.height())
        for y in range(0, self.height(), 20):
            p.drawLine(0, y, self.width(), y)
        draw_crosshair(p, self.width() / 2, self.height() / 2, self.cfg)
        p.end()


class ColorButton(QPushButton):
    colorChanged = pyqtSignal(str)

    def __init__(self, color="#00FF88", parent=None):
        super().__init__(parent)
        self._color = color
        self.setFixedSize(36, 28)
        self.clicked.connect(self._pick)
        self._update_style()

    def color(self) -> str:
        return self._color

    def setColor(self, c: str):
        self._color = c
        self._update_style()

    def _update_style(self):
        self.setStyleSheet(
            f"QPushButton {{ background: {self._color}; border: 2px solid #555; border-radius: 4px; }}"
            f"QPushButton:hover {{ border-color: #aaa; }}"
        )

    def _pick(self):
        col = QColorDialog.getColor(QColor(self._color), self, "Farbe wählen")
        if col.isValid():
            self._color = col.name()
            self._update_style()
            self.colorChanged.emit(self._color)


class CrosshairDesigner(QWidget):
    configChanged = pyqtSignal(dict)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._build_ui()
        self._load_into_ui(DEFAULT_CROSSHAIR.copy())

    def _build_ui(self):
        root = QHBoxLayout(self)
        root.setContentsMargins(16, 16, 16, 16)
        root.setSpacing(18)

        left = QVBoxLayout()
        left.setSpacing(8)

        self.enabled = QCheckBox("Crosshair aktiv")
        self.enabled.toggled.connect(self._emit)
        left.addWidget(self.enabled)

        form = QFormLayout()
        form.setSpacing(6)
        self.shape = QComboBox()
        self.shape.addItems(SHAPES)
        self.shape.currentTextChanged.connect(self._emit)
        form.addRow("Form", self.shape)

        self.size = self._spin(1, 80, 12)
        form.addRow("Größe", self.size)
        self.thickness = self._spin(1, 20, 2)
        form.addRow("Dicke", self.thickness)
        self.gap = self._spin(0, 40, 4)
        form.addRow("Gap", self.gap)
        self.rotation = self._spin(0, 359, 0)
        form.addRow("Rotation °", self.rotation)
        left.addLayout(form)

        colors = QGroupBox("Farben")
        cf = QFormLayout(colors)
        self.color_btn = ColorButton("#00FF88")
        self.color_btn.colorChanged.connect(self._emit)
        cf.addRow("Hauptfarbe", self.color_btn)
        self.outline = QCheckBox("Outline")
        self.outline.toggled.connect(self._emit)
        cf.addRow(self.outline)
        self.outline_thickness = self._spin(1, 8, 1)
        cf.addRow("Outline Dicke", self.outline_thickness)
        self.outline_color_btn = ColorButton("#000000")
        self.outline_color_btn.colorChanged.connect(self._emit)
        cf.addRow("Outline Farbe", self.outline_color_btn)
        left.addWidget(colors)

        extra = QGroupBox("Extra")
        ef = QFormLayout(extra)
        self.opacity = QSlider(Qt.Orientation.Horizontal)
        self.opacity.setRange(10, 100)
        self.opacity.setValue(95)
        self.opacity.valueChanged.connect(self._emit)
        self.opacity_lbl = QLabel("95 %")
        op_row = QHBoxLayout()
        op_row.addWidget(self.opacity)
        op_row.addWidget(self.opacity_lbl)
        ef.addRow("Opacity", op_row)
        self.center_dot = QCheckBox("Center Dot")
        self.center_dot.setChecked(True)
        self.center_dot.toggled.connect(self._emit)
        ef.addRow(self.center_dot)
        self.center_dot_size = self._spin(1, 12, 2)
        ef.addRow("Dot Größe", self.center_dot_size)
        self.offset_x = self._spin(-100, 100, 0)
        ef.addRow("Offset X", self.offset_x)
        self.offset_y = self._spin(-100, 100, DEFAULT_CROSSHAIR["offset_y"])
        ef.addRow("Offset Y", self.offset_y)
        left.addWidget(extra)

        center_button = QPushButton("Center crosshair")
        center_button.clicked.connect(self._center_on_screen)
        left.addWidget(center_button)

        btn_row = QHBoxLayout()
        self.btn_export = QPushButton("Export JSON")
        self.btn_export.clicked.connect(self._export)
        self.btn_import = QPushButton("Import JSON")
        self.btn_import.clicked.connect(self._import)
        self.btn_png = QPushButton("Export PNG")
        self.btn_png.clicked.connect(self._export_png)
        btn_row.addWidget(self.btn_export)
        btn_row.addWidget(self.btn_import)
        btn_row.addWidget(self.btn_png)
        left.addLayout(btn_row)
        left.addStretch()
        root.addLayout(left, stretch=3)

        right = QVBoxLayout()
        preview_title = QLabel("Live preview")
        preview_title.setObjectName("section")
        right.addWidget(preview_title, alignment=Qt.AlignmentFlag.AlignCenter)
        self.preview = CrosshairPreview()
        right.addWidget(self.preview, alignment=Qt.AlignmentFlag.AlignCenter)
        hint = QLabel("Updates as you edit")
        hint.setObjectName("sub")
        right.addWidget(hint, alignment=Qt.AlignmentFlag.AlignCenter)
        right.addStretch()
        root.addLayout(right, stretch=2)

        self.opacity.valueChanged.connect(lambda v: self.opacity_lbl.setText(f"{v} %"))

    def _center_on_screen(self):
        self.offset_x.blockSignals(True)
        self.offset_y.blockSignals(True)
        try:
            self.offset_x.setValue(0)
            self.offset_y.setValue(0)
        finally:
            self.offset_x.blockSignals(False)
            self.offset_y.blockSignals(False)
        self._emit()

    def _spin(self, lo, hi, val) -> QSpinBox:
        s = QSpinBox()
        s.setRange(lo, hi)
        s.setValue(val)
        s.setStyleSheet(
            "QSpinBox { background: #243244; color: #e5edf7; padding: 5px; "
            "border: 1px solid #42546b; border-radius: 5px; }"
        )
        s.valueChanged.connect(self._emit)
        return s

    def _gather(self) -> dict:
        return {
            "enabled": self.enabled.isChecked(),
            "shape": self.shape.currentText(),
            "size": self.size.value(),
            "thickness": self.thickness.value(),
            "gap": self.gap.value(),
            "outline": self.outline.isChecked(),
            "outline_thickness": self.outline_thickness.value(),
            "outline_color": self.outline_color_btn.color(),
            "color": self.color_btn.color(),
            "opacity": self.opacity.value() / 100.0,
            "center_dot": self.center_dot.isChecked(),
            "center_dot_size": self.center_dot_size.value(),
            "rotation": self.rotation.value(),
            "offset_x": self.offset_x.value(),
            "offset_y": self.offset_y.value(),
        }

    def _emit(self, *_):
        cfg = self._gather()
        self.preview.set_config(cfg)
        self.configChanged.emit(cfg)

    def _load_into_ui(self, cfg: dict):
        cfg = {**DEFAULT_CROSSHAIR, **cfg}
        self.enabled.setChecked(cfg["enabled"])
        idx = self.shape.findText(cfg["shape"])
        if idx >= 0:
            self.shape.setCurrentIndex(idx)
        self.size.setValue(cfg["size"])
        self.thickness.setValue(cfg["thickness"])
        self.gap.setValue(cfg["gap"])
        self.outline.setChecked(cfg["outline"])
        self.outline_thickness.setValue(cfg["outline_thickness"])
        self.outline_color_btn.setColor(cfg["outline_color"])
        self.color_btn.setColor(cfg["color"])
        self.opacity.setValue(int(cfg["opacity"] * 100))
        self.center_dot.setChecked(cfg.get("center_dot", True))
        self.center_dot_size.setValue(cfg.get("center_dot_size", 2))
        self.rotation.setValue(cfg.get("rotation", 0))
        self.offset_x.setValue(cfg.get("offset_x", 0))
        self.offset_y.setValue(cfg.get("offset_y", DEFAULT_CROSSHAIR["offset_y"]))
        self.preview.set_config(cfg)

    def set_config(self, cfg: dict):
        self._load_into_ui(cfg)

    def get_config(self) -> dict:
        return self._gather()

    def _export(self):
        path, _ = QFileDialog.getSaveFileName(self, "Export", "crosshair.json", "JSON (*.json)")
        if path:
            try:
                Path(path).write_text(json.dumps(self._gather(), indent=2), encoding="utf-8")
            except OSError as e:
                QMessageBox.warning(self, "Export", str(e))

    def _import(self):
        path, _ = QFileDialog.getOpenFileName(self, "Import", "", "JSON (*.json)")
        if path:
            try:
                data = json.loads(Path(path).read_text(encoding="utf-8"))
                if isinstance(data, dict):
                    self._load_into_ui(data)
                    self._emit()
            except (OSError, ValueError) as e:
                QMessageBox.warning(self, "Import", str(e))

    def _export_png(self):
        path, _ = QFileDialog.getSaveFileName(self, "PNG", "crosshair.png", "PNG (*.png)")
        if path:
            pix = QPixmap(256, 256)
            pix.fill(Qt.GlobalColor.transparent)
            p = QPainter(pix)
            draw_crosshair(p, 128, 128, self._gather())
            p.end()
            pix.save(path, "PNG")
