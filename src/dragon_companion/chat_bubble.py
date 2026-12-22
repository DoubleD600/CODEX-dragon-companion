"""Chat lives inside the pet window. The input is a native child for IME support."""
from pathlib import Path

from PySide6.QtCore import QEvent, QPointF, QRectF, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFontMetrics, QIcon, QPainter, QPainterPath, QPixmap, QTextDocument
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (QFileDialog, QFrame, QMenu, QMessageBox, QPlainTextEdit,
                               QPushButton, QTextBrowser, QWidget)

from .dialogue import USER_LIMIT
from .completion import suggestion
from .face import ink, star
from .identity import menu_text
from .menus import STYLE, item
from .openai_api import USAGE
from .panel import LILAC, card, gradient, symbol, wrap_line

WIDTH = 310
SHEET = """
QTextBrowser, QPlainTextEdit {background:transparent; border:0; color:#382d50;
                             selection-color:white; selection-background-color:#8664bc;}
QPlainTextEdit {background:white; border-radius:14px; border:1px solid #dfd4f3; padding:3px 6px;}
QPlainTextEdit:focus {border-color:#ad93dc;}
QPushButton {background:#eee6fd; color:#6c48a3; border:0; border-radius:11px; padding:0;}
QPushButton:hover {background:#e1d3f9;}
QPushButton#quiet {color:#745697; background:transparent;}
QPushButton#quiet:hover {background:#efe8fc;}
QPushButton#send {color:white; background:#7752b2; border-radius:14px;}
QPushButton#send:hover {background:#68439e;}
QPushButton#send:disabled {color:#9887b9; background:#eae2f8;}
QPushButton#login {color:white; background:#151515; border-radius:16px;}
QPushButton#login:hover {background:#353535;}
QScrollBar:vertical {background:transparent; width:6px; margin:0;}
QScrollBar::handle:vertical {background:#d6c7f0; min-height:16px; border-radius:3px;}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {height:0;}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {background:transparent;}
"""


def sign_in_icon(assets):
    svg = QSvgRenderer(str(assets / "chatgpt-logo-white.svg"))
    if not svg.isValid():
        return QIcon()
    image = QPixmap(54, 54)
    image.fill(Qt.transparent)
    painter = QPainter(image)
    svg.render(painter)
    painter.end()
    return QIcon(image)


class Composer(QPlainTextEdit):
    submit = Signal()
    collapse = Signal()

    def __init__(self, parent):
        super().__init__(parent)
        self.ime = False
        self.hint = ""
        self.context = ("", "", "", False)
        self.cursorPositionChanged.connect(self.update_hint)
        self.selectionChanged.connect(self.update_hint)
        self.textChanged.connect(self.update_hint)

    def update_context(self, name, scene, line, enabled):
        context = (name, scene, line[:120], enabled)
        if self.context != context:
            self.context = context
            self.update_hint()

    def update_hint(self):
        name, scene, line, enabled = self.context
        cur = self.textCursor()
        suffix = ""
        if (enabled and self.hasFocus() and not self.ime and cur.atEnd() and not cur.hasSelection()
                and self.document().characterCount() <= 121):
            suffix = suggestion(cur.block().text(), name, scene, line)
        self.hint = suffix
        self.setPlaceholderText("" if suffix or self.ime else "和" + name + "说句话…")
        self.viewport().update()

    def inputMethodEvent(self, event):
        self.ime = bool(event.preeditString())
        super().inputMethodEvent(event)
        self.update_hint()

    def focusInEvent(self, event):
        super().focusInEvent(event)
        self.update_hint()

    def focusOutEvent(self, event):
        super().focusOutEvent(event)
        self.ime = False
        self.update_hint()

    def visible_hint(self):
        if not self.hint or self.ime or not self.hasFocus():
            return False
        r = self.cursorRect()
        return (self.viewport().rect().intersects(r) and self.viewport().width()-r.right() >
                self.fontMetrics().horizontalAdvance(self.hint) + 37)

    def event(self, event):
        # Qt normally handles Tab in focus navigation, before keyPressEvent.
        if (event.type() in (QEvent.ShortcutOverride, QEvent.KeyPress)
                and event.key() == Qt.Key_Tab and event.modifiers() == Qt.NoModifier):
            if self.ime:
                # The platform IME has already had the first chance to handle the key.
                # Do not move focus to Send if composition is still pending.
                event.accept()
                return True
            if self.visible_hint():
                if event.type() == QEvent.KeyPress and not event.isAutoRepeat():
                    cursor = self.textCursor()
                    cursor.beginEditBlock()
                    cursor.insertText(self.hint)
                    cursor.endEditBlock()
                    self.setTextCursor(cursor)
                event.accept()
                return True
        return super().event(event)

    def paintEvent(self, event):
        super().paintEvent(event)
        if not self.visible_hint():
            return
        r = self.cursorRect()
        p = QPainter(self.viewport())
        p.setRenderHint(QPainter.Antialiasing)
        p.setFont(self.font())
        size = self.fontMetrics().horizontalAdvance(self.hint)
        x, y = r.right()+2, r.y()+r.height()/2
        p.setPen(QColor("#9286aa"))
        p.drawText(QRectF(x, y-12, size+3, 24), Qt.AlignLeft | Qt.AlignVCenter, self.hint)
        key = QRectF(x+size+5, y-8, 26, 16)
        p.setPen(ink("#d5c6eb", .8))
        p.setBrush(QColor("#f4effc"))
        p.drawRoundedRect(key, 4, 4)
        font = self.font()
        font.setPixelSize(10)
        p.setFont(font)
        p.setPen(QColor("#735999"))
        p.drawText(key, Qt.AlignCenter, "Tab")
        p.end()

    def keyPressEvent(self, event):
        if self.ime and event.key() in (Qt.Key_Return, Qt.Key_Enter, Qt.Key_Escape):
            event.accept()
            return
        if event.key() == Qt.Key_Escape:
            self.collapse.emit()
        elif (event.key() in (Qt.Key_Return, Qt.Key_Enter)
              and not event.modifiers() & Qt.ShiftModifier):
            if not event.isAutoRepeat():
                self.submit.emit()
        else:
            super().keyPressEvent(event)


class IconButton(QPushButton):
    def __init__(self, parent, glyph, title, action):
        super().__init__(parent)
        self.glyph = glyph
        self.clicked.connect(lambda _=False: action())
        self.setAccessibleName(title)
        self.setToolTip(title)
        self.setCursor(Qt.PointingHandCursor)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        if self.underMouse() or self.hasFocus():
            card(p, QRectF(self.rect()), 10, "#eee6fc", None)
        symbol(p, self.glyph, self.width()/2, self.height()/2, LILAC if self.isEnabled() else "#cfc6dd")
        p.end()


class ChatBubble(QWidget):
    def __init__(self, controller):
        w = controller.w
        super().__init__(w)
        self.chat, self.w = controller, w
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setFont(w.font(13))
        self.setStyleSheet(SHEET)
        self.setAccessibleName("桌宠对话气泡")
        self.over, self.tip, self.top = True, WIDTH/2, 7
        self.height_hint = 130
        self.writing, self.answer, self.cursor_index = True, "", -1
        self.plain = self.context_scene = ""
        self.plan_prompt = ""
        self.mode = ""
        self.body = QTextBrowser(self)
        self.body.setFrameStyle(QFrame.NoFrame)
        self.body.setReadOnly(True)
        self.body.setOpenExternalLinks(False)
        self.body.setOpenLinks(False)
        self.body.setFont(w.font(14))
        self.body.document().setDocumentMargin(0)
        self.body.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.body.setAccessibleName("当前消息")
        self.body.viewport().installEventFilter(self)
        self.edit = Composer(self)
        self.edit.setTabChangesFocus(True)
        self.edit.setFont(w.font(14))
        self.edit.document().setDocumentMargin(1)
        self.edit.setAccessibleName("输入消息")
        self.edit.setToolTip("Tab 补全浅色建议，Enter 发送，Shift + Enter 换行，Esc 收起")
        self.edit.submit.connect(self.submit)
        self.edit.collapse.connect(self.fold)
        self.edit.textChanged.connect(self.input_changed)
        self.send = self.button("发送", self.submit, "send")
        self.reply_button = self.button("接话", self.expand)
        self.usage = self.button("正在使用 ChatGPT 套餐  ·  管理用量", self.manage, "quiet")
        self.usage.setFont(w.font(11))
        self.login = self.button("Continue with ChatGPT", self.continue_login, "login")
        self.login.setIcon(sign_in_icon(w.assets))
        self.login.setIconSize(QSize(17,17))
        self.start = self.button("开启 AI 对话", self.enable)
        self.agree = self.button("同意并开启", self.accept_plan, "send")
        self.decline = self.button("先不了", self.fold)
        self.billing = self.button("管理用量", self.manage, "send")
        self.stop = self.button("取消", self.cancel)
        self.back = IconButton(self, "prev", "看上一句", lambda: self.browse(-1))
        self.forward = IconButton(self, "next", "看下一句", lambda: self.browse(1))
        self.options = IconButton(self, "menu", "账号、模式、模型和会话管理", self.settings)
        self.dismiss = IconButton(self, "x", "收起对话", self.fold)
        self.menu = QMenu(self)
        self.menu.setStyleSheet(STYLE)
        self.menu.setFont(w.font(13))
        self.timeout = QTimer(self)
        self.timeout.setSingleShot(True)
        self.timeout.timeout.connect(self.rest)
        self.hide()

    def button(self, text, slot, key=""):
        b = QPushButton(text, self)
        b.setObjectName(key)
        b.setAutoDefault(False)
        b.setFont(self.w.font(12, True))
        b.clicked.connect(lambda _=False: slot())
        b.setCursor(Qt.PointingHandCursor)
        return b

    def preferred(self):
        return QSize(WIDTH, self.height_hint)

    def present(self):
        w = self.w
        w.stop_showcase()
        w.expanded = w.hovered = w.mind.manual_nap = w.mind.asleep = False
        w.perch.clear()
        w.audio.stop()
        w.mind.last_touch = w.clock()
        if not w.mind.in_chat:
            w.mind.in_chat = True
            self.answer = self.chat.line()
            if w.speaking() and w.mind.action.speakable:
                self.context_scene = w.mind.action.kind
                self.chat.last_line = None
                self.answer = w.mind.action.text
            if w.mind.action.priority != 2 or w.mind.action.generated:
                w.mind.dismiss(w.clock())
        self.expand()
        self.show()
        self.raise_()
        self.focus_input()

    def resume(self):
        self.writing, self.answer, self.cursor_index = True, "", -1
        self.plan_prompt = self.context_scene = ""
        self.timeout.stop()

    def expand(self):
        self.timeout.start(60000)
        self.writing = True
        self.cursor_index = -1
        self.sync()
        self.focus_input()

    def focus_input(self):
        if self.w.mind.in_chat and self.mode == "type":
            self.w.activateWindow()
            self.edit.setFocus(Qt.MouseFocusReason)

    def reply(self, text):
        self.answer, self.writing, self.cursor_index = text, False, -1
        self.context_scene = ""
        self.timeout.start(min(120000, 20000 + 180 * len(text)))

    def rest(self):
        if self.underMouse() or self.menu.isVisible() or self.chat.job_kind:
            self.timeout.start(5000)
        elif self.writing and self.edit.isVisible() and self.edit.hasFocus():
            self.timeout.start(30000)
        else:
            self.fold()  # Folding a forgotten composer never erases a draft.

    def fold(self):
        self.timeout.stop()
        self.menu.hide()
        self.hide()
        self.w.mind.in_chat = False
        self.answer, self.cursor_index = "", -1
        self.plan_prompt = self.context_scene = ""
        if self.chat.job_kind == "login":
            self.chat.cancel.set()
        if self.w.mind.action.kind in ("chat", "chat_wait", "plan_limit"):
            self.w.audio.stop()
            self.w.routine.cancel()
            self.w.mind.dismiss(self.w.clock())
        if not self.w.quitting and self.w.isVisible() and not self.w.paused:
            self.w.hovered = False
            self.w.mind.last_touch = self.w.clock()
            self.w.ensure_geometry()
            self.w.update()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            self.fold()
        else:
            super().keyPressEvent(event)

    def eventFilter(self, obj, event):
        if (event.type() == QEvent.MouseButtonRelease and obj is self.body.viewport()
                and event.button() == Qt.LeftButton and self.mode == "answer"
                and not self.body.textCursor().hasSelection()):
            self.expand()
        return super().eventFilter(obj, event)

    def browse(self, step):
        if self.chat.different_owner:
            return
        messages = self.chat.thread.messages
        index = self.cursor_index
        if index < 0:
            index = len(messages) - int(bool(self.answer and messages and self.answer == messages[-1]["content"]))
        self.cursor_index = max(0, index + step)
        if self.cursor_index >= len(messages):
            self.cursor_index = -1
        self.writing = False
        self.timeout.start(35000)
        self.sync()

    def copy(self):
        from PySide6.QtWidgets import QApplication
        QApplication.clipboard().setText(self.plain)

    def input_changed(self):
        value = self.edit.toPlainText().strip()
        self.send.setEnabled(0 < len(value) <= USER_LIMIT)
        self.send.setToolTip("发送  ·  Enter" if len(value) <= USER_LIMIT else f"最多 {USER_LIMIT} 个字符")
        old, new = getattr(self, "multiline", False), self.edit.document().lineCount() > 1
        self.multiline = new
        if old != new and self.mode == "type" and self.w.mind.in_chat:
            self.sync()

    def submit(self):
        if self.mode == "type" and self.send.isEnabled():
            self.chat.send(self.edit.toPlainText())

    def cancel(self):
        self.chat.cancel.set()
        self.stop.setEnabled(False)

    def state(self):
        c = self.chat
        if c.job_kind in ("login", "logout", "models", "ask") or c.question:
            action = {"login": "我在这里等你。请在浏览器里确认登录。", "logout": "正在退出账号…",
                      "models": "让我看看，有哪些模型可以用…"}
            return "pending", action.get(c.job_kind, c.preview_text or "…")
        if not c.thread or not c.accounts:
            return "problem", c.status
        if not c.different_owner and 0 <= self.cursor_index < len(c.thread.messages):
            return "answer", c.thread.messages[self.cursor_index]["content"]
        if not c.accounts.available:
            return "login", c.status or "想和我聊天吗？登录后可使用符合条件的 ChatGPT Plus / Pro 套餐或点数。"
        if not c.enabled and self.plan_prompt == "consent":
            extra = ("场景即兴也会使用套餐，只发场景说明，自动触发间隔至少三分钟。"
                     if c.options["scene_ai"] else "已关场景即兴，只在手动发送时请求回复。")
            return "consent", ("已连接 ChatGPT。将输入和近期桌宠对话交给 OpenAI，使用套餐或点数。"
                               "不附带 Codex 内容。" + extra)
        if not c.enabled and self.plan_prompt == "limit":
            return "limit", c.status
        if not c.enabled:
            return "local", c.status or "平时我用本地台词。想和我打字聊天，就开启 AI 对话吧。"
        if c.different_owner:
            return "problem", "这是另一个账号的对话。点右上角的菜单切回原账号，或导入、重置对话。"
        if self.writing:
            return "type", c.status or self.answer or c.line() or "嗯？我在听。"
        return "answer", self.answer or c.status or "我在这儿。"

    def sync(self):
        if not self.w.mind.in_chat:
            return
        previous = self.mode
        mode, value = self.state()
        self.mode = mode
        self.plain = value
        metrics = QFontMetrics(self.body.font())
        if mode in ("type", "answer") and "\n" not in value and len(value) < 42:
            lines = wrap_line(value, metrics, WIDTH-54)
            if all(metrics.horizontalAdvance(line) <= WIDTH-54 for line in lines):
                value = "\n".join(lines)
        if value != self.body.toPlainText():
            self.body.setPlainText(value)
            self.body.verticalScrollBar().setValue(0)
        # A hidden QTextBrowser still has its old viewport size on the first layout.
        measure = QTextDocument()
        measure.setDefaultFont(self.body.font())
        measure.setDocumentMargin(0)
        measure.setPlainText(value)
        measure.setTextWidth(WIDTH - 52)
        self.lines_height = max(25, min(5*metrics.lineSpacing(), int(measure.size().height()) + 4))
        self.input_height = 57 if getattr(self, "multiline", False) else 36
        extra = {"type": self.input_height+24, "login": 42, "local": 36, "consent": 58, "limit": 36}.get(mode, 0)
        if self.writing and not self.timeout.isActive():
            self.timeout.start(60000)
        self.height_hint = 7 + 33 + self.lines_height + extra + 11 + 17
        self.w.ensure_geometry()
        self.controls()
        self.update()
        self.w.update()
        if self.isVisible() and mode == "type" and previous != mode:
            self.focus_input()

    def place(self, rect, above, tip):
        self.over, self.tip = above, tip - rect.x()
        self.top = 7 if above else 17
        self.setGeometry(rect)
        self.controls()
        self.update()

    def controls(self):
        mode = self.mode
        w, t = self.width(), self.top
        x = w - 37
        y = t + 5
        self.dismiss.setGeometry(x, y, 25, 24)
        self.options.setGeometry(x-28, y, 25, 24)
        self.options.setEnabled(not self.chat.job_kind)
        self.reply_button.setVisible(mode == "answer" and self.chat.enabled)
        self.reply_button.setGeometry(x-85, y, 54, 24)
        self.stop.setVisible(mode == "pending" and self.chat.job_kind != "logout")
        self.stop.setEnabled(not self.chat.cancel.is_set())
        self.stop.setGeometry(x-85, y, 54, 24)
        msgs = self.chat.thread.messages if self.chat.thread else []
        paging = bool(msgs and not self.chat.different_owner and mode in ("type", "answer"))
        for i, b in enumerate((self.back, self.forward)):
            b.setVisible(paging)
            px = x - (141 if mode == "answer" else 82) + 26*i
            b.setGeometry(px, y, 24, 24)
        self.back.setEnabled(self.cursor_index != 0)
        self.forward.setEnabled(self.cursor_index >= 0 and self.cursor_index + 1 < len(msgs))
        self.body.setGeometry(19, t+33, w-38, self.lines_height)
        y = t + 34 + self.lines_height
        self.edit.setVisible(mode == "type")
        self.send.setVisible(mode == "type")
        self.login.setVisible(mode == "login")
        self.start.setVisible(mode == "local")
        self.agree.setVisible(mode == "consent")
        self.billing.setVisible(mode == "limit")
        self.decline.setVisible(mode in ("consent", "limit"))
        self.decline.setText("先用本地台词" if mode == "limit" else "先不了")
        self.decline.setGeometry(w//2-114, y+3, 104, 31)
        self.agree.setGeometry(w//2+8, y+3, 106, 31)
        self.billing.setGeometry(w//2+8, y+3, 106, 31)
        self.usage.setText("管理 ChatGPT 用量  ·  ⋯ 可关场景即兴" if mode == "consent" else "正在使用 ChatGPT 套餐  ·  管理用量")
        self.usage.setVisible(mode in ("type", "consent"))
        self.edit.setGeometry(15, y, w-90, self.input_height)
        self.send.setGeometry(w-69, y + self.input_height-33, 54, 31)
        self.usage.setGeometry(16, y+(36 if mode == "consent" else self.input_height)+1, w-32, 21)
        self.login.setGeometry((w-218)//2, y+3, 218, 34)
        self.start.setGeometry((w-135)//2, y+2, 135, 30)
        self.send.setEnabled(bool(self.edit.toPlainText().strip()) and len(self.edit.toPlainText().strip()) <= USER_LIMIT)
        self.edit.update_context(self.w.pet_name, self.context_scene, self.answer,
                                 mode == "type" and self.chat.options["tab_complete"])

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        t, x = self.top, self.tip
        rect = QRectF(7,t,self.width()-14,self.height()-24)
        card(p, rect, 20, gradient(rect, "#ffffff", "#faf6ff"), "#d8c9ec", True)
        dy, y = (1, rect.bottom()) if self.over else (-1, rect.top())
        path = QPainterPath(QPointF(x-10, y-dy))
        path.quadTo(x-2, y+13*dy, x+3, y+10*dy)
        path.lineTo(x+10, y-dy)
        p.setPen(ink("#d8c9ec", 1))
        p.setBrush(QColor("#faf6ff" if self.over else "#ffffff"))
        p.drawPath(path)
        star(p, 27, t+18, 6.6, "#aa7de9")
        star(p, 33, t+12, 3, "#ffc15d")
        p.setPen(QColor(LILAC))
        p.setFont(self.w.font(12,True))
        name = self.w.pet_name
        if self.chat.thread and 0 <= self.cursor_index < len(self.chat.thread.messages):
            msg = self.chat.thread.messages[self.cursor_index]
            name = ("我" if msg["role"] == "user" else name) + "  ·  " + str(self.cursor_index+1)
        room = min(b.x() for b in (self.options, self.back, self.stop, self.reply_button) if not b.isHidden()) - 45
        p.drawText(QRectF(41, t+5, room, 24), Qt.AlignLeft | Qt.AlignVCenter,
                   QFontMetrics(p.font()).elidedText(name, Qt.ElideRight, room))
        p.end()

    def guarded(self, fn):
        try:
            fn()
        except (OSError, ValueError, RecursionError):
            self.chat.status = "无法读写，请检查文件格式、位置或本机权限。原对话仍在。"
            self.chat.refresh()

    def settings(self):
        c, menu = self.chat, self.menu
        menu.clear()

        def add(parent, title, fn, checked=None):
            return item(parent, menu_text(title), lambda: self.guarded(fn), checked)

        add(menu, "复制这句话", self.copy)
        if not c.accounts or not c.thread:
            menu.popup(self.options.mapToGlobal(self.options.rect().bottomLeft()))
            return
        if c.thread.messages and not c.different_owner:
            add(menu, "翻看对话", lambda: self.browse(-1))
        menu.addSeparator()
        add(menu, "本地台词", lambda: c.change("chat_ai", False), not c.enabled)
        add(menu, "AI 对话", self.enable, c.enabled)
        for k, title in (("dragon_mode", "龙娘模式"), ("scene_ai", "场景即兴 · 使用套餐"),
                         ("tab_complete", "Tab 补全 · 本机")):
            if k == "dragon_mode" and self.w.persona:
                add(menu, "自定义人格卡 · 编辑…", lambda: self.w.open_options(2))
                continue
            add(menu, title, lambda key=k: self.option(key, not c.options[key]), c.options[k])
        add(menu, "人格与动作…", lambda: self.w.open_options(2))
        if c.enabled:
            models = menu.addMenu("选择模型")
            selected = c.accounts.current.get("model")
            if c.catalog and selected not in dict(c.catalog):
                selected = c.catalog[0][0]
            for slug, name in c.catalog:
                add(models, name, lambda key=slug: c.choose_model(key), selected == slug)
            models.addSeparator()
            add(models, "刷新可用模型", c.fetch_models)
        account = menu.addMenu("ChatGPT 账号")
        for i, (key, entry) in enumerate(c.accounts.data["accounts"].items(), 1):
            state = "已退出" if not entry.get("signed") else "当前" if key == c.accounts.active else "切换"
            label = str(i) + "  " + (entry.get("email") or "ChatGPT") + "  ·  " + state
            add(account, label, lambda k=key: self.choose(k))
        if c.accounts.current.get("signed"):
            account.addSeparator()
            add(account, "重新授权", lambda: c.login(c.accounts.active))
            add(account, "退出当前账号", c.logout)
        if c.accounts.data.get("pending"):
            add(account, "继续未完成的注册", c.login)
            add(account, "放弃上次注册", c.accounts.clear_pending)
        else:
            add(account, "Continue with ChatGPT  ·  添加账号", c.login)
        add(menu, "管理 ChatGPT 用量", self.manage)
        menu.addSeparator()
        add(menu, "导入对话…", self.import_file)
        add(menu, "导出对话…", self.export_file).setEnabled(bool(c.thread.messages and not c.different_owner))
        add(menu, "重置对话…", self.reset)
        menu.popup(self.options.mapToGlobal(self.options.rect().bottomLeft()))

    def choose(self, key):
        c = self.chat
        if not c.accounts.data["accounts"][key].get("signed"):
            c.login(key)
        elif c.accounts.active != key:
            c.select_account(key)

    def continue_login(self):
        a = self.chat.accounts
        self.chat.login(a.active if a.active and not a.available else "")

    def manage(self):
        self.w.safe(lambda: self.w.desktop.open_url(USAGE))

    def welcome(self):
        self.plan_prompt = "consent"
        self.sync()

    def limit(self):
        self.plan_prompt = "limit"
        self.cursor_index = -1
        self.writing = True
        self.timeout.start(60000)
        self.sync()

    def confirm(self, title, body, yes):
        box = QMessageBox(self)
        box.setWindowTitle(title)
        box.setTextFormat(Qt.PlainText)
        box.setText(title)
        box.setInformativeText(body)
        button = box.addButton(yes, QMessageBox.AcceptRole)
        box.addButton("取消", QMessageBox.RejectRole)
        box.exec()
        return box.clickedButton() is button

    def enable(self):
        c = self.chat
        if c.enabled:
            return
        if not c.accounts or not c.accounts.available:
            c.change("chat_ai", True)
            return
        self.cursor_index = -1
        self.writing = True
        self.welcome()

    def accept_plan(self):
        if self.mode == "consent" and self.plan_prompt == "consent":
            self.chat.change("chat_ai", True)
            self.focus_input()

    def option(self, key, checked):
        c = self.chat
        if key == "scene_ai" and checked and c.enabled:
            checked = self.confirm("让桌宠即兴搭话？", "互动和自动场景会向 OpenAI 发送场景说明，使用套餐或点数。"
                                   "不附带私聊和 Codex 内容。自动触发最短间隔 3 分钟。", "开启")
        c.change(key, checked)

    def import_file(self):
        path, _ = QFileDialog.getOpenFileName(self, "导入桌宠对话", "", "桌宠对话 (*.json)")
        if not path:
            return
        def load():
            messages = self.chat.thread.imported(Path(path))
            if self.confirm("替换唯一的对话？", f"导入 {len(messages)} 条消息并清除现有记录及草稿。"
                            "下一次发送时会使用导入的上下文，请只导入可信文件。", "替换并导入"):
                self.chat.replace(messages)
        self.guarded(load)

    def export_file(self):
        path, _ = QFileDialog.getSaveFileName(self, "导出为明文 JSON，请妥善保存", "dragon-chat.json",
                                               "桌宠对话 (*.json)")
        if path:
            def save():
                self.chat.thread.export_to(Path(path))
                self.chat.status = "已导出明文对话。请妥善保管这个文件。"
                self.chat.refresh()
            self.guarded(save)

    def reset(self):
        if self.confirm("清空这段对话？", "本机消息和草稿会被清除，无法撤销。已导出的文件不受影响。", "重置对话"):
            self.guarded(lambda: self.chat.replace([]))
