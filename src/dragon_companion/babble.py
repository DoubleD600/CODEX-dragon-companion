"""Character voices adapted from hakihakii/bibibobo, MIT, © 2026 hakihakii (Lumoswitch)."""
import ctypes as C
from functools import lru_cache
import re
from .surface import LIBRARY

RATE = 24000
VOWELS = ((800,1200),(400,2200),(350,800),(600,1700),(300,2600))
# scale, formant multiplier, maximum duration, hold, onset, fall, gain and step
VOICES = {
    "dragon": ((72,76,79,81,83), 1.14, .145, .76, 2.4, -1.4, .17, .119),
    "fish": ((76,79,81,83,84), 1.25, .13, .8, 1.5, 0., .16, .13),
    "lumo": ((62,64,67,69), .9, .20, .7, 0., -2., .17, .16),
    "cloud": ((67,71,74,78,79), 1.02, .17, .89, -1., -3., .155, .147),
}
TITLES = {"dragon":"小白龙 · 轻快", "fish":"大肥鱼 · 明亮", "lumo":"路墨 · 低音", "cloud":"小泡 · 绵软"}


@lru_cache(maxsize=1)
def mixer():
    dll = C.CDLL(str(LIBRARY))
    p, i, d = C.c_void_p, C.c_int, C.c_double
    for name, types in (("ll_chirp", [p,i,i]+[d]*7), ("ll_chirp_pcm",[p,p,i]), ("ll_voice_gain",[p,i,i])):
        fn = getattr(dll, name)
        fn.argtypes, fn.restype = types, None
    return dll


def sound_id(token):
    value = 7
    for c in token:
        value = (value * 31 + ord(c)) % 9973
    return value


def render(text, settings):
    """Synthesize mono signed 16-bit PCM, preserving punctuation contours."""
    scale, factor, max_dur, hold, onset, fall, gain, step = VOICES[settings["voice"]]
    factor *= settings["formant"] / 100
    step /= settings["speed"] / 100
    onset += settings["chirp"] / 10
    hold *= settings["hold"] / 100
    tokens = []
    t = .02
    for phrase in re.findall(r"[^？?！!。.，,、；;…\n]+[？?！!。.，,、；;…]*", text):
        words = re.findall(r"[A-Za-z_/.0-9]+|[\u4e00-\u9fff]", phrase)
        if not words:
            continue
        ask, loud = phrase.endswith(("？","?")), bool(re.search("[！!]",phrase))
        down = phrase.endswith(("…","..."))
        for pos, word in enumerate(words):
            code = sound_id(word)
            pitch = scale[code % len(scale)] + settings["pitch"] + 3*loud - 3*down
            last = pos == len(words)-1
            duration = min(step*hold,max_dur) + (.1 if last and (ask or loud or down) else 0.)
            glide = (5 if ask else -4 if down else fall) if last else 0.
            a, b = VOWELS[code % len(VOWELS)]
            tokens.append((int((t+pos*step)*RATE),pitch,duration,onset,glide,a*factor,b*factor,gain))
        t += step*len(words) + .22
    if not tokens:
        return b""
    n = max(k[0]+int(k[2]*RATE) for k in tokens) + int(RATE*.075)
    samples, pcm = (C.c_float*n)(), (C.c_int16*n)()
    lib = mixer()
    for args in tokens:
        lib.ll_chirp(samples,n,*args)
    lib.ll_chirp_pcm(samples,pcm,n)
    return bytes(pcm)
