import sys
import time
import subprocess
import os
from pathlib import Path
from datetime import datetime

from PyQt6.QtCore import Qt, QTimer, QStandardPaths
from PyQt6.QtGui import QAction, QColor, QFont, QIcon, QPainter, QPixmap
from PyQt6.QtNetwork import QLocalServer, QLocalSocket
from PyQt6.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QFormLayout, QHBoxLayout, QLabel,
    QGroupBox, QMainWindow, QMenu, QMessageBox, QPushButton, QScrollArea, QSystemTrayIcon, QVBoxLayout,
    QWidget, QSpinBox, QTabWidget,
)

from drag_worker import DragWorker, KEYS
from crosshair import CrosshairOverlay, CrosshairDesigner, DEFAULT_CROSSHAIR
from material_reader import MaterialReader, RegionPicker
import settings_store as store

SERVER = "FortniteDragSettingsLeona"


def duration(seconds):
    seconds = max(0, int(seconds))
    return f"{seconds // 3600:02}:{seconds // 60 % 60:02}:{seconds % 60:02}"


def material_builds(materials):
    return tuple(amount // 10 if type(amount) is int and amount >= 0 else 0
                 for amount in materials)


def build_count(materials):
    # Each material has its own 10-unit threshold. Keep remainders separate,
    # so 7 wood and 3 metal contribute zero builds rather than one.
    return sum(material_builds(materials))


def make_icon():
    pix = QPixmap(32, 32)
    pix.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pix)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setBrush(QColor("#52dbc2"))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.drawRoundedRect(2, 2, 28, 28, 8, 8)
    painter.setPen(QColor("#10232b"))
    painter.setFont(QFont("Segoe UI", 13, 700))
    painter.drawText(pix.rect(), Qt.AlignmentFlag.AlignCenter, "L")
    painter.end()
    return QIcon(pix)


def fortnite_window():
    """Return Fortnite's foreground window handle, or None."""
    try:
        import ctypes
        from ctypes import wintypes
        user32 = ctypes.windll.user32
        kernel32 = ctypes.windll.kernel32
        user32.GetForegroundWindow.restype = wintypes.HWND
        user32.GetWindowThreadProcessId.argtypes = [
            wintypes.HWND, ctypes.POINTER(wintypes.DWORD)
        ]
        user32.GetWindowThreadProcessId.restype = wintypes.DWORD
        kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        kernel32.OpenProcess.restype = wintypes.HANDLE
        kernel32.QueryFullProcessImageNameW.argtypes = [
            wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR,
            ctypes.POINTER(wintypes.DWORD),
        ]
        kernel32.QueryFullProcessImageNameW.restype = wintypes.BOOL
        kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
        kernel32.CloseHandle.restype = wintypes.BOOL
        hwnd = user32.GetForegroundWindow()
        if not hwnd:
            return None
        process_id = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(process_id))
        process = kernel32.OpenProcess(0x1000, False, process_id.value)
        if not process:
            return None
        try:
            buffer = ctypes.create_unicode_buffer(1024)
            length = wintypes.DWORD(len(buffer))
            found = kernel32.QueryFullProcessImageNameW(
                process, 0, buffer, ctypes.byref(length)
            )
            if not found:
                return None
            if Path(buffer.value).name.casefold() == "FortniteClient-Win64-Shipping.exe".casefold():
                return int(hwnd)
            return None
        finally:
            kernel32.CloseHandle(process)
    except Exception:
        return None


def fortnite_foreground():
    return fortnite_window() is not None


class ClockBar(QLabel):
    def __init__(self, worker):
        super().__init__()
        self.worker = worker
        self.material_reader = MaterialReader()
        self.last_material_poll = 0
        self.settings = worker.settings
        # Session time only counts while Fortnite is foreground
        self.accumulated = 0.0          # seconds already counted
        self.segment_start = None       # monotonic when current Fortnite segment began
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
            | Qt.WindowType.WindowTransparentForInput
        )
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setStyleSheet(
            "QLabel { background: #18212e; color: #e8f2ff; border: 1px solid #39495c; "
            "border-radius: 8px; padding: 7px 12px; font: 600 12px 'Segoe UI'; }"
        )
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(1000)
        self.apply(self.settings)

    def apply(self, settings):
        self.settings = settings.copy()
        self.material_reader.configure(settings.get("material_regions", []))
        self.tick()
        self.setVisible(settings["overlay"])

    def _session_seconds(self):
        now = time.monotonic()
        active = fortnite_foreground()
        if active:
            if self.segment_start is None:
                self.segment_start = now
            return self.accumulated + (now - self.segment_start)
        else:
            if self.segment_start is not None:
                self.accumulated += now - self.segment_start
                self.segment_start = None
            return self.accumulated

    def tick(self):
        parts = []
        if self.settings["clock"]:
            parts.append(f"{datetime.now():%H:%M:%S}")
        if self.settings["elapsed"]:
            parts.append("Time " + duration(self._session_seconds()))
        if self.settings["counter"]:
            parts.append(f"Select {self.worker.sent_count}")
        if self.settings["builds"]:
            regions = self.settings.get("material_regions", [])
            if regions and self.settings["overlay"]:
                now = time.monotonic()
                capture = now - self.last_material_poll >= 1
                if capture:
                    self.last_material_poll = now
                try:
                    self.material_reader.poll(
                        QApplication.primaryScreen(), capture, fortnite_window()
                    )
                except Exception as exc:
                    self.material_reader.error = str(exc)
                    self.material_reader.values = (0, 0, 0)
                    self.material_reader.status = "Aufnahmefehler: " + str(exc)
                values = self.material_reader.values
                parts.append(f"Builds {build_count(values or (0, 0, 0))}")
            else:
                parts.append("Builds 0")
        self.setText("   |   ".join(parts) or "Leos Macros")
        self.adjustSize()
        area = QApplication.primaryScreen().availableGeometry()
        pos = self.settings["position"]
        x = area.left() + 12 if "left" in pos else area.right() - self.width() - 11
        y = area.top() + 12 if "Top" in pos else area.bottom() - self.height() - 11
        self.move(x, y)


STYLE = """
QMainWindow, QWidget#root { background: #101b24; color: #e5f1f3; }
QLabel, QCheckBox { color: #e5f1f3; font: 13px 'Segoe UI'; }
QLabel#heading { font: 700 25px 'Segoe UI'; color: #f2fafb; }
QLabel#sub { color: #9ab0bb; font: 13px 'Segoe UI'; }
QLabel#section { color: #52dbc2; font: 600 14px 'Segoe UI'; }
QComboBox, QSpinBox, QPushButton {
    background: #20313d; color: #e5f1f3; border: 1px solid #354b59;
    border-radius: 7px; padding: 7px 11px; font: 13px 'Segoe UI';
    selection-background-color: #287c70;
}
QComboBox, QSpinBox { min-height: 20px; }
QComboBox::drop-down { border: none; width: 23px; }
QComboBox QAbstractItemView { background: #20313d; color: #e5f1f3; selection-background-color: #287c70; }
QPushButton:hover, QComboBox:hover, QSpinBox:hover { border-color: #52dbc2; }
QPushButton:pressed { background: #294752; }
QPushButton:focus, QComboBox:focus, QSpinBox:focus { border-color: #52dbc2; }
QPushButton#save { background: #52dbc2; color: #10232b; border-color: #52dbc2; font-weight: 700; padding: 9px 20px; }
QPushButton#save:hover { background: #80e9d6; }
QTabWidget::pane { background: #172630; border: 1px solid #354b59; border-radius: 10px; top: -1px; }
QTabBar::tab {
    background: #192832; color: #9ab0bb; padding: 10px 24px;
    border: 1px solid #354b59; border-bottom: none;
    border-top-left-radius: 8px; border-top-right-radius: 8px; margin-right: 4px;
    font: 600 13px 'Segoe UI';
}
QTabBar::tab:selected { background: #172630; color: #52dbc2; }
QTabBar::tab:hover { color: #e5f1f3; }
QGroupBox {
    background: #1a2a35; color: #e5f1f3; font: 600 13px 'Segoe UI';
    border: 1px solid #354b59; border-radius: 8px; margin-top: 13px; padding: 14px 10px 8px;
}
QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 5px; }
QCheckBox { spacing: 9px; }
QCheckBox::indicator { width: 16px; height: 16px; border: 1px solid #527080; border-radius: 4px; background: #20313d; }
QCheckBox::indicator:checked { background: #52dbc2; border-color: #52dbc2; }
QSlider::groove:horizontal { height: 5px; background: #354b59; border-radius: 2px; }
QSlider::handle:horizontal { width: 13px; margin: -5px 0; background: #52dbc2; border-radius: 6px; }
QScrollArea { border: none; background: #172630; }
QScrollBar:vertical { background: #172630; width: 10px; margin: 0; }
QScrollBar::handle:vertical { background: #45606e; min-height: 28px; border-radius: 4px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
"""


class DragTab(QWidget):
    def __init__(self, worker, parent=None):
        super().__init__(parent)
        self.worker = worker
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(10)

        self.enabled = QCheckBox("Enable drag")
        layout.addWidget(self.enabled)

        form = QFormLayout()
        self.trigger = QComboBox()
        self.select = QComboBox()
        for box in (self.trigger, self.select):
            for key in KEYS:
                box.addItem(key.upper(), key)
        form.addRow("Edit key", self.trigger)
        form.addRow("Select key", self.select)

        self.delay = QSpinBox()
        self.delay.setRange(0, 80)
        self.delay.setSuffix(" ms")
        form.addRow("Selection delay", self.delay)

        self.position = QComboBox()
        self.position.addItems(store.POSITIONS)
        form.addRow("Overlay position", self.position)
        controls = QGroupBox("Key settings")
        controls_layout = QVBoxLayout(controls)
        controls_layout.addLayout(form)
        layout.addWidget(controls)

        self.overlay = QCheckBox("Show overlay")
        self.clock = QCheckBox("Show current time")
        self.elapsed = QCheckBox("Show session time")
        self.counter = QCheckBox("Show selection count")
        self.builds = QCheckBox("Show build count")
        display = QGroupBox("Display")
        display_layout = QVBoxLayout(display)
        for box in (self.overlay, self.clock, self.elapsed, self.counter, self.builds):
            display_layout.addWidget(box)
        layout.addWidget(display)

        materials = QGroupBox("Materials · 10 per build")
        material_form = QFormLayout(materials)
        material_form.addRow(QLabel("Materials are read automatically from the screen."))
        self.regions = []
        self.calibrate = QPushButton("Set screen regions")
        self.calibrate.clicked.connect(self.start_calibration)
        material_form.addRow(self.calibrate)
        self.material_status = QLabel("Warte auf Erkennung")
        self.material_status.setWordWrap(True)
        material_form.addRow(self.material_status)
        layout.addWidget(materials)

        self.status = QLabel("")
        self.status.setObjectName("sub")
        layout.addWidget(self.status)
        layout.addStretch()

    def start_calibration(self):
        self.calibrate.setEnabled(False)
        self.calibrate.setText("Switch to Fortnite · 4 seconds")
        window = self.window()
        window.showMinimized()
        def finish(regions):
            if regions is not None:
                self.regions = regions
            self.calibrate.setEnabled(True)
            self.calibrate.setText("Regions set · save settings" if regions else "Set screen regions")
            window.showNormal()
            window.raise_()
        def pick():
            self.picker = RegionPicker(QApplication.primaryScreen(), finish)
        QTimer.singleShot(4000, pick)

    def fill(self, settings: dict):
        self.regions = settings.get("material_regions", [])
        self.calibrate.setText("Regions set" if self.regions else "Set screen regions")
        for key in ("enabled", "overlay", "clock", "elapsed", "counter", "builds"):
            getattr(self, key).setChecked(settings[key])
        for key in ("trigger", "select"):
            box = getattr(self, key)
            box.setCurrentIndex(box.findData(settings[key]))
        self.position.setCurrentText(settings["position"])
        self.delay.setValue(settings["delay_ms"])

    def collect(self) -> dict:
        data = {
            key: getattr(self, key).isChecked()
            for key in ("enabled", "overlay", "clock", "elapsed", "counter", "builds")
        }
        data.update(
            trigger=self.trigger.currentData(),
            select=self.select.currentData(),
            position=self.position.currentText(),
            delay_ms=self.delay.value(),
        )
        data["material_regions"] = self.regions
        return data

    def update_status(self):
        if self.worker.error:
            self.status.setText("Input error: " + self.worker.error)
        else:
            state = "Enabled" if self.worker.enabled.is_set() else "Disabled"
            self.status.setText(f"{state}  |  Selections sent: {self.worker.sent_count}")


class SettingsWindow(QMainWindow):
    def __init__(self, worker, bar, crosshair_overlay, on_save):
        super().__init__()
        self.worker = worker
        self.bar = bar
        self.crosshair_overlay = crosshair_overlay
        self.on_save = on_save

        self.setWindowTitle("Leos Macros")
        self.setWindowIcon(make_icon())
        self.setMinimumSize(680, 660)
        self.resize(820, 760)
        self.setStyleSheet(STYLE)

        root = QWidget()
        root.setObjectName("root")
        self.setCentralWidget(root)
        layout = QVBoxLayout(root)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(14)

        header = QHBoxLayout()
        header.setSpacing(12)
        mark = QLabel()
        mark.setPixmap(make_icon().pixmap(40, 40))
        mark.setFixedSize(44, 44)
        mark.setAlignment(Qt.AlignmentFlag.AlignCenter)
        header.addWidget(mark)
        titles = QVBoxLayout()
        titles.setSpacing(1)
        heading = QLabel("Leos Macros")
        heading.setObjectName("heading")
        titles.addWidget(heading)
        subtitle = QLabel("Windows desktop tools")
        subtitle.setObjectName("sub")
        titles.addWidget(subtitle)
        header.addLayout(titles)
        header.addStretch()

        build = QPushButton("Build shortcut")
        build.clicked.connect(self.build_shortcut)
        header.addWidget(build)
        shortcut = QPushButton("Open shortcut")
        shortcut.clicked.connect(self.open_shortcut)
        header.addWidget(shortcut)
        layout.addLayout(header)

        self.tabs = QTabWidget()
        layout.addWidget(self.tabs)

        self.drag_tab = DragTab(worker)
        drag_scroll = QScrollArea()
        drag_scroll.setWidgetResizable(True)
        drag_scroll.setWidget(self.drag_tab)
        self.tabs.addTab(drag_scroll, "Drag")

        self.crosshair_designer = CrosshairDesigner()
        self.crosshair_designer.configChanged.connect(self._live_crosshair)
        crosshair_scroll = QScrollArea()
        crosshair_scroll.setWidgetResizable(True)
        crosshair_scroll.setWidget(self.crosshair_designer)
        self.tabs.addTab(crosshair_scroll, "Crosshair")

        self.status = QLabel("")
        self.status.setObjectName("sub")
        layout.addWidget(self.status)

        buttons = QHBoxLayout()
        reset = QPushButton("Defaults")
        reset.clicked.connect(self._defaults)
        save = QPushButton("Save settings")
        save.setObjectName("save")
        save.clicked.connect(self.save)
        buttons.addWidget(reset)
        buttons.addStretch()
        buttons.addWidget(save)
        layout.addLayout(buttons)

        self.fill(worker.settings)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.drag_tab.update_status)
        self.timer.timeout.connect(self.update_material_status)
        self.drag_tab.update_status()

    def update_material_status(self):
        reader = self.bar.material_reader
        detail = reader.status
        if reader.values is not None:
            names = ("Holz", "Stein", "Metall")
            detail += " · " + " | ".join(
                f"{name} {amount} = {builds} Builds"
                for name, amount, builds in zip(names, reader.values, material_builds(reader.values))
            )
        self.drag_tab.material_status.setText(detail)

    def build_shortcut(self):
        script = Path(__file__).resolve().parent.parent / "scripts" / "BuildShortcut.ps1"
        try:
            subprocess.run(
                ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(script)],
                capture_output=True, text=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                check=True,
            )
            self.status.setText("Desktop shortcut created.")
        except (OSError, subprocess.CalledProcessError) as exc:
            QMessageBox.warning(self, "Shortcut build failed", getattr(exc, "stderr", None) or str(exc))

    def open_shortcut(self):
        desktop = Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DesktopLocation))
        shortcut = desktop / "Start Leo's Macros.lnk"
        if not shortcut.is_file():
            QMessageBox.information(self, "Shortcut missing", "Build the desktop shortcut first.")
            return
        try:
            os.startfile(shortcut)
        except OSError as exc:
            QMessageBox.warning(self, "Could not open shortcut", str(exc))

    def showEvent(self, event):
        super().showEvent(event)
        self.timer.start(1000)
        self.drag_tab.update_status()

    def hideEvent(self, event):
        self.timer.stop()
        super().hideEvent(event)

    def _live_crosshair(self, cfg: dict):
        self.crosshair_overlay.apply(cfg)

    def fill(self, settings: dict):
        self.drag_tab.fill(settings)
        ch = settings.get("crosshair", DEFAULT_CROSSHAIR)
        self.crosshair_designer.set_config(ch)
        self.crosshair_overlay.apply(ch)

    def _defaults(self):
        self.fill(store.DEFAULTS)

    def save(self):
        drag = self.drag_tab.collect()
        if drag["trigger"] == drag["select"]:
            QMessageBox.warning(self, "Settings", "Choose two different keys for Drag.")
            return
        data = {**drag, "crosshair": self.crosshair_designer.get_config()}
        try:
            store.save(data)
        except OSError as exc:
            QMessageBox.warning(self, "Save failed", str(exc))
            return
        self.on_save(data)
        self.status.setText("Settings saved.")

    def closeEvent(self, event):
        event.accept()
        app = QApplication.instance()
        if app is not None:
            QTimer.singleShot(0, app.quit)

    def show_settings(self):
        self.showNormal()
        self.raise_()
        self.activateWindow()


def main():
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)

    socket = QLocalSocket()
    socket.connectToServer(SERVER)
    if socket.waitForConnected(500):
        socket.write(b"show")
        socket.waitForBytesWritten(500)
        socket.disconnectFromServer()
        return 0

    server = QLocalServer(app)
    if not server.listen(SERVER):
        QLocalServer.removeServer(SERVER)
        if not server.listen(SERVER):
            QMessageBox.warning(None, "Leos Macros", "Could not start settings server.")
            return 1

    settings = store.load()

    worker = DragWorker(settings)
    bar = ClockBar(worker)
    crosshair_overlay = CrosshairOverlay()
    crosshair_overlay.apply(settings.get("crosshair", DEFAULT_CROSSHAIR))

    icon = make_icon()
    tray = QSystemTrayIcon(icon, app)
    tray.setToolTip("Leos Macros")
    menu = QMenu()

    def apply(data):
        worker.configure(data)
        bar.apply(data)
        crosshair_overlay.apply(data.get("crosshair", DEFAULT_CROSSHAIR))
        enabled_action.setChecked(data["enabled"])

    window = SettingsWindow(worker, bar, crosshair_overlay, apply)

    open_action = menu.addAction("Open settings")
    open_action.triggered.connect(window.show_settings)

    enabled_action = QAction("Enable drag", menu)
    enabled_action.setCheckable(True)
    enabled_action.setChecked(settings["enabled"])

    def toggle(checked):
        data = worker.settings.copy()
        data["enabled"] = checked
        data["crosshair"] = window.crosshair_designer.get_config()
        try:
            store.save(data)
        except OSError as exc:
            QMessageBox.warning(window, "Save failed", str(exc))
            enabled_action.setChecked(worker.settings["enabled"])
            return
        worker.configure(data)
        window.drag_tab.enabled.setChecked(checked)

    enabled_action.triggered.connect(toggle)
    menu.addAction(enabled_action)
    menu.addSeparator()
    menu.addAction("Quit").triggered.connect(app.quit)
    tray.setContextMenu(menu)
    tray.activated.connect(
        lambda reason: window.show_settings()
        if reason == QSystemTrayIcon.ActivationReason.DoubleClick
        else None
    )

    if QSystemTrayIcon.isSystemTrayAvailable():
        tray.show()

    def receive():
        connection = server.nextPendingConnection()
        if connection:
            connection.readyRead.connect(
                lambda: (
                    connection.readAll(),
                    window.show_settings(),
                    connection.disconnectFromServer(),
                )
            )
            connection.disconnected.connect(connection.deleteLater)
            if connection.bytesAvailable():
                connection.readAll()
                window.show_settings()
                connection.disconnectFromServer()

    server.newConnection.connect(receive)

    worker.start()
    def shutdown():
        crosshair_overlay.hide()
        bar.timer.stop()
        bar.material_reader.close()
        bar.hide()
        tray.hide()
        worker.stop()
        server.close()
        crosshair_overlay.close()
        bar.close()

    app.aboutToQuit.connect(shutdown)

    window.show_settings()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
