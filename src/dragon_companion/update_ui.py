"""The gift and consent sheet are rendered on the GUI thread. I/O is not."""
from math import sin
import sys
import threading

from PySide6.QtCore import QObject, QPointF, QRectF, QRunnable, QThreadPool, QTimer, Qt, Signal, Slot
from PySide6.QtGui import QColor, QLinearGradient, QPainterPath
from PySide6.QtWidgets import QDialog, QHBoxLayout, QLabel, QProgressBar, QPushButton, QTextBrowser, QVBoxLayout

from . import __version__, trial_build
from .face import ink, oval, star
from .motion import clamp

DAY = 24 * 60 * 60 * 1000


def gift(p, t):
    """A lilac parcel tied with a warm gold bow, local origin at the grip."""
    p.save()
    line = ink("#624776", 1.25)
    for i, (x, y) in enumerate(((-27, -13), (25, -23), (28, 8), (-23, 14))):
        f = .5 + .5 * sin(t * 4.4 + 1.8 * i)
        star(p, x, y - 2 * f, 2 + 3.8*f, "#fff3a8", twist=.2*f, stroke=ink("#d39b53", .85))
    gradient = QLinearGradient(-16, -11, 17, 16)
    gradient.setColorAt(0, QColor("#f2e9ff"))
    gradient.setColorAt(.6, QColor("#c7acf2"))
    gradient.setColorAt(1, QColor("#9c80dc"))
    p.setPen(line)
    p.setBrush(gradient)
    p.drawRoundedRect(QRectF(-17, -6, 34, 20), 4, 4)
    p.fillRect(QRectF(-16, -5, 32, 3), QColor("#9977ba"))
    p.setBrush(QColor("#f1dfff"))
    p.drawRoundedRect(QRectF(-19, -12, 38, 8), 3, 3)
    p.setBrush(QColor("#ffd181"))
    p.drawRoundedRect(QRectF(-4, -12, 8, 26), 1.5, 1.5)
    for sign in (-1, 1):
        path = QPainterPath(QPointF(0, -11))
        path.cubicTo(7*sign, -26, 19*sign, -22, 13*sign, -14)
        path.quadTo(9*sign, -11, 0, -11)
        p.drawPath(path)
    oval(p, 0, -13, 4, 3.6, "#ffe5a8", line)
    star(p, 0, 3, 7.1, "#fff9dd", 5, .08, ink("#ab705e", 1), .54)
    p.restore()


class Job(QRunnable):
    def __init__(self, controller, install):
        super().__init__()
        self.controller = controller
        self.install = install

    def run(self):
        from .updates import check, Cancelled, UpdateError
        c = self.controller
        try:
            if self.install:
                from .install import prepare
                result = prepare(self.install, c.progress.emit, c.cancel, c.config)
            else:
                result = check()
            c.finished.emit(result, "", False)
        except Cancelled as exc:
            c.finished.emit(None, str(exc), True)
        except UpdateError as exc:
            c.finished.emit(None, str(exc), False)
        except Exception:
            message = ("无法安装，请检查网络、可用空间和安装目录的写入权限。" if self.install else
                       "暂时无法获取正式版信息，稍后再试吧。")
            c.finished.emit(None, message, False)


class UpdateSheet(QDialog):
    def __init__(self, controller):
        w = controller.window
        super().__init__(w)
        self.controller = controller
        self.setWindowTitle(w.pet_name + " · 桌宠更新")
        self.setWindowFlag(Qt.WindowStaysOnTopHint)
        self.setFont(w.font(14))
        self.setMinimumWidth(392)
        self.setStyleSheet("""
          QDialog {background:#fbf9ff;}
          QLabel {color:#493b60;}
          QLabel#fine {color:#736187;}
          QTextBrowser {border:1px solid #e7def4; border-radius:10px; background:white;
                        color:#46395c; padding:8px; selection-background-color:#9763b7;}
          QPushButton {padding:9px 14px; border-radius:10px; background:#eee7f9; color:#604e78;}
          QPushButton:hover {background:#e5daf6;}
          QPushButton:disabled {color:#a49bab;}
          QPushButton#accept {background:#7151a4; color:white;}
          QPushButton#accept:hover {background:#624093;}
          QPushButton#link {padding-left:0; color:#674396; background:transparent;}
          QProgressBar {border:0; background:#ece3fb; border-radius:4px;}
          QProgressBar::chunk {border-radius:4px; background:#9472c6;}
        """)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 20, 22, 18)
        layout.setSpacing(12)
        self.title, self.info, self.fine = QLabel(), QLabel(), QLabel()
        self.title.setFont(w.font(19, True))
        self.fine.setObjectName("fine")
        self.fine.setFont(w.font(12))
        self.log = QTextBrowser()
        self.log.setOpenLinks(False)
        self.log.setFixedHeight(145)
        self.bar = QProgressBar()
        self.bar.setFixedHeight(8)
        self.bar.setTextVisible(False)
        for label in (self.title, self.info, self.fine):
            label.setTextFormat(Qt.PlainText)
            label.setWordWrap(True)
        for child in (self.title, self.info, self.log, self.bar, self.fine):
            layout.addWidget(child)
        row = QHBoxLayout()
        self.link = QPushButton("GitHub 发布页")
        self.link.setObjectName("link")
        self.link.clicked.connect(controller.page)
        self.later = QPushButton()
        self.later.clicked.connect(self.reject)
        self.yes = QPushButton()
        self.yes.setObjectName("accept")
        self.yes.clicked.connect(controller.accept)
        row.addWidget(self.link)
        row.addStretch()
        row.addWidget(self.later)
        row.addWidget(self.yes)
        layout.addLayout(row)
        for button in (self.yes, self.link, self.later):
            button.setAutoDefault(False)

    def reject(self):
        if self.controller.busy == "install":
            self.controller.cancel.set()
            self.later.setEnabled(False)
            self.info.setText("正在取消，请稍候…")
            return
        self.controller.pending = None
        self.controller.window.update()
        super().reject()

    def display(self, title, info, *, notes="", primary="", fine="", busy=False):
        self.title.setText(title)
        self.info.setText(info)
        self.log.setVisible(bool(notes))
        self.log.setPlainText(notes)
        self.fine.setText(fine)
        self.fine.setVisible(bool(fine))
        self.bar.setVisible(busy)
        self.bar.setRange(0, 0)
        self.later.setText("取消下载" if busy else "下次再说" if notes else "关闭")
        self.later.setEnabled(True)
        self.yes.setText(primary)
        self.yes.setVisible(bool(primary))
        self.adjustSize()


class UpdateController(QObject):
    finished = Signal(object, str, bool)
    progress = Signal(int, str)

    def __init__(self, window):
        super().__init__(window)
        self.window = window
        self.busy = ""
        self.pending = self.sheet = self.config = None
        self.cancel = threading.Event()
        self.finished.connect(self.done)
        self.progress.connect(self.on_progress)
        self.daily = QTimer(self)
        self.daily.setTimerType(Qt.TimerType.VeryCoarseTimer)
        self.daily.timeout.connect(self.auto_check)
        self.startup = QTimer(self)
        self.startup.setSingleShot(True)
        self.startup.timeout.connect(self.auto_check)

    def start(self, config=None):
        self.config = config
        if not self.window.preview:
            self.startup.start(5500)
            self.daily.start(DAY)

    def auto_check(self):
        if not self.busy and not self.window.preview and not (self.sheet and self.sheet.isVisible()):
            self.begin()

    def begin(self, release=None):
        if self.busy or self.window.preview:
            return
        self.startup.stop()
        self.cancel.clear()
        self.busy = "install" if release else "check"
        QThreadPool.globalInstance().start(Job(self, release))

    def page(self):
        from .updates import RELEASES
        url = self.pending.page if self.pending else RELEASES
        self.window.safe(lambda: self.window.desktop.open_url(url))

    def open(self):
        if self.window.preview:
            return
        if self.sheet is None:
            self.sheet = UpdateSheet(self)
        if not self.busy:
            if self.pending:
                self.offer()
            else:
                self.begin()
        if self.busy == "check":
            self.sheet.display("在找新包裹…", f"当前版本 {__version__} · 正在检查正式版")
        self.sheet.show()
        self.sheet.raise_()
        self.sheet.activateWindow()

    def offer(self):
        from .updates import LABELS
        r = self.pending
        primary = "下载并更新" if getattr(sys, "frozen", False) else "前往下载"
        self.sheet.display(f"要更新到 {r.version} 吗？",
                           f"当前 {__version__}  →  {r.version}   ·   {LABELS[r.device]}   ·   {r.size/1048576:.1f} MB",
                           notes=r.notes, primary=primary,
                           fine="校验通过后会自动重启并保留个人设置。旧程序不留备份，需要回退时可从 GitHub 下载历史版本。"
                           if getattr(sys, "frozen", False) else "源码运行时，请在发布页选择适合本机的安装包。")

    def accept(self):
        if self.busy:
            return
        if not self.pending:
            self.open()
        elif not getattr(sys, "frozen", False):
            self.page()
        else:
            self.sheet.display("正在拆包裹", "连接 GitHub…", busy=True)
            self.begin(self.pending)

    @Slot(int, str)
    def on_progress(self, pct, message):
        if self.sheet and not self.cancel.is_set():
            self.sheet.info.setText(message)
            self.sheet.bar.setRange(0, 100)
            self.sheet.bar.setValue(pct)
            if pct == 100:
                self.sheet.later.setEnabled(False)
                self.sheet.later.setText("正在校验")

    @Slot(object, str, bool)
    def done(self, result, message, cancelled):
        installing = self.busy == "install"
        self.busy = ""
        if self.window.quitting:
            return
        visible = self.sheet and self.sheet.isVisible()
        if message:
            if installing or visible:
                self.pending = None
                self.sheet.display("这次先不更新" if cancelled else "更新没有完成", message,
                                   primary="重试", fine="现有版本可以继续使用。历史安装包在 GitHub 发布页。")
            return
        if installing:
            self.sheet.hide()
            self.window.quit_app()
            return
        self.pending = result
        w = self.window
        w.update()
        if visible:
            if result:
                self.offer()
            else:
                if trial_build():
                    self.sheet.display("没有更高版本的正式版", f"正在使用 {__version__} 试用版。")
                else:
                    self.sheet.display("已是最新正式版", f"当前版本 {__version__} · 明天再帮你看一眼。")
        elif result:
            now = w.clock()
            if (w.isVisible() and not w.mind.quiet(now) and not w.mind.quota.empty
                    and not w.mind.asleep and not w.mind.manual_nap and not w.mind.busy
                    and not w.theater and not w.press_point and w.mind.action.until <= now):
                w.mind.play("gift", now, "gift", text=f"签收一下？{result.version} 藏在礼盒里。点开看看吧！",
                            seconds=6, priority=1)

    def allow_exit(self):
        if self.busy == "install":
            self.open()
            return False
        self.startup.stop()
        self.daily.stop()
        return True

    def paint(self, panel, painter, now, pose):
        w = self.window
        t = 0 if w.reduced else now
        origin = w.box.origin
        x, y = 52, 143 + 3 * sin(2.2*t)
        if pose == "gift" and w.rig.motion.q and w.rig.skin in ("live2d", "longlong"):
            q = w.rig.motion.q
            f = 1 if w.reduced else clamp((w.mind.action.until-now) / .72, 0, 1)
            f = f*f*(3-2*f)
            x += (160 + q.sway - x) * f
            y += (181 - q.lift + 1.4 * sin(3.6*t) - y) * f - 22 * sin(f * 3.14159)
        point = origin + QPointF(x, y)
        rect = QRectF(point.x()-25, point.y()-25, 50, 46)
        hover = panel.action(rect, "update", tip=f"拆开 {self.pending.version} 的更新礼盒")
        painter.save()
        painter.translate(point)
        painter.rotate(3*sin(2.6*t))
        if hover:
            painter.scale(1.08, 1.08)
        gift(painter, t)
        painter.restore()
