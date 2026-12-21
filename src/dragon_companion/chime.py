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

# Tiny original call-and-response phrases. Each syllable is
# (onset in ms, body frequency, upward slide in Hz, length in ms, accent).
RATE = 22050
PHRASES = {
    "pat": ((0, 373, 68, 151, .85), (82, 499, 90, 166, .63)),
    "boop": ((0, 456, -116, 161, .94),),
    "feed": ((0, 309, -42, 116, .92), (92, 388, 128, 196, .96)),
    "cloud": ((0, 413, 162, 136, .92), (117, 595, 145, 183, .69)),
    "done": ((0, 370, 22, 127, .96), (82, 490, 35, 118, .83), (204, 597, 67, 206, .89)),
    "break": ((0, 478, 55, 197, .84), (144, 388, -42, 129, .67), (230, 407, 65, 203, .8)),
    "oops": ((0, 431, -98, 128, .85), (97, 328, -81, 219, .78)),
    "turn": ((0, 289, 45, 124, .76), (64, 369, 115, 145, .89), (152, 515, 123, 176, .83)),
    "reverse": ((0, 590, -64, 152, .67), (85, 454, -85, 133, .86), (156, 348, 78, 193, .9)),
}
ALIASES = {"head":"pat", "rub":"pat", "rear_pat":"pat", "hug":"pat", "lap":"done",
           "spinout":"oops", "shake":"oops", "wing":"cloud", "flick":"cloud", "tea":"feed"}
lock = threading.Lock()


def tone(kind):
    key = ALIASES.get(kind,kind)
    return synthesize(key if key in PHRASES else "boop")


@lru_cache(maxsize=len(PHRASES))
def synthesize(key):
    # A short soft impact, hollow wooden body and pitched bubble. Integrate
    # the pitch glide directly so no phase jumps occur between samples.
    notes = PHRASES[key]
    count = round(RATE * max(start+length for start,_,_,length,_ in notes)/1000)
    mix = [0.0] * (count+1)
    for start, base, slide, length, weight in notes:
        offset = round(RATE*start/1000)
        n = round(RATE*length/1000)
        phase = 0.
        for j in range(n):
            t, q = j/RATE, j/n
            sweep = 1-math.exp(-5.6*q)
            freq = base + slide*sweep + base*.32*math.exp(-t*98)
            phase += math.tau*freq/RATE
            onset = min(1., t/.005)
            release = (1-q)**2*math.exp(-1.72*q)
            body = math.sin(phase+.59*math.sin(phase*2.04)*math.exp(-25*t))
            wood = .39*math.sin(phase*1.99+.35)*math.exp(-18*t)
            pop = .26*math.sin(phase*3.38)*math.exp(-68*t)
            mix[offset+j] += (body+wood+pop)*weight*onset*release
    frames = struct.pack("<%dh"%len(mix), *(round(3930*x) for x in mix))
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wav:
        wav.setparams((1, 2, RATE, 0, "NONE", "NONE"))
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
