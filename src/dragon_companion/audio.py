"""Optional local audio endpoints. Only script lines become speech requests."""
from __future__ import annotations

import ctypes as C
import logging
import subprocess
import sys
from threading import Event, Lock, Thread
from typing import Protocol


class Voice(Protocol):
    """One engine per speaking interval. All methods run on the same worker."""
    def speak(self, plain_text: str) -> None: ...
    def busy(self) -> bool: ...
    def close(self) -> None: ...


class CuePlayer(Protocol):
    """An asynchronous effect sink receives symbolic event IDs only."""
    def play(self, event: str) -> None: ...


class SystemVoice:
    def __init__(self):
        from .surface import LIBRARY
        if sys.platform != "win32":
            raise OSError("No built-in speech backend on this platform")
        lib = self.lib = C.CDLL(str(LIBRARY))
        for name, args, result in (
            ("open", [], C.c_void_p),
            ("speak", [C.c_void_p, C.c_wchar_p], C.c_int),
            ("busy", [C.c_void_p], C.c_int),
            ("close", [C.c_void_p], None),
        ):
            func = getattr(lib, "ll_voice_" + name)
            func.argtypes, func.restype = args, result
        self.handle = lib.ll_voice_open()
        if not self.handle:
            raise OSError("Unable to open system voice")

    def speak(self, plain_text):
        if hasattr(self, "volume"):
            volume = self.lib.ll_voice_volume
            volume.argtypes, volume.restype = [C.c_void_p, C.c_int], None
            volume(self.handle, self.volume)
        if not self.lib.ll_voice_speak(self.handle, plain_text):
            raise OSError("Unable to start speech")

    def busy(self):
        result = self.lib.ll_voice_busy(self.handle)
        if result < 0:
            raise OSError("Local speech stream unavailable")
        return bool(result)

    def close(self):
        if self.handle:
            self.lib.ll_voice_close(self.handle)
            self.handle = None


class MacVoice:
    """Use the local macOS voice. Never put speech or a name in the process list."""
    def __init__(self):
        self.child = None

    def speak(self, plain_text):
        self.close()
        self.child = subprocess.Popen(["/usr/bin/say"], stdin=subprocess.PIPE,
                                      stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        with self.child.stdin as pipe:
            if hasattr(self, "volume"):
                plain_text = f"[[volm {self.volume/100:.2f}]] " + plain_text.replace("[[", "［［")
            pipe.write(plain_text.encode("utf-8"))

    def busy(self):
        status = self.child.poll()
        if status is None:
            return True
        if status:
            raise OSError("Local system voice unavailable")
        return False

    def close(self):
        child, self.child = self.child, None
        if child is not None and child.poll() is None:
            child.terminate()
            try:
                child.wait(timeout=.3)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait()


class Audio:
    def __init__(self, voice=None, cues=None, failed=None):
        if voice is None:
            voice = MacVoice if sys.platform == "darwin" else SystemVoice
        self.voice, self.cues, self.failed = voice, cues, failed
        self._worker = None
        self._lock = Lock()
        self._wake = Event()
        self._pending = None

    def effect(self, key):
        if self.cues is None:
            from . import chime
            self.cues = chime
        try:
            self.cues.play(key)
        except Exception:
            logging.warning("Audio cue unavailable")

    def announce(self, beat):
        # Never send dynamically formatted text, task data or UI content to a voice.
        if not beat.speakable or not beat.text:
            self.stop()
            return
        with self._lock:
            self._pending = beat.text
            self._wake.set()
            if not self._worker:
                self._worker = Thread(name="pet-speech", target=self._run, daemon=True)
                self._worker.start()

    def _run(self):
        engine = None
        failed = False
        try:
            while True:
                with self._lock:
                    text = self._pending
                    self._pending = None
                    self._wake.clear()
                if not text:
                    return
                if engine is None:
                    engine = self.voice()
                engine.speak(text)
                while not self._wake.wait(.075):
                    if not engine.busy():
                        return
        except Exception:
            failed = True
            logging.warning("Local voice unavailable")
        finally:
            if engine:
                try:
                    engine.close()
                except Exception:
                    logging.warning("Speech release failed")
            with self._lock:
                self._worker = None
                if failed:
                    self._pending = None
                if self._pending:
                    self._worker = Thread(name="pet-speech", target=self._run, daemon=True)
                    self._worker.start()
            if failed and self.failed:
                self.failed()

    def stop(self, wait=False):
        with self._lock:
            worker = self._worker
            if not worker:
                return
            self._pending = None
            self._wake.set()
        if wait:
            worker.join(.7)
