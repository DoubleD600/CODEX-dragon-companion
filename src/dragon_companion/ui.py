"""Transparent Qt desktop pet, artwork hit regions and local event polling."""
import logging
import sys
import time
from collections import deque
from math import exp
from pathlib import Path

from PySide6.QtCore import QEvent, QObject, QPoint, QPointF, QRectF, QRunnable, QThreadPool, QTimer, Qt, Signal
from PySide6.QtGui import QCursor, QFont, QFontDatabase, QIcon, QPainter
from PySide6.QtWidgets import QApplication, QMessageBox, QSystemTrayIcon, QToolTip, QWidget

from . import menus
from . import speech
from .breaks import Breaks, idle_seconds
from .choreography import Routine, plan
from .identity import nickname
from .layout import arrange
from .ledge import Perch, BOTTOM, side_for, draw_grip
from .mind import Mind
from .models import Snapshot
from .motion import clamp
from .panel import PAGE, Panel
from .preferences import read_prefs, save_prefs
from .rig import Rig
from .skins import SKINS, COSTUMES

SHOWCASE = ("wave", "turn", "pat", "horn", "cloud", "rain", "snack", "share", "read", "write",
            "test", "search", "draw", "swamped", "oops", "proud", "hum", "stretch", "tea", "sleep", "wake")
QUOTA_SHOW = ("drool", "flop", "drool_turn", "wipe", "bowl", "dry_feed", "empty_pat", "proud")


def font_family(assets, preferred):
    available = set(QFontDatabase.families())
    for name in (preferred, "Microsoft YaHei UI", "Noto Sans SC", "Noto Sans CJK SC","PingFang SC"):
        if name and name in available:
            return name
    for font_path in (assets / "fonts").glob("*.ttf"):
        ident = QFontDatabase.addApplicationFont(str(font_path))
        if ident >= 0:
            families = QFontDatabase.applicationFontFamilies(ident)
            if families:
                return families[0]
    return QApplication.font().family()


class WorkerSignals(QObject):
    ready = Signal(object)


class SnapshotWorker(QRunnable):
    def __init__(self, provider):
        super().__init__()
        self.provider, self.signals = provider, WorkerSignals()

    def run(self):
        try:
            snapshot = self.provider.snapshot()
        except Exception:
            logging.exception("Provider failed")
            snapshot = Snapshot(error="读取数据暂时失败，稍后自动重试")
        self.signals.ready.emit(snapshot)


class PetWindow(QWidget):
    voice_failed = Signal(str)

    def __init__(self, settings, provider, desktop, prefs_path=None):
        super().__init__()
        self.settings, self.provider, self.desktop = settings, provider, desktop
        self.preview = settings.provider == "preview"
        self.prefs_path = prefs_path
        prefs = read_prefs(prefs_path)
        self.pet_name = prefs.get("pet_name",settings.pet_name)
        self.setWindowTitle(self.pet_name + " · Dragon Companion")
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Tool | Qt.WindowType.WindowStaysOnTopHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        if sys.platform == "darwin":
            # A Cocoa tool panel otherwise disappears whenever another app is active.
            self.setAttribute(Qt.WidgetAttribute.WA_MacAlwaysShowToolWindow)
        self.scroll_amount = 0
        self.scroll_target = None
        self.setMouseTracking(True)
        self.zoom = clamp(prefs.get("scale", settings.scale), .7, 1.8)
        self.reduced = prefs.get("reduced_motion", settings.reduced_motion)
        legacy = ("tts" if prefs.get("tts", settings.tts) else "cue" if prefs.get("sound", settings.sound) else "off")
        self.voice = speech.options(prefs.get("audio"), legacy)
        self.private_path = prefs_path.with_name("companion-options.dat") if prefs_path else None
        self.private_error = False
        try:
            self.persona, self.profiles = speech.load_private(self.private_path)
        except (OSError, ValueError, RecursionError):
            self.persona, self.profiles, self.private_error = "", {}, True
            if self.voice["mode"] == "tts":
                self.voice["mode"] = "off"
        self.voice_failed.connect(self.speech_error)
        self.last_voice_error = ""
        self.audio = speech.Speech(failed=self.voice_failed.emit)
        self.last_tick_text = ""
        self.dock = prefs.get("dock", True)
        self.expanded = self.hovered = self.on_sprite = False
        self.leave_at = self.enters = None
        self.page = 0
        self.theater = False
        self.program = SHOWCASE
        self.showcase_index = 0
        self.actions = []
        self.press_point = self.drag_anchor = self.resize_origin = self.press_zone = None
        self.dragging = self.held = self.rubbed = False
        self.direction = self.speed = self.rub_dist = 0
        self.perch = Perch()
        self.flips = deque(maxlen=8)
        self.quitting = self.busy = False
        self.paused = False
        self.static_state = None
        self.prev_tick = self.now = time.monotonic()
        self.breaks = Breaks(self.now, prefs)
        self.dock_hint = prefs.get("dock_hint", "side")
        self.break_timer = QTimer(self)
        self.break_timer.setInterval(10000)
        self.break_timer.timeout.connect(self.check_breaks)
        self.last_look = self.last_tick_pose = None
        self.frame_time = None  # deterministic offscreen renderer / tests
        self.mind = Mind(settings, self.now)
        self.mind.pet_name = self.pet_name
        self.mind.reduced = self.reduced
        self.mind.level = prefs.get("chatter", settings.chatter)
        if "scope" in prefs:
            self.mind.focus(prefs["scope"], prefs["key"], self.now, False)
            if hasattr(self.provider, "set_focus"):
                self.provider.set_focus(self.mind.scope, self.mind.key)
        self.rig = Rig(skin=prefs.get("skin", settings.skin))
        self.rig.fine = prefs.get("fine", False)
        self.routine = Routine(self)
        self.options_dialog = None
        self.pet_install = None
        self.allow_move = prefs.get("allow_move", True)
        self.scrub = None
        self.return_at = self.spin_start = 0
        self.rig.friend = prefs.get("friend", False)
        self.rig.costume = prefs.get("costume", "")
        self.peek_until = 0
        self.assets = Path(__file__).parent / "assets"
        self.fonts = {}
        self.family = font_family(self.assets,settings.font_family)
        self.icon = QIcon(str(self.assets / "longlong" / "longlong.ico"))
        self.setWindowIcon(self.icon)
        self.anchor = QPoint(prefs["x"], prefs["y"]) if "x" in prefs else self.default_position()
        self.pointer = QPointF(-1000, -1000)
        self.box = None
        self.layout_key = None
        from .update_ui import UpdateController
        self.updates = UpdateController(self)
        self.chat = None
        self.chat_options = {k: prefs.get(k, default) for k, default in
                             (("chat_ai", False), ("dragon_mode", True), ("scene_ai", True), ("tab_complete", True))}
        if not self.preview and self.chat_options["chat_ai"]:
            self.prepare_chat()
        self.menu = menus.main_menu(self)
        self.focus_menu = menus.base_menu(self)
        self.tray_menu = menus.main_menu(self, True)
        self.tray = QSystemTrayIcon(self.icon, self)
        self.apply_name()
        self.tray.setContextMenu(self.tray_menu)
        self.tray.activated.connect(self.tray_activated)
        if QSystemTrayIcon.isSystemTrayAvailable():
            self.tray.show()
        self.ensure_geometry()
        self.timer = QTimer(self)
        self.timer.setTimerType(Qt.TimerType.PreciseTimer)
        self.timer.timeout.connect(self.tick)
        self.timer.start(33)
        self.refresh_timer = QTimer(self)
        self.refresh_timer.timeout.connect(self.refresh)
        self.refresh_timer.start(round(settings.refresh_seconds * 1000))
        self.refresh()

    def font(self, pixels=13, bold=False):
        key = pixels, bold
        if key not in self.fonts:
            font = QFont(self.family)
            font.setPixelSize(pixels)
            font.setWeight(QFont.Weight.DemiBold if bold else QFont.Weight.Normal)
            font.setHintingPreference(QFont.HintingPreference.PreferNoHinting)
            self.fonts[key] = font
        return self.fonts[key]

    def save(self):
        save_prefs(self.prefs_path, dict(scale=round(self.zoom, 3), audio=speech.options(self.voice),
                   reduced_motion=self.reduced, pet_name=self.pet_name,
                   chatter=self.mind.level, x=self.anchor.x(), y=self.anchor.y(), scope=self.mind.scope,
                   key=self.mind.key, dock=self.dock, skin=self.rig.skin,
                   friend=self.rig.friend, costume=self.rig.costume, fine=self.rig.fine,
                   dock_hint=self.dock_hint, allow_move=self.allow_move, **self.breaks.save(), **self.chat_options))

    def open_options(self, page=0):
        from .options import Options
        if self.options_dialog is None:
            dialog = self.options_dialog = Options(self)
            dialog.finished.connect(lambda *_: setattr(self, "options_dialog", None))
        dialog = self.options_dialog
        dialog.pages.setCurrentIndex(page)
        dialog.show()
        dialog.raise_()
        dialog.activateWindow()

    def prepare_chat(self):
        if not self.preview and self.chat is None:
            from .chat import Chat
            self.chat = Chat(self)

    def open_chat(self):
        if not self.preview:
            self.prepare_chat()
            self.chat.open()

    def close_chat(self):
        if self.mind.in_chat:
            self.chat.bubble.fold()

    def safe(self, action):
        try:
            action()
        except Exception as exc:
            logging.exception("Desktop action failed")
            QMessageBox.warning(self, self.pet_name + " · 桌面伙伴", str(exc))

    def apply_name(self):
        self.setWindowTitle(self.pet_name + " · Dragon Companion")
        self.tray.setToolTip(self.pet_name + (" · 离线体验" if self.preview else " · 桌面伙伴"))
        QApplication.setApplicationDisplayName(self.tray.toolTip())

    def set_pet_name(self, value):
        value = nickname(value)
        if self.pet_name == value:
            return
        self.stop_showcase()
        self.audio.stop()
        self.mind.rename(value)
        self.pet_name = value
        self.apply_name()
        if self.chat:
            self.chat.refresh()
        self.mind.play("wave", self.clock(), "rename", priority=3,
                       text=f"「{value}」报到！小泡，帮我换个名牌。", reply="pat")
        self.save()
        self.show_pet()

    @property
    def sound(self):
        return self.voice["mode"] == "cue"

    @property
    def tts(self):
        return self.voice["mode"] == "tts"

    def speech_error(self, message):
        if self.quitting:
            return
        if self.options_dialog:
            self.options_dialog.feedback(message)
        elif self.last_voice_error != message and self.tray.isVisible():
            self.tray.showMessage(self.pet_name+" · 声音", message, QSystemTrayIcon.Information, 4000)
        self.last_voice_error = message

    def say_reply(self, text):
        self.audio.say(text, self.voice, self.profiles, cue="done")

    def on_line(self):
        beat = self.mind.action
        if self.last_tick_pose is beat and self.last_tick_text == beat.text:
            return
        self.last_tick_pose, self.last_tick_text = beat, beat.text
        if self.mind.in_chat or self.audio.preview:
            return
        if self.sound and beat.priority == 2 and beat.text and beat.text != "…":
            key = ("oops" if beat.pose in ("oops", "ask", "drool") else
                   "break" if beat.kind == "break" else "done")
            self.audio.say(key, self.voice, self.profiles, cue=key)
        elif self.voice["mode"] in ("local", "babble", "tts"):
            if self.speaking() and not self.mind.focus_until and beat.text != "…":
                self.audio.say(beat.text, self.voice, self.profiles, beat=beat, name=self.pet_name)
            elif beat.kind != "idle" or beat.text == "…":
                self.audio.stop()

    def default_position(self):
        area = QApplication.primaryScreen().availableGeometry()
        if self.preview:
            return QPoint(area.center().x(), area.bottom() - round(197 * self.zoom))
        return QPoint(area.right() - round(189 * self.zoom), area.bottom() - round(197 * self.zoom))

    def welcome(self):
        self.stop_showcase()
        self.show_pet()
        self.mind.manual_nap = self.mind.asleep = False
        self.mind.play("turn", self.clock(), "demo", seconds=6.5, priority=3,
                       text=f"我是{self.pet_name}！按住 Shift 左右拖，让我转个身。", reply="pat")

    def replay(self):
        if self.preview:
            self.provider.restart()
            self.welcome()
            self.refresh()

    def reset_position(self):
        self.routine.cancel()
        self.anchor = self.default_position()
        self.perch.clear()
        self.show_pet()
        self.save()

    def tray_activated(self, reason):
        if reason in (QSystemTrayIcon.ActivationReason.Trigger, QSystemTrayIcon.ActivationReason.DoubleClick):
            self.show_pet()

    def show_pet(self):
        self.perch.clear()
        self.mind.last_touch = self.clock()
        self.ensure_geometry()
        self.showNormal()
        if self.timer.interval() > 80:
            self.timer.setInterval(33)
        self.raise_()
        self.update()

    def quit_app(self):
        if not self.updates.allow_exit():
            return
        self.quitting = True
        if self.pet_install:
            self.pet_install.cancel.set()
        if self.chat:
            self.chat.stop()
        self.timer.stop()
        self.refresh_timer.stop()
        self.break_timer.stop()
        self.tray.hide()
        self.audio.stop(wait=True)
        self.save()
        self.close()
        QApplication.quit()

    def closeEvent(self, event):
        if self.quitting:
            event.accept()
        else:
            self.hide()
            event.ignore()

    def hideEvent(self, event):
        if getattr(self, "chat", None):
            self.chat.suspend()
        if hasattr(self, "refresh_timer"):
            self.paused = True
            self.timer.stop()
            self.refresh_timer.stop()
            self.break_timer.stop()
            self.static_state = None
        if hasattr(self,"audio"):
            self.audio.stop()
        if hasattr(self,"rig"):
            self.scrub = self.rig.manual = None
            self.routine.cancel()
        super().hideEvent(event)

    def showEvent(self, event):
        super().showEvent(event)
        if hasattr(self, "breaks") and not self.preview and any(self.breaks.minutes.values()):
            self.breaks.resume(self.clock())
            self.break_timer.start()
        if getattr(self, "paused", False) and not self.quitting:
            self.paused = False
            self.prev_tick = self.clock()
            self.timer.start(33)
            self.refresh_timer.start()
            self.refresh()

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() == QEvent.Type.WindowStateChange and self.isMinimized():
            self.hide()

    def clock(self):
        return self.frame_time if self.frame_time is not None else time.monotonic()

    def speaking(self):
        return bool(self.mind.action.text and self.clock() < self.mind.action.until and not self.dragging)

    def ensure_geometry(self):
        screen = QApplication.screenAt(self.anchor) or QApplication.primaryScreen()
        space = screen.availableGeometry()
        size = self.chat.bubble.preferred() if self.mind.in_chat else None
        state = (self.zoom, self.hovered or self.expanded, self.expanded, self.speaking(), size)
        key = (space, self.anchor.toTuple(), state)
        if key == self.layout_key and self.geometry() == self.box.bounds:
            return
        self.box = arrange(space, self.anchor, *state)
        self.anchor = self.box.anchor
        self.layout_key = (space, self.anchor.toTuple(), state)
        self.scale = self.box.scale
        if self.geometry() != self.box.bounds:
            self.setGeometry(self.box.bounds)
            self.actions = []
        if size:
            rect = self.box.bubble
            self.chat.bubble.place(QRectF(rect.topLeft()*self.scale, rect.size()*self.scale).toRect(),
                                   self.box.above, self.box.stage.center().x()*self.scale)

    def refresh(self):
        if self.busy or self.quitting:
            return
        self.busy = True
        self.worker = SnapshotWorker(self.provider)
        self.worker.signals.ready.connect(self.receive_snapshot)
        QThreadPool.globalInstance().start(self.worker)

    def receive_snapshot(self, snapshot):
        self.busy = False
        if self.quitting or self.paused:
            return
        self.mind.ingest(snapshot, self.clock(), time.time())
        self.page = min(self.page, max(0, (len(self.mind.tasks) - 1) // PAGE))
        if self.expanded or self.hovered or self.speaking():
            self.update()

    def set_focus(self, scope, key):
        self.close_chat()
        self.stop_showcase()
        self.mind.focus(scope, key, self.clock())
        if hasattr(self.provider, "set_focus"):
            self.provider.set_focus(scope, key)
        self.page = 0
        self.save()
        self.refresh()
        self.show_pet()

    def set_chatter(self, level):
        self.mind.level = level
        self.mind.play("wave", self.clock(), level)
        self.save()
        self.show_pet()

    def start_focus(self, minutes):
        self.close_chat()
        self.stop_showcase()
        if minutes:
            self.audio.stop()
        now = self.clock()
        self.mind.focus_until = (now + 60 * minutes) if minutes else 0
        self.mind.play("wink", now, "timer" if minutes else "break")
        self.show_pet()

    def set_break(self, kind, minutes):
        self.breaks.configure(kind, minutes)
        self.breaks.resume(self.clock())
        if not self.preview and self.isVisible() and any(self.breaks.minutes.values()):
            self.break_timer.start()
        else:
            self.break_timer.stop()
        self.save()

    def check_breaks(self):
        if self.preview or self.paused or self.quitting:
            return
        m, now = self.mind, self.clock()
        blocked = (self.theater or m.in_chat or m.manual_nap or m.quiet(now) or m.queue or
                   self.press_point is not None or self.scrub is not None or self.expanded
                   or (now < m.action.until and (m.action.priority > 0 or bool(m.action.text))))
        kind = self.breaks.tick(now, idle_seconds(), bool(blocked))
        if kind:
            self.remind(kind)

    def remind(self, kind, sample=False):
        if sample:
            self.close_chat()
            self.stop_showcase()
            self.show_pet()
        now = self.clock()
        self.mind.play("sip" if kind == "water" else "steps", now, kind, seconds=15,
                       priority=3 if sample else 2, reply="snooze" if self.breaks.minutes[kind] else "",
                       target=kind)
        self.update()

    def break_answer(self, kind, later):
        self.breaks.reset(kind, later)
        self.mind.play("wink" if later else "proud", self.clock(),
                       "snoozed" if later and self.breaks.minutes[kind] else "thanks", seconds=3.5)
        self.update()

    def toggle(self, key):
        if key in ("tts", "sound"):
            self.audio.stop()
            self.voice["mode"] = "off" if getattr(self,key) else ("cue" if key=="sound" else "tts")
            if key=="tts" and self.tts:
                self.voice["provider"] = "system"
        else:
            setattr(self, key, not getattr(self, key))
        if key == "reduced":
            self.mind.reduced = self.reduced
        if key == "sound" and self.sound:
            self.audio.say("cloud", self.voice, self.profiles, cue="cloud")
        if key == "tts":
            if self.tts:
                self.stop_showcase()
                self.show_pet()
                self.mind.play("wave",self.clock(),"voice_on",priority=3)
            else:
                self.audio.stop()
        self.save()
        self.update()

    def set_skin(self, skin, costume=""):
        if skin not in SKINS or (costume and costume not in COSTUMES):
            return
        self.stop_showcase()
        self.scrub = self.rig.manual = None
        self.rig.skin, self.rig.costume = skin, costume
        self.rig.motion.pose = ""
        self.rig.hit_art = None
        now = self.clock()
        self.mind.manual_nap = self.mind.asleep = False
        label = SKINS[skin].replace("龙龙", self.pet_name)
        line = None if costume else f"「{label}」换好啦。"
        if self.rig.fallback:
            line = "没有找到完整模型，先用原画陪你。"
        self.mind.play("idle", now, "outfit", seconds=3.8,text=line, reply="pat")
        self.save()
        self.show_pet()

    def toggle_friend(self):
        self.rig.friend = not self.rig.friend
        if self.rig.friend:
            self.act("cloud")
        else:
            self.mind.dismiss(self.clock())
        self.save()
        self.update()

    def resize_pet(self, zoom, persist=True):
        self.zoom = clamp(zoom, .7, 1.8)
        self.ensure_geometry()
        self.update()
        if persist:
            self.save()

    def open_panel(self, visible):
        self.close_chat()
        self.expanded = visible
        self.hovered = True
        self.leave_at = None
        self.show_pet()

    def stop_showcase(self):
        self.routine.cancel()
        if self.theater:
            self.theater = False
            self.mind.dismiss(self.clock())

    def next_pose(self):
        if self.showcase_index >= len(self.program):
            self.stop_showcase()
            return
        pose = self.program[self.showcase_index]
        self.showcase_index += 1
        kind = ("recharged" if self.program is QUOTA_SHOW and pose=="proud" else
                "morning" if pose=="wave" else "hold" if pose=="hug" else pose)
        self.mind.play(pose, self.clock(), kind,
                       seconds=5.3 if pose in ("turn","drool_turn","wipe","bowl") else 3.8,
                       reply="next", priority=4)

    def toggle_showcase(self, quota=False):
        self.close_chat()
        program = QUOTA_SHOW if quota else SHOWCASE
        stop = self.theater and self.program is program
        self.stop_showcase()
        if not stop:
            self.program = program
            self.theater = True
            self.showcase_index = 0
            self.next_pose()
            self.show_pet()

    def quota_preview(self):
        self.toggle_showcase(True)

    def act(self, cmd):
        self.close_chat()
        self.stop_showcase()
        if not self.isVisible():
            self.show_pet()
        self.rig.manual = None
        if self.rig.live and cmd in ("turn","reverse","back"):
            # Replaying a gesture restarts the choreography, never the joints.
            self.rig.motion.pose = ""
        if cmd in ("angling","airmail","soap","sneeze","huff","hot"):
            self.rig.motion.pose = ""
        if cmd in ("fly_left", "fly_right", "bow", "bounce", "flutter", "twirl") and not self.mind.quota.empty:
            now, m = self.clock(), self.mind
            m.last_touch, m.asleep, m.manual_nap = now, False, False
            pose = "flight" if cmd.startswith("fly_") else cmd
            steps = plan([dict(pose=pose, direction=cmd[4:], distance=300)], allow_move=not self.reduced)
            m.play(steps[0].pose, now, priority=3, seconds=steps[0].seconds+.6)
            self.routine.start(m.action, steps, now)
        else:
            self.mind.touch(cmd, self.clock())
        if self.sound:
            self.audio.say(cmd, self.voice, self.profiles, cue=cmd)
        self.ensure_geometry()
        self.update()

    def handle(self, cmd, data=None):
        if self.preview and cmd in ("open", "new"):
            self.mind.play("wave", self.clock(), "demo", priority=3,
                           text="这是云朵港的模拟飞行。你的真实会话都留在港外啦。")
        elif cmd == "open":
            self.safe(lambda: self.desktop.open_task(data))
        elif cmd == "reply":
            action, target = data
            if action in ("snooze", "tended") and target in self.breaks.minutes:
                self.break_answer(target, action == "snooze")
            elif action == "manage" and not self.preview:
                from .openai_api import USAGE
                self.safe(lambda: self.desktop.open_url(USAGE))
            elif action == "chat":
                self.open_chat()
            elif action == "open" and target:
                self.handle("open", target)
                self.mind.dismiss(self.clock())
            elif action == "next" and self.theater:
                self.next_pose()
            elif action == "limits":
                self.mind.dismiss(self.clock())
                self.open_panel(True)
            else:
                self.act(action)
        elif cmd == "update":
            self.updates.open()
        elif cmd == "chat":
            self.open_chat()
        elif cmd == "menu":
            self.menu.popup(QCursor.pos())
        elif cmd == "panel":
            self.open_panel(not self.expanded)
        elif cmd == "page":
            self.page = clamp(self.page + data, 0, max(0, (len(self.mind.tasks) - 1) // PAGE))
        elif cmd in ("pin", "scope"):
            menus.popup_focus(self, data or self.mind.current)
        elif cmd == "auto":
            self.set_focus("auto", "")
        elif cmd == "refresh":
            self.refresh()
        elif cmd == "new":
            self.safe(self.desktop.new_chat)
        elif cmd == "timer":
            self.start_focus(0 if self.mind.focus_until else 25)
        elif cmd == "dismiss":
            self.stop_showcase()
            self.mind.dismiss(self.clock())
        else:
            self.act(cmd)
        self.update()

    def hit(self, point):
        return self.rig.hit(QPointF(point))

    def sprite_hit(self, point):
        return bool(self.hit(point))

    def target(self, point):
        logical = QPointF(point) / self.scale
        return next((entry for entry in self.actions if entry[0].contains(logical)), None)

    def current_state(self):
        if self.dragging:
            return "flop" if self.mind.quota.empty else "lift"
        return self.perch.pose or self.mind.pose(self.clock())

    def tick(self):
        if self.quitting:
            return
        if not self.isVisible():
            self.timer.stop()
            self.refresh_timer.stop()
            self.paused = True
            return
        now = self.clock()
        # A non-activating Cocoa panel can miss a modifier transition and
        # coalesce drag samples. Only query hardware during a left drag.
        if (sys.platform == "darwin" and self.frame_time is None
                and (self.scrub is not None or self.press_point is not None)
                and QApplication.mouseButtons() & Qt.MouseButton.LeftButton):
            self.track_turn(QPointF(QCursor.pos()))
        if self.scrub is None and self.rig.manual is not None and now>=self.return_at:
            # Let a fast drag catch up, counting completed turns on screen
            # instead of cursor distance. Don't displace a pending work alert.
            shown = self.rig.performer.turn
            travel = abs(self.rig.manual - self.spin_start)
            catch_up = 4.1 if travel >= 717 else 2.1
            if (travel < 145 or abs(shown - self.rig.manual) < 1
                    or now - self.return_at > catch_up or self.reduced):
                self.rig.manual = None
                reaction = self.mind.spin_reaction(abs(shown - self.spin_start), now)
                if reaction:
                    self.act(reaction)
        delta = clamp(now - self.prev_tick, 0, .16)
        self.prev_tick = now
        point = self.mapFromGlobal(QCursor.pos())
        self.pointer = QPointF(point) / self.scale
        self.on_sprite = self.sprite_hit(point)
        if self.press_point is not None and not self.dragging and not self.held and now - self.pressed_at > .62:
            self.held = True
            self.act("rub" if self.press_zone == "head" else "hug")
        if self.theater and self.mind.action.until <= now:
            self.next_pose()
        self.routine.advance(now)
        self.mind.tick(now, time.time())
        self.on_line()
        menu_open = self.menu.isVisible() or self.focus_menu.isVisible() or self.scrub is not None
        on_control = ((self.hovered and self.box.bar.adjusted(-6, -12, 6, 12).contains(self.pointer)) or
                      (self.expanded and self.box.panel.adjusted(-14, -12, 14, 12).contains(self.pointer)) or
                      (self.speaking() and self.box.bubble.contains(self.pointer)))
        inside = (self.on_sprite or on_control or self.press_point is not None or self.resize_origin or menu_open)
        if self.mind.in_chat:
            inside = True
        if inside:
            self.leave_at = None
            self.enters = self.enters or now
            if self.on_sprite and (now - self.enters) * 1000 >= self.settings.hover_delay_ms and not self.dragging:
                self.hovered = True
        else:
            self.enters = None
            self.leave_at = self.leave_at or now
            if now - self.leave_at > (2.1 if self.expanded else .7):
                self.hovered = self.expanded = False
        if self.dragging:
            self.speed *= exp(-delta * 6)
        self.ensure_geometry()
        edge = side_for(self.box, self.dock_hint)
        m = self.mind
        parked = bool(self.dock and edge and not self.updates.pending and not m.quota.empty
                      and not inside and not self.hovered and not m.busy and not m.manual_nap
                      and not self.theater and self.rig.manual is None and not self.speaking()
                      and not (m.action.priority > 0 and m.action.until > now)
                      and now > m.mad and now - m.last_touch > 10)
        near = self.box.stage.adjusted(-16, -12, 16, 14).contains(self.pointer)
        if near:
            parked = False
        prior = self.perch.side
        if prior and near and not parked and self.dock and not m.busy:
            self.peek_until = now + .8
            m.caught(now, self.perch.pose)
        m.perched = parked
        self.perch.advance(edge if parked else 0, now, delta, asleep=m.asleep, reduced=self.reduced,
                           compact=self.rig.skin == "crosspet")
        self.rig.edge = edge if parked and edge != BOTTOM else 0
        self.rig.edge_peek = (edge if edge != BOTTOM and now < self.peek_until
                              and not self.press_point and not self.speaking() else 0)
        item = self.target(point)
        shape = (Qt.CursorShape.SizeHorCursor if self.scrub is not None else
                 Qt.CursorShape.ClosedHandCursor if self.dragging else
                 Qt.CursorShape.SizeFDiagCursor if self.resize_origin or item and item[1] == "resize" else
                 Qt.CursorShape.PointingHandCursor if self.on_sprite or item else Qt.CursorShape.ArrowCursor)
        if self.cursor().shape() != shape:
            self.setCursor(shape)
        turn = self.rig.performer
        moving = (turn and (abs(turn.velocity) > 3 or self.scrub is not None)) or self.current_state()=="flight"
        blinking = -.09 <= now - self.rig.motion.blink_at <= .22
        resting = self.current_state() in ("idle", "drool", "sleep") and not self.speaking()
        interval = (100 if self.reduced and not inside else 22 if moving else
                    25 if self.dragging or self.on_sprite or self.press_point is not None else
                    33 if blinking or self.hovered or self.mind.in_chat else
                    104 if self.mind.asleep or parked else 62 if resting else 33)
        if self.timer.interval() != interval:
            self.timer.setInterval(interval)
        # A still pose at rest has no changing pixels. Keep checking for
        # interaction and new data, but don't send repeated paint requests.
        if self.reduced and not inside and not self.expanded and not self.hovered and not self.speaking():
            state = (self.current_state(), self.gaze(), self.rig.manual, self.rig.skin, self.perch.x, self.perch.y)
            if state == self.static_state:
                return
            self.static_state = state
        else:
            self.static_state = None
        self.update()

    def gaze(self):
        pt = self.pointer - self.box.origin - QPointF(160 + self.perch.x, 127 + self.perch.y)
        if pt.manhattanLength() > 920:
            return 0, 0
        return clamp(pt.x() / 150, -1, 1), clamp(pt.y() / 130, -1, 1)

    def draw(self, p, now):
        p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform |
                         QPainter.RenderHint.TextAntialiasing)
        p.scale(self.scale, self.scale)
        p.save()
        if self.perch.x or self.perch.y:
            p.setClipRect(self.box.stage, Qt.ClipOperation.IntersectClip)
        p.translate(self.box.origin + QPointF(self.perch.x, self.perch.y))
        pose = self.current_state()
        a = self.mind.action
        pressed = self.press_point is not None and not self.held and not self.dragging
        talking = (self.mind.in_chat and a.kind == "chat") or (not self.mind.in_chat and self.speaking())
        self.rig.paint(p, pose, now, self.gaze(), speaking=now - a.since if talking else -1,
                       pressed=pressed, swing=self.speed if self.dragging else 0, reduced=self.reduced,
                       kind=a.kind if now < a.until else "", viseme=self.audio.viseme())
        p.restore()
        if self.perch.fade:
            p.save()
            p.translate(self.box.origin)
            draw_grip(p, self.perch)
            p.restore()
        panel = Panel(self, p, now, self.pointer)
        if self.updates.pending:
            self.updates.paint(panel, p, now, pose)
        if self.mind.in_chat:
            self.actions = panel.actions
            return
        if self.speaking():
            panel.bubble(self.box.bubble, self.box.above)
        if self.hovered or self.expanded:
            panel.toolbar(self.box.bar)
        if self.expanded:
            panel.task_panel(self.box.panel)
        self.actions = panel.actions

    def paintEvent(self, event):
        p = QPainter(self)
        try:
            self.draw(p, self.clock())
        finally:
            p.end()

    def event(self, event):
        if event.type() == QEvent.Type.ToolTip and hasattr(self, "actions"):
            target = self.target(event.pos())
            if target and target[3]:
                QToolTip.showText(event.globalPos(), target[3], self)
                return True
        return super().event(event)

    def mouseDoubleClickEvent(self, event):
        self.mousePressEvent(event)

    def track_turn(self, pos, event=None):
        if self.scrub is None:
            if self.press_point is None:
                return False
            flags = event.modifiers() if event is not None else Qt.KeyboardModifier.NoModifier
            if not (flags | QApplication.queryKeyboardModifiers()) & Qt.KeyboardModifier.ShiftModifier:
                return False
            if not self.rig.live:
                self.press_point = self.drag_anchor = self.press_zone = None
                self.dragging = self.held = False
                self.mind.play("peek", self.clock(), "turn_hint", priority=3,
                               text="右键打开「选项」，换上 Live2D 就能转身啦。")
                self.update()
                return True
            # Latch until release, even when the user lets go of Shift first.
            self.scrub = (self.press_point.x(), self.rig.performer.turn)
            if self.dragging:
                self.anchor = QPoint(self.drag_anchor)
            self.press_point = self.drag_anchor = self.press_zone = None
            self.held = self.dragging = False
            self.perch.clear()
            self.spin_start = self.scrub[1]
            self.mind.last_touch = self.clock()
            if self.mind.action.priority != 2:
                self.mind.dismiss(self.clock())
            self.hovered = self.expanded = False
            self.timer.setInterval(22)
        start, angle = self.scrub
        self.rig.manual = angle - (pos.x() - start) * 1.15 / self.scale
        if event is not None:
            self.update()
        return True

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.RightButton:
            self.menu.popup(event.globalPosition().toPoint())
            return
        if event.button() != Qt.MouseButton.LeftButton:
            return
        target = self.target(event.position())
        if target:
            _, cmd, data, _ = target
            if cmd == "resize":
                self.resize_origin = event.globalPosition(), self.zoom
            else:
                self.handle(cmd, data)
            return
        zone = self.hit(event.position())
        if not zone:
            return
        self.close_chat()
        self.stop_showcase()
        if zone in ("reel","retrieve","burst"):
            self.act(zone)
            return
        self.rig.manual = None
        self.press_point = self.last_move = event.globalPosition()
        self.last_drag_at = self.pressed_at = self.clock()
        if (self.rig.live and zone=="head" and 128<self.rig.performer.turn%360<232
                and self.clock()>=self.mind.mad and not self.mind.asleep):
            zone = "rear_pat"
        self.press_zone = zone
        self.drag_anchor = QPoint(self.anchor)
        self.flips.clear()
        self.held = self.dragging = False
        self.speed = self.rub_dist = self.direction = 0
        self.turn_x = self.press_point.x()
        self.track_turn(self.press_point, event)
        self.update()

    def mouseMoveEvent(self, event):
        pos = event.globalPosition()
        if self.track_turn(pos, event):
            return
        elif self.resize_origin:
            origin, scale = self.resize_origin
            delta = pos - origin
            change = delta.x() if abs(delta.x()) > abs(delta.y()) else delta.y()
            self.resize_pet(scale + change / 350, False)
        elif self.press_point is not None:
            now = self.clock()
            delta = pos - self.press_point
            stride = pos - self.last_move
            self.rub_dist += stride.manhattanLength()
            if not self.dragging and delta.manhattanLength() > (38 if self.held else 7):
                self.dragging = True
                self.hovered = self.expanded = False
                self.mind.dismiss(now)
                self.perch.clear()
            if self.dragging:
                travel = pos.x() - self.turn_x
                direction = 1 if travel > 0 else -1
                if abs(travel) > 29 * self.scale:
                    if self.direction and direction != self.direction:
                        self.flips.append(now)
                    self.turn_x, self.direction = pos.x(), direction
                self.speed = clamp(stride.x() / max(.012, now - self.last_drag_at), -950, 950)
                self.anchor = self.drag_anchor + delta.toPoint()
                self.ensure_geometry()
            self.last_drag_at, self.last_move = now, pos
            self.update()

    def mouseReleaseEvent(self, event):
        if event.button() != Qt.MouseButton.LeftButton:
            return
        self.track_turn(event.globalPosition(), event)
        if self.scrub is not None:
            self.scrub = None
            self.return_at = self.clock()+.58
            self.mind.last_touch = self.clock()
            self.update()
            return
        if self.resize_origin:
            self.resize_origin = None
            self.save()
        if self.press_point is None:
            return
        zone, start_point = self.press_zone, self.press_point
        self.press_point = self.press_zone = self.drag_anchor = None
        if self.dragging:
            self.dragging = False
            drag = event.globalPosition() - start_point
            self.dock_hint = ("bottom" if self.box.bottom and
                              (not self.box.edge or abs(drag.y()) > abs(drag.x())) else "side")
            shaken = sum(self.clock() - at < 1.55 for at in self.flips) >= 3
            self.act("shake" if shaken else "drop")
            self.save()
        elif not self.held:
            self.act("rub" if zone == "head" and self.rub_dist > 22 else zone)
        self.held = False
        self.update()

    def wheelEvent(self, event):
        modifier = event.modifiers() & Qt.KeyboardModifier.ControlModifier
        panel = self.expanded and self.box.panel.contains(event.position() / self.scale) and not modifier
        if not (panel or modifier or self.sprite_hit(event.position())):
            event.ignore()
            return
        dy = event.angleDelta().y()
        if sys.platform == "darwin":
            # Trackpads emit many small deltas, zero-delta boundaries and momentum.
            # Do not zoom all the way across the range on one two-finger gesture.
            if self.scroll_target != panel or event.phase() == Qt.ScrollPhase.ScrollBegin:
                self.scroll_target, self.scroll_amount = panel, 0
            if event.phase() == Qt.ScrollPhase.ScrollMomentum:
                return
            pixels = event.pixelDelta().y()
            self.scroll_amount += pixels * 2 if pixels else dy
            if abs(self.scroll_amount) < 120:
                return
            dy, self.scroll_amount = self.scroll_amount, 0
        if not dy:
            return
        step = 1 if dy > 0 else -1
        if panel:
            self.handle("page", -step)
        else:
            self.resize_pet(self.zoom + step * .05)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            if self.mind.in_chat:
                self.close_chat()
            elif self.theater:
                self.stop_showcase()
            elif self.expanded:
                self.open_panel(False)
            else:
                self.hide()
        else:
            super().keyPressEvent(event)
