"""Two reminder clocks. Only elapsed idle time is queried, never input contents."""
from functools import lru_cache
import sys


@lru_cache(maxsize=1)
def _reader():
    import ctypes
    if sys.platform == "win32":
        from ctypes import wintypes
        class LastInput(ctypes.Structure):
            _fields_ = [("cbSize", wintypes.UINT), ("dwTime", wintypes.DWORD)]
        query = ctypes.WinDLL("user32").GetLastInputInfo
        query.argtypes = (ctypes.POINTER(LastInput),)
        tick = ctypes.WinDLL("kernel32").GetTickCount
        tick.restype = wintypes.DWORD

        def windows_idle():
            data = LastInput(ctypes.sizeof(LastInput), 0)
            return ((tick() - data.dwTime) & 0xffffffff) / 1000 if query(ctypes.byref(data)) else None
        return windows_idle
    if sys.platform == "darwin":
        cg = ctypes.CDLL("/System/Library/Frameworks/CoreGraphics.framework/CoreGraphics")
        elapsed = cg.CGEventSourceSecondsSinceLastEventType
        elapsed.argtypes = (ctypes.c_int32, ctypes.c_uint32)
        elapsed.restype = ctypes.c_double
        return lambda: elapsed(0, 0xffffffff)
    return lambda: None


def idle_seconds():
    try:
        return _reader()()
    except (AttributeError, OSError, ValueError):
        return None


DEFAULTS = {"water": 45, "move": 60}
NAMES = {"water": "喝水", "move": "起身活动"}


class Breaks:
    """Count time with the pet visible. Never play catch-up after sleep."""
    def __init__(self, now, prefs):
        self.last = now
        self.minutes = {key: prefs.get(key + "_minutes", default) for key, default in DEFAULTS.items()}
        self.left = {k: n * 60 for k, n in self.minutes.items()}
        self.gap = 0

    def configure(self, kind, minutes):
        if kind not in DEFAULTS or type(minutes) is not int or not 0 <= minutes <= 240:
            raise ValueError("提醒间隔需要在 1 到 240 分钟之间，0 表示关闭。")
        self.minutes[kind] = minutes
        self.left[kind] = 60 * minutes

    def save(self):
        return {k + "_minutes": v for k, v in self.minutes.items()}

    def resume(self, now):
        if now - self.last >= 180:
            self.left["move"] = self.minutes["move"] * 60
        self.last = now

    def reset(self, kind, later=False):
        if kind in self.minutes and self.minutes[kind]:
            self.left[kind] = 600 if later else self.minutes[kind] * 60

    def tick(self, now, idle, blocked):
        elapsed = max(0, now - self.last)
        self.last = now
        if elapsed >= 180 or (idle is not None and idle >= 180):
            self.reset("move")
            return
        if idle is not None and idle >= 60:
            return
        for k, n in self.minutes.items():
            if n:
                self.left[k] -= elapsed
        self.gap = max(0, self.gap - elapsed)
        if blocked or self.gap:
            return
        due = [k for k, n in self.minutes.items() if n and self.left[k] <= 0]
        if due:
            key = min(due, key=self.left.get)
            self.reset(key)
            # Avoid a second bubble immediately after coinciding reminders.
            self.gap = min(180, self.minutes[key] * 30)
            return key
