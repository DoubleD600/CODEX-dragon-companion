"""The optional built-in Codex companion is a separate, user-initiated install."""
from pathlib import Path
import sys
from threading import Event

from PySide6.QtCore import QObject, QRunnable, QThreadPool, Qt, Signal, Slot, QUrl, QSize
from PySide6.QtGui import QDesktopServices, QMovie
from PySide6.QtWidgets import QProgressBar

from . import codex_pet as pet, updates
from .option_widgets import box, button, label, row


class Deployment(QRunnable):
    def __init__(self, bridge):
        super().__init__()
        self.bridge = bridge

    def run(self):
        ctl = self.bridge
        try:
            message = pet.install(ctl.folder, ctl.progress.emit, ctl.cancel)
        except updates.UpdateError as error:
            message = str(error)
        except OSError:
            message = "未能写入伙伴文件。请检查目录权限，或退出 Codex 后重试。"
        except Exception:
            message = "未能读取伙伴包。请检查正式版中的文件并重试。"
        ctl.done.emit(message)


class Controller(QObject):
    done = Signal(str)
    progress = Signal(int,str)

    def __init__(self, parent):
        super().__init__(parent)
        self.cancel = Event()
        self.busy = False
        self.message = ""
        self.folder = pet.location()
        self.done.connect(self.end)

    def start(self):
        if self.busy:
            return
        self.cancel.clear()
        self.busy = True
        self.message = ""
        QThreadPool.globalInstance().start(Deployment(self))

    @Slot(str)
    def end(self, message):
        self.busy = False
        self.message = message


class CompanionPage(QObject):
    def __init__(self, dialog, parent):
        super().__init__(dialog)
        self.w = w = dialog.w
        if w.pet_install is None:
            w.pet_install = Controller(w)
        self.ctl = ctl = w.pet_install
        self.animation = None
        self.preview = label("")
        self.preview.setAlignment(Qt.AlignCenter)
        self.preview.setVisible(False)
        parent.addWidget(self.preview)
        main = box(parent, spacing=8)
        self.badge = label("", "title")
        main.addWidget(self.badge)
        main.addWidget(label("从 GitHub 最新正式版获取伙伴包，连接失败时使用备用站点。只更新本机的 longlong 伙伴，保留其他伙伴和自定义名称。", "note", True))
        self.bar = QProgressBar()
        self.bar.setTextVisible(False)
        self.bar.setFixedHeight(6)
        main.addWidget(self.bar)
        self.info = label("", "note", True)
        main.addWidget(self.info)
        self.action = button("下载并部署",self.start,"primary")
        self.open_folder = button("打开目录",self.open_path)
        self.stop = button("取消部署",self.abort)
        row(main,"",self.action,self.stop,self.open_folder,None)
        help_box = box(parent,"部署之后","info",spacing=6)
        help_box.addWidget(label("在 Codex 的「设置 → 智能伙伴」中刷新并选中龙龙，输入 /pet 显示。若没有刷新入口，请重新打开客户端。", "note", True))
        parent.addStretch()
        ctl.done.connect(self.finished)
        ctl.progress.connect(self.progress)

    def activate(self, visible):
        if not visible:
            if self.animation:
                self.animation.stop()
                self.preview.clear()
                self.animation.deleteLater()
                self.animation = None
            self.preview.hide()
            return
        self.finished(self.ctl.message)
        if self.animation:
            return
        base = Path(sys.executable).parent if getattr(sys,"frozen",False) else Path(__file__).parents[2]
        if sys.platform == "darwin" and getattr(sys, "frozen", False):
            base = base.parent / "Resources"
        path = base/"docs/media/codex-pet.webp"
        if path.is_file():
            self.animation = QMovie(str(path))
            self.animation.setScaledSize(QSize(388,212))
            if self.animation.isValid():
                self.preview.setMovie(self.animation)
                self.preview.show()
                if self.w.reduced:
                    self.animation.jumpToFrame(0)
                else:
                    self.animation.start()

    def open_path(self):
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.ctl.folder)))

    def start(self):
        self.ctl.start()
        self.finished("")
        self.progress(0,"正在获取公开发行信息…")

    def abort(self):
        self.ctl.cancel.set()
        self.stop.setEnabled(False)
        self.info.setText("正在取消…")

    @Slot(int,str)
    def progress(self, percent, message):
        self.bar.setRange(0,100 if percent else 0)
        self.bar.setValue(percent)
        self.info.show()
        self.info.setText(message)

    @Slot(str)
    def finished(self, message):
        valid = True
        try:
            state = pet.status(self.ctl.folder)
        except (updates.UpdateError,OSError) as exc:
            valid = False
            state = "请先检查伙伴目录"
            message = str(exc) if isinstance(exc,updates.UpdateError) else "暂时无法访问 Codex 伙伴目录。"
        self.badge.setText("龙龙   ·   "+state)
        self.info.setText(message)
        self.info.setVisible(bool(message))
        self.stop.setVisible(self.ctl.busy)
        self.stop.setEnabled(not self.ctl.cancel.is_set())
        self.bar.setVisible(self.ctl.busy)
        self.action.setEnabled(not self.ctl.busy and valid)
        self.action.setText("检查并更新" if self.ctl.folder.is_dir() else "下载并部署")
        self.open_folder.setEnabled(self.ctl.folder.is_dir())
