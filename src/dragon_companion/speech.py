"""One foreground sound at a time. The idle pet owns no audio device or worker."""
from array import array
from copy import deepcopy
import sys
from threading import BoundedSemaphore, Event, Lock, Thread, current_thread
from time import monotonic

from . import babble, chime, private, voicebank
from .speech_api import SpeechError, PROVIDERS, defaults, chunks, fetch

MODES = {"off":"关闭", "cue":"轻提示音", "local":"预置语音", "babble":"哔哔啵啵", "tts":"实时 TTS"}
SLIDERS = {"volume": (0,100,72), "pitch": (-12,12,0), "speed": (55,185,100),
           "formant": (65,145,100), "chirp": (-45,45,0), "hold": (45,145,100)}


def options(data, legacy="off"):
    d = data if isinstance(data, dict) else {}
    out = {}
    for k, (low, high, default) in SLIDERS.items():
        v = d.get(k)
        out[k] = min(max(v,low),high) if type(v) is int else default
    for k, items, default in (("mode", MODES, legacy), ("provider", PROVIDERS, "system" if legacy=="tts" else "doubao"),
                              ("voice", babble.VOICES, "dragon")):
        out[k] = d[k] if isinstance(d.get(k),str) and d[k] in items else default
    return out


def load_private(path):
    if not path or not path.exists():
        return "", {}
    data = private.read(path, limit=256*1024)
    if (not isinstance(data, dict) or not isinstance(data.get("persona"), str)
            or not isinstance(data.get("profiles"), dict)):
        raise ValueError
    profiles = {}
    for provider, profile in data["profiles"].items():
        if provider in PROVIDERS and isinstance(profile, dict):
            profiles[provider] = {k:profile[k] if isinstance(profile.get(k),str) else v
                                  for k,v in defaults(provider).items()}
    return data["persona"].strip()[:6000], profiles


def save_private(path, card, profiles):
    if path:
        private.write(path, {"persona":card, "profiles":profiles})


def samples(binary, raw, level):
    import miniaudio
    pcm = array("h", binary) if raw else miniaudio.decode(binary, nchannels=1, sample_rate=babble.RATE).samples
    if len(pcm) == 0:
        raise SpeechError("音频内容为空。")
    if level < 100:
        babble.mixer().ll_voice_gain(*pcm.buffer_info(), level)
    return pcm


def system_voice(text, level, cancel):
    from .audio import SystemVoice, MacVoice
    engine = (MacVoice if sys.platform == "darwin" else SystemVoice)()
    try:
        engine.volume = level
        if not cancel.is_set():
            engine.speak(text)
            while not cancel.wait(.034) and engine.busy():
                pass
    finally:
        engine.close()


class Speech:
    def __init__(self, failed):
        self.failed, self._worker, self._cancel = failed, None, Event()
        self._play_lock = Lock()
        self._online = BoundedSemaphore(2)
        self._pcm = None
        self.preview = False

    def stop(self, wait=False):
        self._cancel.set()
        self.preview = False
        self._pcm = None
        if wait and self._worker:
            self._worker.join(.55)

    def viseme(self):
        playing = self._pcm
        if playing is None:
            return None
        start, pcm = playing
        at = int((monotonic()-start) * babble.RATE)
        if not 0 <= at < len(pcm):
            return 0.
        # Sample the current 34 ms of audio only when a frame actually paints.
        peaks = pcm[at:at+816:12]
        return min(1., (sum(abs(s) for s in peaks)/max(1, len(peaks))/3900)**.65)

    def say(self, text, choices, profiles, *, beat=None, name="", cue="", preview=False):
        if self.preview and not preview:
            return
        mode = choices["mode"]
        if mode == "off" or not choices["volume"] or mode == "cue" and not cue:
            return
        if mode == "local":
            text = text if preview else voicebank.recording(beat, name) if beat else ""
        elif mode == "tts" and choices["provider"] != "system" and beat and beat.kind == "report":
            # Do not send private project/session names to an external narrator.
            text = voicebank.EXTRA["report"]
        if not text or text == "…":
            return
        self.stop()
        cancel = self._cancel = Event()
        self.preview = preview
        config = deepcopy(profiles.get(choices["provider"], {})) if mode == "tts" else {}
        worker = Thread(target=self._run, args=(text, choices.copy(), config, cue, cancel),
                        name="pet-voice", daemon=True)
        self._worker = worker
        worker.start()

    def _run(self, text, settings, config, cue, cancel):
        mode, level, provider = settings["mode"], settings["volume"], settings["provider"]
        error = ""
        try:
            if cancel.is_set():
                return
            if mode == "tts" and provider == "system":
                with self._play_lock:
                    if not cancel.is_set():
                        system_voice(text, level, cancel)
                return
            for part in (chunks(text) if mode in ("tts", "babble") else [text]):
                if cancel.is_set():
                    return
                if mode == "tts":
                    if not self._online.acquire(timeout=.4):
                        raise SpeechError("上一次语音还在连接，请稍等。")
                    try:
                        binary, raw = fetch(provider, config, part, cancel)
                    finally:
                        self._online.release()
                elif mode == "babble":
                    binary, raw = babble.render(part, settings), True
                elif mode == "local":
                    binary, raw = voicebank.read(part), False
                elif mode == "cue":
                    binary, raw = chime.tone(cue), False
                else:
                    return
                if not binary or cancel.is_set():
                    continue
                pcm = samples(binary, raw, level)
                with self._play_lock:
                    if not cancel.is_set():
                        self._play(pcm, cancel, mode != "cue")
        except SpeechError as exc:
            error = str(exc)
        except Exception:
            error = ("未找到这条预置录音，请检查语音包。" if mode == "local" and not voicebank.ARCHIVE.exists()
                     else "语音没有播出，请检查音频格式和播放设备。")
        finally:
            if current_thread() is self._worker:
                self._worker = None
                self.preview = False
                self._pcm = None
                if error and not cancel.is_set():
                    self.failed(error)

    def _play(self, pcm, cancel, animate):
        import miniaudio
        with miniaudio.PlaybackDevice(nchannels=1, sample_rate=babble.RATE, buffersize_msec=65) as player:
            if cancel.is_set():
                return
            player.start(miniaudio.stream_raw_pcm_memory(pcm, 1, 2))
            if animate:
                self._pcm = (monotonic()+.045, pcm)
            deadline = monotonic()+len(pcm)/babble.RATE+2.
            while player.running and monotonic()<deadline and not cancel.wait(.024):
                pass
            if not cancel.is_set():
                cancel.wait(.08)
