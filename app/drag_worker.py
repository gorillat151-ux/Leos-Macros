import ctypes as c
from ctypes import wintypes as w
import threading
import time

user = c.WinDLL("user32", use_last_error=True)
ULONG_PTR = c.c_size_t

class KEYBDINPUT(c.Structure):
    _fields_ = [("wVk", w.WORD), ("wScan", w.WORD), ("dwFlags", w.DWORD),
                ("time", w.DWORD), ("dwExtraInfo", ULONG_PTR)]

class MOUSEINPUT(c.Structure):
    _fields_ = [("dx", w.LONG), ("dy", w.LONG), ("mouseData", w.DWORD),
                ("dwFlags", w.DWORD), ("time", w.DWORD), ("dwExtraInfo", ULONG_PTR)]

class HARDWAREINPUT(c.Structure):
    _fields_ = [("uMsg", w.DWORD), ("wParamL", w.WORD), ("wParamH", w.WORD)]

class INPUTUNION(c.Union):
    _fields_ = [("ki", KEYBDINPUT), ("mi", MOUSEINPUT), ("hi", HARDWAREINPUT)]

class INPUT(c.Structure):
    _anonymous_ = ("data",)
    _fields_ = [("type", w.DWORD), ("data", INPUTUNION)]

user.SendInput.argtypes = [w.UINT, c.POINTER(INPUT), c.c_int]
user.SendInput.restype = w.UINT
user.GetAsyncKeyState.argtypes = [c.c_int]
user.GetForegroundWindow.restype = w.HWND
user.GetWindowTextW.argtypes = [w.HWND, w.LPWSTR, c.c_int]
user.GetWindowThreadProcessId.argtypes = [w.HWND, c.POINTER(w.DWORD)]
user.GetKeyboardLayout.argtypes = [w.DWORD]
user.GetKeyboardLayout.restype = w.HANDLE
user.VkKeyScanExW.argtypes = [w.WCHAR, w.HANDLE]
user.VkKeyScanExW.restype = c.c_short
user.MapVirtualKeyExW.argtypes = [w.UINT, w.UINT, w.HANDLE]
user.MapVirtualKeyExW.restype = w.UINT

KEYS = tuple("abcdefghijklmnopqrstuvwxyzäöü")

def foreground_layout():
    hwnd = user.GetForegroundWindow()
    title = c.create_unicode_buffer(512)
    user.GetWindowTextW(hwnd, title, len(title))
    if "fortnite" not in title.value.lower():
        return None
    tid = user.GetWindowThreadProcessId(hwnd, None)
    return user.GetKeyboardLayout(tid)

def key_vk(key, layout):
    if key not in KEYS:
        return None
    vk = user.VkKeyScanExW(key, layout)
    return None if vk == -1 or vk & 0xff00 else vk & 0xff

def send_scan(scan, down):
    event = INPUT(type=1)
    event.ki = KEYBDINPUT(0, scan, 0x0008 | (0 if down else 0x0002), 0, 0)
    if user.SendInput(1, c.byref(event), c.sizeof(INPUT)) != 1:
        raise OSError("SendInput failed")

class DragWorker:
    def __init__(self, settings):
        self.settings = settings.copy()
        self.stop_event = threading.Event()
        self.enabled = threading.Event()
        if settings["enabled"]:
            self.enabled.set()
        self.error = None
        self.sent_count = 0
        self.thread = threading.Thread(target=self.run, daemon=True)

    def configure(self, settings):
        self.settings = settings.copy()
        self.enabled.set() if settings["enabled"] else self.enabled.clear()

    def start(self):
        self.thread.start()

    def run(self):
        held = None
        cached_select = None
        cached_scan = None
        pressed_at = None
        press_key = None
        try:
            while not self.stop_event.is_set():
                scan = None
                valid_press = False
                if self.enabled.is_set():
                    settings = self.settings
                    key = settings["trigger"]
                    # Letter virtual keys can be checked without querying a window.
                    trigger = ord(key.upper()) if key.isascii() else None
                    layout = None
                    if trigger is None:
                        layout = foreground_layout()
                        trigger = key_vk(key, layout) if layout else None
                    if trigger and user.GetAsyncKeyState(trigger) & 0x8000:
                        layout = layout or foreground_layout()
                        if layout:
                            valid_press = True
                            current_key = (key, settings["select"], layout)
                            if current_key != press_key:
                                pressed_at = time.monotonic()
                                press_key = current_key
                            ready = time.monotonic() - pressed_at >= settings["delay_ms"] / 1000
                            cache_key = (layout, settings["select"])
                            if cache_key != cached_select:
                                select = key_vk(settings["select"], layout)
                                cached_scan = user.MapVirtualKeyExW(select, 0, layout) if select else None
                                cached_select = cache_key
                            if ready:
                                scan = cached_scan or None
                if not valid_press:
                    pressed_at = None
                    press_key = None
                if scan != held:
                    if held is not None:
                        send_scan(held, False)
                        held = None
                    if scan is not None:
                        send_scan(scan, True)
                        held = scan
                        self.sent_count += 1
                self.stop_event.wait(0.001)
        except OSError as exc:
            self.error = str(exc)
            self.enabled.clear()
        finally:
            if held is not None:
                try:
                    send_scan(held, False)
                except OSError:
                    self.error = "Could not release selection key."

    def stop(self):
        self.stop_event.set()
        if self.thread.is_alive():
            self.thread.join(timeout=1)
