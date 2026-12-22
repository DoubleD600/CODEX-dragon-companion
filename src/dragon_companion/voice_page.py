"""One sound selector, independent credentials per service, non-persistent audition."""
from copy import deepcopy

from PySide6.QtWidgets import QButtonGroup, QHBoxLayout, QLineEdit

from . import babble, speech, voicebank
from .lines import LINES
from .identity import DEFAULT_NAME
from .option_widgets import label, button, box, row, Combo, Slider
from .speech_api import PROVIDERS, SpeechError, checked, defaults


class VoicePage:
    def __init__(self, dialog, parent):
        self.dialog = dialog
        self.w = w = dialog.w
        self.profiles = deepcopy(w.profiles)
        self.tuning = {}
        self.mode = w.voice["mode"]
        self.provider = ""
        self.group = QButtonGroup(dialog)
        bar = QHBoxLayout()
        bar.setSpacing(6)
        for key, title in speech.MODES.items():
            b = button(title, lambda key=key:self.select(key), "seg")
            b.setCheckable(True)
            b.setChecked(key == self.mode)
            self.group.addButton(b)
            bar.addWidget(b, 1)
        parent.addLayout(bar)
        self.hint = label("", "note", True)
        parent.addWidget(self.hint)
        self.preview = box(parent, spacing=8)
        self.listen = button("试听", self.audition, "primary")
        self.stop = button("停止", w.audio.stop)
        self.input = QLineEdit()
        self.input.setMaxLength(110)
        self.input.setPlaceholderText("输入一小句试试声音")
        self.input.setText("翅膀准备好啦。我们飞去哪里呀？")
        self.sample = Combo({v:v.replace(DEFAULT_NAME, "本龙") if w.pet_name != DEFAULT_NAME else v
                             for k in ("voice_on","flight","bow","bounce","flutter","twirl") for v in LINES[k]},
                             LINES["voice_on"][0])
        self.volume_row = self.add_slider(self.preview, "volume", "音量")
        row(self.preview, "", self.input, self.sample, self.listen, self.stop)
        self.babble = box(parent, "声线调校", spacing=8)
        self.timbre = Combo(babble.TITLES, w.voice["voice"])
        row(self.babble, "基础声线", self.timbre, button("重置参数", self.reset))
        for key, title, suffix in (("pitch","音高","半音"), ("speed","语速","%"), ("formant","口型大小","%"),
                                   ("hold","音节长短","%"), ("chirp","起音滑调","起")):
            self.add_slider(self.babble, key, title, suffix)
        self.tts = box(parent, spacing=8)
        self.vendor = Combo({key:p.title for key,p in PROVIDERS.items()}, w.voice["provider"])
        row(self.tts, "语音服务", self.vendor)
        self.model, self.voice, self.endpoint, self.secret = (QLineEdit() for _ in range(4))
        for edit, size in ((self.model,180),(self.voice,240),(self.endpoint,512),(self.secret,2048)):
            edit.setMaxLength(size)
            edit.setClearButtonEnabled(True)
        self.end_row = row(self.tts, "接口地址", self.endpoint)
        self.secret.setEchoMode(QLineEdit.Password)
        self.secret.setPlaceholderText("仅保存在当前电脑")
        self.key_row = row(self.tts, "API Key", self.secret)
        self.model_row = row(self.tts, "模型", self.model)
        self.model_label = self.model_row.layout().itemAt(0).widget()
        self.voice_row = row(self.tts, "音色", self.voice)
        self.vendor_note = label("", "note", True)
        self.tts.addWidget(self.vendor_note)
        self.endpoint.textEdited.connect(self.host_edited)
        self.vendor.currentIndexChanged.connect(self.switch)
        self.info = box(parent, "安静陪伴", "info")
        self.info.addWidget(label("轻提示音和朗读都已关闭。桌宠照常用动作、表情和气泡回应你。", "note", True))
        self.switch()
        self.select(self.mode, initial=True)
        parent.addStretch()

    def add_slider(self, layout, key, title, suffix="%"):
        low, high, _ = speech.SLIDERS[key]
        slider = self.tuning[key] = Slider(low, high, self.w.voice[key], suffix)
        return row(layout, title, slider)

    def reset(self):
        for k, slider in self.tuning.items():
            if k != "volume":
                slider.bar.setValue(speech.SLIDERS[k][2])

    def select(self, mode, initial=False):
        if not initial:
            self.w.audio.stop()
            self.dialog.feedback("")
        self.mode = mode
        self.preview.parentWidget().setVisible(mode != "off")
        self.info.parentWidget().setVisible(mode == "off")
        self.babble.parentWidget().setVisible(mode == "babble")
        self.tts.parentWidget().setVisible(mode == "tts")
        self.input.setVisible(mode in ("tts","babble"))
        self.sample.setVisible(mode == "local")
        self.listen.setEnabled(mode != "local" or voicebank.ARCHIVE.is_file())
        self.set_hint()

    def set_hint(self):
        self.hint.setText({
            "off":"一次只使用一种声音。选择后可先试听，保存时生效。",
            "cue":"碰一碰、喂点心或收到任务提醒时，听见一小串轻快的音符。",
            "local":("预录的本地台词可离线播放。AI 即兴回复只显示气泡，改名后录音用「本龙」自称。"
                     if voicebank.ARCHIVE.is_file() else "当前安装包没有附带预置录音。"),
            "babble":"选一种声线，试试不同的音高和语速。本地台词与 AI 回复都可以哔哔啵啵。",
            "tts":("本地台词和 AI 回复都用本机系统声音朗读，无需密钥。" if self.provider == "system" else
                   "试听和朗读会把相应文本发给所选服务，可能产生费用。可朗读本地台词和 AI 回复。")
        }[self.mode])

    def stash(self):
        if self.provider and self.provider != "system":
            current = {
                "endpoint": self.endpoint.text().strip() if self.provider == "custom" else PROVIDERS[self.provider].endpoint,
                "key":self.secret.text().strip(), "model":self.model.text().strip(), "voice":self.voice.text().strip()}
            if current != defaults(self.provider):
                self.profiles[self.provider] = current
            else:
                self.profiles.pop(self.provider, None)

    def host_edited(self, value):
        if self.provider == "custom":
            self.secret.clear()
            self.secret.setPlaceholderText("接口已改，请为新地址重新输入密钥")

    def switch(self, *_):
        if self.provider:
            self.stash()
            if self.w.audio.preview:
                self.w.audio.stop()
        self.provider = key = self.vendor.currentData()
        config = self.profiles.get(key, defaults(key))
        self.endpoint.setText(config["endpoint"])
        self.model.setText(config["model"])
        self.voice.setText(config["voice"])
        self.secret.setText(config["key"])
        self.secret.setPlaceholderText("本机服务可留空" if key == "custom" else "仅保存在当前电脑")
        self.model_label.setText("资源 ID" if key == "doubao" else "模型 ID" if key == "doubao3" else "模型")
        self.end_row.setVisible(key == "custom")
        for r in (self.key_row, self.model_row, self.voice_row):
            r.setVisible(key != "system")
        self.vendor_note.setText(PROVIDERS[key].hint)
        self.set_hint()

    def values(self):
        self.stash()
        choices = {k:v.value() for k,v in self.tuning.items()}
        choices.update(mode=self.mode, voice=self.timbre.currentData(), provider=self.provider)
        if self.mode == "tts":
            checked(self.provider, self.profiles.get(self.provider,{}))
        if self.mode == "local" and not voicebank.ARCHIVE.is_file():
            raise SpeechError("没有找到预置语音包，请选择其他声音。")
        return speech.options(choices), deepcopy(self.profiles)

    def audition(self):
        try:
            choices, profiles = self.values()
            text = self.input.text().strip()
            if self.mode == "local":
                text = self.sample.currentData()
                if self.w.pet_name != DEFAULT_NAME:
                    text = text.replace(DEFAULT_NAME, "本龙")
            if self.mode == "cue":
                text = "cloud"
            if not text or not choices["volume"]:
                raise SpeechError("请输入试听文本，并把音量调到零以上。")
            self.dialog.feedback("")
            self.w.audio.say(text, choices, profiles, cue="cloud", preview=True)
        except SpeechError as exc:
            self.dialog.feedback(str(exc))
