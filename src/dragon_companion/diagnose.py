"""Exercise the packaged renderer without logging in or touching the real pet."""
import hashlib
import json
from pathlib import Path

from PySide6.QtCore import Qt, QThreadPool
from PySide6.QtGui import QImage, QPainter
from PySide6.QtWidgets import QApplication

from . import __version__
from .rig import Rig, STAGE_W, STAGE_H
from .skins import ART
from .surface import DEPLETED, SHEET, FORMAT
from .cubism import FOLDER


def check_bubble(app, window):
    """Exercise packaged child widgets without requesting access or reading a profile."""
    from tempfile import TemporaryDirectory
    from .chat import Chat
    from .openai_api import PLAN

    with TemporaryDirectory() as temp:
        window.preview = False
        window.chat = c = Chat(window, Path(temp))
        try:
            window.mind.dismiss(window.clock())
            c.open()
            b = c.bubble
            if b.mode != "login" or b.isWindow() or b.login.icon().isNull():
                raise ValueError("Embedded sign-in control unavailable")
            c.accounts.data.update(active="offline", accounts={"offline": dict(
                client_id="offline", signed=True, subject="test", scopes=[PLAN], access_token="sample")})
            c.catalog = [("test", "演示")]
            c.options.update(chat_ai=True, scene_ai=False)
            c.refresh()
            b.edit.setPlainText("纸飞机呢？")
            app.processEvents()
            if not b.edit.isVisible() or not b.send.isEnabled() or b.body.geometry().intersects(b.edit.geometry()):
                raise ValueError("Composer unavailable")
            c.question = b.edit.toPlainText()
            c.present_answer("接住啦！", "wink", "offline")
            c.refresh()
            app.processEvents()
            if (b.mode != "answer" or b.edit.isVisible() or not b.reply_button.isVisible()
                    or b.plain != "接住啦！" or b.grab().isNull() or c.accounts.path.exists()):
                raise ValueError("Bubble unavailable")
        finally:
            c.stop()
            c.options.update(chat_ai=False, scene_ai=True)
            window.preview = True


def check_window(app):
    """Exercise the frozen Qt entry points with no prefs or real provider."""
    from .desktop import DesktopAdapter
    from .preview import FirstFlight, settings
    from .ui import PetWindow

    options = settings()
    window = PetWindow(options, FirstFlight(), DesktopAdapter(options))
    try:
        window.welcome()
        QThreadPool.globalInstance().waitForDone()
        app.processEvents()
        if not window.rig.live or not window.preview or window.tts or window.sound:
            raise ValueError("Invalid preview defaults")
        if [t.id for t in window.mind.tasks] != ["demo"]:
            raise ValueError("Offline task unavailable")
        if app.platformName() == "cocoa":
            if not window.testAttribute(Qt.WidgetAttribute.WA_MacAlwaysShowToolWindow):
                raise ValueError("The Mac companion would hide with the application")
            if window.icon.isNull() or not window.isVisible() or window.grab().isNull():
                raise ValueError("Cocoa did not show the companion")
            if "收进菜单栏" not in (action.text() for action in window.tray_menu.actions()):
                raise ValueError("Mac status menu unavailable")
        window.set_pet_name("小梨")
        app.processEvents()
        if not all("小梨" in line for line in (window.windowTitle(), window.tray.toolTip(),
                                          window.mind.action.text, window.mind.pick("voice_on"))):
            raise ValueError("Missing local nickname")
        window.set_pet_name("龙龙")
        window.hide()
        if window.timer.isActive() or window.refresh_timer.isActive() or window.audio._worker:
            raise ValueError("Hidden pet is still active")
        window.show_pet()
        if not (window.timer.isActive() and window.refresh_timer.isActive()):
            raise ValueError("Preview did not resume")
        check_bubble(app, window)
        window.open_options(1)
        dialog = window.options_dialog
        if dialog.pages.count()!=6 or dialog.voice.group.checkedButton().text() != "关闭":
            raise ValueError("Missing voice preferences")
        dialog.reject()
    finally:
        window.quitting = True
        window.tray.hide()
        window.close()
        QThreadPool.globalInstance().waitForDone()
        app.processEvents()
        window.deleteLater()


def verify(report: Path) -> int:
    app = QApplication.instance() or QApplication([])
    result = {"version": __version__, "ok": False, "platform": app.platformName()}
    try:
        rig = Rig(seed=9, skin="live2d")
        if not rig.live:
            raise RuntimeError("Live2D unavailable")
        result["model_sha256"] = hashlib.sha256((FOLDER/"Longlong"/"Longlong.moc3").read_bytes()).hexdigest()
        result["meshes"] = len(rig.live.ids)
        result["parameters"] = len(rig.live.parameters)
        result["native"] = True
        result["sheet_sha256"] = hashlib.sha256(SHEET.read_bytes()).hexdigest()
        result["depleted_sha256"] = hashlib.sha256(DEPLETED.read_bytes()).hexdigest()
        frames = []
        for skin, pose, age in (
            ("live2d", "turn", 0), ("live2d", "turn", .645), ("live2d", "turn", 1.18),
            ("live2d", "turn", 1.70), ("live2d", "turn", 2.31), ("live2d","pat",1.22),
            ("live2d", "turn", 3.65), ("live2d", "turn", 4.8), ("live2d", "reverse", .81),
            ("live2d", "drool_reverse", 1.15), ("live2d", "drool_turn", .645), ("live2d","drool_turn",1.18), ("live2d","bowl",1.22),
            ("live2d", "wink", 1), ("live2d", "read", 1), ("live2d", "wipe", 2.1),
            ("longlong", "turn", 0), ("longlong", "turn", .65), ("longlong", "turn", 2),
            ("longlong", "read", 2), ("longlong", "pat", .72), ("longlong", "wave", .9),
            ("longlong", "drool", .33), ("longlong", "drool_turn", .65), ("longlong", "drool_turn", 2),
            ("longlong", "wipe", 1.9), ("longlong", "bowl", 1.72), ("longlong", "dry_feed", 1.6),
            ("crosspet", "test", 1), ("classic", "idle", 1)
        ):
            rig.skin = skin
            if skin == "longlong":
                result["native"] = bool(rig.surface.lib)
            image = QImage(STAGE_W, STAGE_H, FORMAT)
            image.fill(Qt.GlobalColor.transparent)
            p = QPainter(image)
            try:
                rig.paint(p, pose, 9 + age, snap_age=age)
            finally:
                p.end()
            if image.pixelColor(0, 0).alpha() or not image.pixelColor(160, 106).alpha():
                raise ValueError("Invalid transparent stage")
            frames.append(hashlib.sha256(image.constBits()).hexdigest()[:16])
        result["distinct_frames"] = len(set(frames))
        check_window(app)
        result["offline_preview"] = result["rename"] = result["suspend_resume"] = True
        # Check frozen optional dependencies without opening a user profile or a network connection.
        import jwt
        from .chat_bubble import sign_in_icon
        from .personality import prompt
        role, _ = prompt(True, scene="catch")
        if not jwt.algorithms.has_crypto or sign_in_icon(ART).isNull() or "小泡" not in role:
            raise ValueError("Missing chat dependencies")
        result["chat_assets"] = result["chat_bubble"] = True
        from . import speech, voicebank, babble
        from zipfile import ZipFile
        with ZipFile(voicebank.ARCHIVE) as bank:
            if set(bank.namelist()) != {voicebank.filename(t) for t in voicebank.scripts()}:
                raise ValueError("Unexpected offline recording manifest")
            result["voice_count"] = len(bank.namelist())
        sample = next(iter(voicebank.scripts()))
        if (not speech.samples(voicebank.read(sample), False, 80) or
                not speech.samples(babble.render("试音", speech.options({})), True, 80)):
            raise ValueError("Missing bundled speech support")
        result["voice_options"] = True
        for suffix, pattern in (("webp", "crosspet/*.webp"), ("legacy", "*/*.png")):
            files = [v for v in ART.glob(pattern) if v not in (SHEET, DEPLETED)]
            result[suffix] = sum(not QImage(str(v)).isNull() for v in files)
        result["ok"] = bool(result["native"] and result["distinct_frames"] == len(frames)
                            and result["meshes"] >= 72 and result["parameters"] >= 38
                            and result["webp"] == 57 and result["legacy"] >= 32)
    except Exception as exc:
        result["error"] = type(exc).__name__
    report.write_text(json.dumps(result, indent=2), encoding="utf-8")
    app.processEvents()
    return 0 if result["ok"] else 1
