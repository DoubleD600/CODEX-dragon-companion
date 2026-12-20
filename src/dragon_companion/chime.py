"""Tiny synthesized sounds, opt-in. Nothing changes the system volume."""
import io
import math
import struct
import subprocess
import sys
import tempfile
import threading
import wave
from functools import lru_cache

NOTES = {"done": (698, 880, 1047), "break": (784, 659, 784, 988), "feed": (659, 784),
         "boop": (530,), "oops": (494, 440), "cloud": (988, 1318), "pat": (784, 880)}
lock = threading.Lock()


@lru_cache(maxsize=10)
def tone(kind):
    notes = NOTES.get(kind, NOTES["boop"])
    rate = 22050
    buf = io.BytesIO()
    frames = bytearray()
    for i in range(int(rate * (.17 + .088 * (len(notes) - 1)))):
        value = 0
        for n, frequency in enumerate(notes):
            t = i / rate - n * .088
            if 0 < t < .17:
                envelope = min(1, 200 * t) * math.exp(-23 * t) * min(1, (.17 - t) * 100)
                phase = math.tau * frequency * t
                value += envelope * (math.sin(phase) + .1 * math.sin(2.01 * phase))
        frames.extend(struct.pack("<h", int(3200 * value)))
    with wave.open(buf, "wb") as wav:
        wav.setparams((1, 2, rate, 0, "NONE", "NONE"))
        wav.writeframes(frames)
    return buf.getvalue()


def play(kind):
    if sys.platform not in ("win32", "darwin") or not lock.acquire(False):
        return

    def run():
        try:
            if sys.platform == "darwin":
                # A generated cue has no conversation data. Remove it when playback ends.
                with tempfile.NamedTemporaryFile(suffix=".wav") as sound:
                    sound.write(tone(kind))
                    sound.flush()
                    subprocess.run(["/usr/bin/afplay", sound.name], timeout=3,
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            else:
                import winsound
                winsound.PlaySound(tone(kind), winsound.SND_MEMORY | winsound.SND_NODEFAULT)
        except (RuntimeError, ImportError, OSError, subprocess.TimeoutExpired):
            pass
        finally:
            lock.release()

    threading.Thread(target=run, daemon=True).start()
