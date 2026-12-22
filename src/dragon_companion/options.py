"""Modeless, per-user desktop companion preferences."""
from PySide6.QtCore import Qt, QSize, QUrl, QTimer
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (QApplication, QButtonGroup, QDialog, QFrame, QHBoxLayout,
                               QLineEdit, QPlainTextEdit, QSpinBox, QStackedWidget, QVBoxLayout)

from . import __version__, trial_build, speech
from .breaks import NAMES
from .identity import DEFAULT_NAME, nickname
from .option_widgets import STYLE, icon, label, button, page, box, row, check, Combo, Slider
from .skins import SKINS, COSTUMES
from .speech_api import SpeechError
from .voice_page import VoicePage

REPO = "https://github.com/DoubleD600/CODEX-dragon-companion"
TITLES = ("外观与陪伴", "声音", "人格与动作", "休息提醒", "智能伙伴", "关于")


class Options(QDialog):
    def __init__(self, window):
        super().__init__(window, Qt.Dialog | Qt.WindowTitleHint | Qt.WindowCloseButtonHint | Qt.WindowStaysOnTopHint)
        self.w = w = window
        self.companion = None
        self.setWindowTitle(w.pet_name+" · 选项")
        self.setWindowIcon(w.icon)
        self.setAttribute(Qt.WA_DeleteOnClose)
        self.setFont(w.font(14))
        self.setStyleSheet(STYLE)
        tray = QHBoxLayout(self)
        tray.setSpacing(0)
        tray.setContentsMargins(0,0,0,0)
        rail = QFrame()
        rail.setObjectName("rail")
        rail.setFixedWidth(175)
        left = QVBoxLayout(rail)
        left.setContentsMargins(13,23,13,18)
        left.setSpacing(6)
        portrait = label("")
        portrait.setPixmap(w.icon.pixmap(QSize(86,86)))
        left.addWidget(portrait, 0, Qt.AlignCenter)
        title = label(w.pet_name, "brand")
        title.setText(title.fontMetrics().elidedText(w.pet_name, Qt.ElideRight, 137))
        title.setToolTip(w.pet_name)
        left.addWidget(title, 0, Qt.AlignCenter)
        left.addWidget(label("Dragon Companion", "small"), 0, Qt.AlignCenter)
        left.addSpacing(17)
        self.group = QButtonGroup(self)
        self.pages = QStackedWidget()
        for i, text in enumerate(TITLES):
            b = button("  "+text, lambda i=i:self.pages.setCurrentIndex(i), "nav")
            b.setIcon(icon(i))
            b.setIconSize(QSize(20,20))
            b.setCheckable(True)
            self.group.addButton(b, i)
            left.addWidget(b)
        left.addStretch()
        self.channel = f"v{__version__}" + ("  ·  试用版" if trial_build() else "")
        left.addWidget(label(self.channel,"small"), 0, Qt.AlignCenter)
        tray.addWidget(rail)
        right = QVBoxLayout()
        right.setSpacing(0)
        right.addWidget(self.pages)
        footer = QFrame()
        footer.setObjectName("bar")
        bottom = QHBoxLayout(footer)
        bottom.setContentsMargins(21,12,25,12)
        bottom.setSpacing(9)
        self.status = label("", "error", True)
        bottom.addWidget(self.status,1)
        bottom.addWidget(button("取消", self.reject))
        bottom.addWidget(button("保存", self.apply, "primary"))
        right.addWidget(footer)
        tray.addLayout(right,1)
        self.pages.currentChanged.connect(self.navigated)
        self.appearance(page(self.pages, TITLES[0], "给小白龙起个名字，挑好她在桌边陪你的样子。"))
        self.voice = VoicePage(self, page(self.pages,TITLES[1], ""))
        self.personality(page(self.pages,TITLES[2], "为 AI 对话和场景即兴设置风格。本地台词不受人格卡影响。"))
        self.reminders(page(self.pages,TITLES[3], "两种提醒独立计时。设置为 0 即可关闭。"))
        self.pet_page = page(self.pages,TITLES[4],"把龙龙装进 Codex。伙伴包独立更新，与桌宠版本号可以不同。")
        self.about(page(self.pages,TITLES[5],""))
        if w.private_error:
            self.feedback("人格与语音资料暂时无法读取，已保留原文件。")
        self.finished.connect(self.finish_audio)
        screen = w.screen() or QApplication.primaryScreen()
        rect = screen.availableGeometry()
        self.setMinimumSize(min(700, rect.width()-18), min(504, rect.height()-36))
        self.resize(min(804, rect.width()-28), min(664,rect.height()-50))
        self.move(rect.center()-self.rect().center())

    def navigated(self, index):
        self.group.button(index).setChecked(True)
        if index == 4 and self.companion is None:
            from .companion_page import CompanionPage
            self.companion = CompanionPage(self,self.pet_page)
        if self.companion:
            self.companion.activate(index == 4)
        if self.w.audio.preview:
            self.w.audio.stop()
        self.feedback("")

    def feedback(self, message):
        self.status.setText(message)

    def finish_audio(self, *_):
        if self.w.audio.preview:
            self.w.audio.stop()

    def appearance(self, parent):
        w = self.w
        art = box(parent, "名字与造型")
        self.name = QLineEdit(w.pet_name)
        self.name.setObjectName("nickname")
        row(art,"名字", self.name, button("恢复默认",lambda:self.name.setText(DEFAULT_NAME)))
        models = {k:v.replace("龙龙 · ", "") for k,v in SKINS.items()}
        self.skin = Combo(models,w.rig.skin)
        row(art,"形象",self.skin)
        self.costume = Combo({"":"默认造型",**COSTUMES},w.rig.costume)
        costume = row(art,"节日装",self.costume)
        self.skin.currentIndexChanged.connect(lambda *_:costume.setVisible(self.skin.currentData()=="crosspet"))
        costume.setVisible(w.rig.skin=="crosspet")
        self.zoom = Slider(70,180,round(w.zoom*100))
        row(art,"大小",self.zoom)
        self.friend = check(art,"让小泡一直陪在身边",w.rig.friend)
        behavior = box(parent,"桌边习惯")
        self.level = Combo({"quiet":"只在互动时说话", "normal":"偶尔搭话", "lively":"爱吐槽"}, w.mind.level)
        row(behavior,"说话频率",self.level)
        self.dock = check(behavior,"靠近左、右或底边时，探头偷看或趴着休息",w.dock)
        self.reduced = check(behavior,"减少动态效果，停用飞行位移",w.reduced)
        self.fine = check(behavior,"高分屏始终使用精细采样",w.rig.fine)
        behavior.addWidget(label("默认会根据显示比例调整画质。开启精细采样会增加绘制开销。","note",True))
        parent.addStretch()

    def personality(self, parent):
        w = self.w
        card = box(parent,"自定义人格卡",spacing=8)
        self.card = QPlainTextEdit()
        self.card.setAccessibleName("人格卡")
        self.card.setPlainText(w.persona)
        self.card.setPlaceholderText("写下性格、说话习惯和你喜欢的称呼。例如，平时话少，遇到开心的事会偷偷摇尾巴。用 {pet} 代表桌宠现在的名字。")
        self.card.setFixedHeight(119)
        self.card.setTabChangesFocus(True)
        card.addWidget(self.card)
        self.count = label("", "small")
        row(card,"",self.count, None, button("清空", self.card.clear))
        self.dragon = check(card,"使用预置龙娘性格",w.chat_options["dragon_mode"])
        self.card.textChanged.connect(self.card_status)
        self.card_status()
        card.addWidget(label("自定义后会停用预置语气。清空后恢复原选择。开启 AI 时，人格卡会随请求发给模型，请勿填入密钥。","note",True))
        controls = box(parent, "气泡与表演", spacing=5)
        self.scene = check(controls,"让 AI 即兴回应桌面事件（消耗套餐额度）",w.chat_options["scene_ai"])
        self.tab = check(controls,"按 Tab 接受本地输入建议",w.chat_options["tab_complete"])
        self.move_ai = check(controls,"允许 AI 在聊天时让桌宠飞到别处",w.allow_move)
        self.reduced.toggled.connect(lambda value:self.move_ai.setEnabled(not value))
        self.move_ai.setEnabled(not self.reduced.isChecked())
        if not w.preview:
            row(controls,"",label("登录、切换 AI 和管理会话请到聊天气泡。","note", True),None,
                button("前往聊天",lambda:self.apply(after=w.open_chat)))
        parent.addStretch()

    def card_status(self):
        value = self.card.toPlainText().strip()
        self.dragon.setEnabled(not value)
        self.count.setText(("自定义人格已启用" if value else "沿用预置风格") + f"   ·   {len(value)} / 6000")

    def reminders(self,parent):
        self.clocks = {}
        for key, title in NAMES.items():
            panel = box(parent,title + "提醒")
            value = QSpinBox()
            value.setRange(0,240)
            value.setButtonSymbols(QSpinBox.NoButtons)
            value.setSuffix(" 分钟")
            value.setSpecialValueText("关闭")
            value.setValue(self.w.breaks.minutes[key])
            self.clocks[key] = value
            row(panel,"提醒间隔",value,
                button("− 5",lambda v=value:v.setValue(v.value()-5)),
                button("+ 5",lambda v=value:v.setValue(v.value()+5)),
                button("试一下",lambda key=key:self.w.remind(key, sample=True)))
            panel.addWidget(label("离开电脑时暂停，回来后继续计时。" if key=="water" else
                                  "离开电脑满三分钟后重新计时。只查询空闲时长，不读取按键内容。","note",True))
            row(panel, "", button("刚喝过了" if key=="water" else "刚活动过了",
                                  lambda key=key:self.w.break_answer(key,False)),None)
        tip = box(parent, "安静时段", "info")
        tip.addWidget(label("专注、睡觉、聊天或隐藏桌宠时不会打扰你。等合适时机再提醒，也可以在气泡里选「等十分钟」。","note",True))
        parent.addStretch()

    def about(self,parent):
        intro = box(parent, "Dragon Companion   ·   " + self.channel)
        intro.addWidget(label("一只陪你看进度、在任务栏钓鱼、偶尔也需要摸摸头的小白龙。","",True))
        row(intro,"",button("项目主页",lambda:QDesktopServices.openUrl(QUrl(REPO))),
            button("素材与致谢",lambda:QDesktopServices.openUrl(QUrl(REPO+"/blob/main/ASSETS.md"))),None)
        basics = box(parent,"怎样和她玩")
        for text in ("按住 Shift 左右拖动 Live2D 模型，松手后她会自己回正。",
                     "右键选「陪我一会儿」里的「飞行与表演」，或在 AI 气泡里邀请她飞一段。",
                     "捏捏龙角、揉揉头，连戳几下看看她会不会脸红。"):
            basics.addWidget(label(text,"note",True))
        privacy = box(parent,"数据与声音")
        privacy.addWidget(label("聊天正文和账号保存在本机用户目录。启用 AI 后，手动聊天会附带近期对话，自动场景只提供事件描述和当前人格。在线朗读另向所选服务发送要读的文本。","note",True))
        privacy.addWidget(label("哔哔啵啵改编自 hakihakii / bibibobo（MIT）。语音合成与形象素材的说明随包提供。","note",True))
        if trial_build():
            privacy.addWidget(label("试用版使用独立配置。可手动检查正式版，确认前不会安装。","note",True))
        parent.addStretch()

    def apply(self, after=None):
        w = self.w
        try:
            name = nickname(self.name.text())
        except ValueError as err:
            self.pages.setCurrentIndex(0)
            self.name.setFocus()
            return self.feedback(str(err))
        try:
            voice, profiles = self.voice.values()
        except SpeechError as err:
            self.pages.setCurrentIndex(1)
            return self.feedback(str(err))
        card = self.card.toPlainText().strip()
        if len(card) > 6000:
            self.pages.setCurrentIndex(2)
            return self.feedback("人格卡请控制在 6000 字以内。")
        if card != w.persona or profiles != w.profiles:
            if w.private_error:
                return self.feedback("无法读取原资料，未覆盖人格或语音配置。")
            try:
                speech.save_private(w.private_path, card, profiles)
            except (OSError, ValueError):
                return self.feedback("无法保存本机私人设置，请检查目录权限。")
        w.audio.stop()
        w.last_voice_error = ""
        opts = dict(scene_ai=self.scene.isChecked(), dragon_mode=self.dragon.isChecked(),
                    tab_complete=self.tab.isChecked())
        if w.chat and (card != w.persona or any(w.chat_options[k] != opts[k] for k in opts)):
            w.chat.clear_scenes()
            w.chat.last_line = None
            if w.chat.job_kind=="ask":
                w.chat.cancel.set()
        w.voice, w.profiles, w.persona = voice, profiles, card
        w.chat_options.update(opts)
        w.routine.cancel()
        w.dock, w.allow_move = self.dock.isChecked(), self.move_ai.isChecked()
        w.reduced = w.mind.reduced = self.reduced.isChecked()
        w.rig.friend, w.rig.fine = self.friend.isChecked(), self.fine.isChecked()
        w.mind.level = self.level.currentData()
        w.resize_pet(self.zoom.value()/100,False)
        for k, control in self.clocks.items():
            if control.value() != w.breaks.minutes[k]:
                w.set_break(k,control.value())
        skin = self.skin.currentData()
        costume = self.costume.currentData() if skin=="crosspet" else ""
        if (skin, costume) != (w.rig.skin, w.rig.costume):
            w.set_skin(skin, costume)
        w.set_pet_name(name)
        w.save()
        if w.chat:
            w.chat.refresh()
        w.update()
        self.accept()
        if after:
            QTimer.singleShot(0, after)
