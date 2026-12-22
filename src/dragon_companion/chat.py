"""One non-blocking lane for account operations, scene lines and direct chat."""
from __future__ import annotations

from pathlib import Path
from threading import Event

from PySide6.QtCore import QObject, QRunnable, QThreadPool, QTimer, QUrl, Signal, Slot
from PySide6.QtGui import QDesktopServices

from . import openai_api as api, personality
from .accounts import Accounts
from .dialogue import Dialogue, clean_message
from .openai_api import Problem


class Job(QRunnable):
    def __init__(self, controller, operation):
        super().__init__()
        self.controller, self.operation = controller, operation

    def run(self):
        c = self.controller
        try:
            result = self.operation(c.cancel)
            c.finished.emit(result, None)
        except Problem as exc:
            # Do not attach transport frames, request bodies or server text to Qt.
            c.finished.emit(None, Problem(str(exc), exc.code, status=exc.status, param=exc.param,
                                          shape=exc.shape, request_id=exc.request_id))
        except (OSError, ValueError):
            c.finished.emit(None, Problem("未能读写本机对话或账号数据，请检查权限和磁盘空间。", "local"))
        except Exception:
            c.finished.emit(None, Problem("连接没有完成。请检查登录状态，稍后再试。", "unknown"))


class Chat(QObject):
    finished = Signal(object, object)
    partial = Signal(object, str)
    launch = Signal(str)

    def __init__(self, window, folder=None):
        super().__init__(window)
        self.w, self.options = window, window.chat_options
        if folder is None:
            from .__main__ import profile
            folder = profile() / "companion-ai"
        self.folder = Path(folder)
        self.bubble = self.accounts = self.thread = None
        self.job_kind, self.status, self.question = "", "", ""
        self.cancel = Event()
        self.catalog = []
        self.pending = self.inflight = None
        self.last_line = None
        self.next_auto = self.backoff = 0
        self.finished.connect(self.done)
        self.partial.connect(self.show_partial)
        self.preview_text = ""
        self.launch.connect(self.browser)
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.try_scene)
        self.scene_timeout = QTimer(self)
        self.scene_timeout.setSingleShot(True)
        self.scene_timeout.timeout.connect(self.expire_scene)
        self.load()

    def load(self):
        try:
            self.accounts = Accounts(self.folder)
            self.thread = Dialogue(self.folder)
        except (OSError, ValueError, RecursionError):
            self.status = "原记录暂时无法读取，已停用 AI 并保留原文件。请检查本机账号和目录权限。"
            self.options["chat_ai"] = False
            return
        if not self.accounts.available:
            self.options["chat_ai"] = False
        self.w.mind.on_beat = self.scene

    @property
    def enabled(self):
        return bool(self.options["chat_ai"] and self.accounts and self.accounts.available and self.thread)

    @property
    def different_owner(self):
        return bool(self.thread and self.thread.owner and self.thread.owner != self.accounts.active)

    def open(self):
        if self.w.preview:
            return
        if not self.w.isVisible():
            self.w.show_pet()
        if self.bubble is None:
            from .chat_bubble import ChatBubble
            self.bubble = ChatBubble(self)
        self.clear_scenes()
        self.bubble.present()
        if self.enabled and not self.catalog and not self.job_kind and self.w.clock() >= self.backoff:
            self.fetch_models()

    def refresh(self):
        if self.bubble and self.w.mind.in_chat:
            self.bubble.sync()

    def stop(self):
        self.clear_scenes()
        self.last_line = None
        self.cancel.set()
        if self.bubble:
            self.bubble.fold()

    def suspend(self):
        self.clear_scenes()
        if self.job_kind == "login":
            self.cancel.set()
        if self.bubble:
            self.bubble.fold()

    def change(self, key, value):
        if key == "chat_ai" and value and not (self.accounts and self.accounts.available and self.thread):
            self.status = "请先通过浏览器登录，并允许使用 ChatGPT 套餐。"
            self.refresh()
            return
        if key in ("dragon_mode", "scene_ai", "chat_ai"):
            self.clear_scenes()
            self.last_line = None
        if key == "chat_ai":
            if self.bubble:
                self.bubble.resume()
            if not value and self.job_kind in ("models", "ask"):
                self.cancel.set()
            if self.w.mind.action.kind == "chat":
                self.w.mind.dismiss(self.w.clock())
            self.status = ""
        self.options[key] = bool(value)
        self.w.save()
        self.refresh()
        if key == "chat_ai" and value and not self.catalog:
            self.fetch_models()

    def begin(self, kind, operation):
        if self.job_kind or self.w.preview or self.w.quitting:
            return False
        self.job_kind, self.cancel = kind, Event()
        self.status = ""
        self.refresh()
        QThreadPool.globalInstance().start(Job(self, operation))
        return True

    @Slot(str)
    def browser(self, url):
        if not self.w.quitting and self.job_kind == "login" and not self.cancel.is_set():
            if not QDesktopServices.openUrl(QUrl.fromEncoded(url.encode("ascii"))):
                self.cancel.set()
                self.status = "打不开浏览器，请检查系统的默认浏览器设置。"

    def login(self, selected=""):
        if self.job_kind or not self.thread:
            return
        self.clear_scenes()
        self.begin("login", lambda cancel: self.accounts.login(selected, self.launch.emit, cancel))

    def select_account(self, selected):
        if self.job_kind:
            return
        self.change("chat_ai", False)
        self.accounts.switch(selected)
        if self.bubble:
            self.bubble.edit.clear()
        self.catalog = []
        self.status = "已切换账号。确认后可开启 AI 对话。"
        self.refresh()

    def logout(self):
        if not self.job_kind and self.accounts.current.get("signed"):
            self.change("chat_ai", False)
            if self.bubble:
                self.bubble.edit.clear()
            self.catalog = []
            self.begin("logout", self.accounts.logout)

    def fetch_models(self):
        if self.enabled and not self.job_kind:
            self.begin("models", lambda c: api.models(self.accounts.access(c), c))

    def choose_model(self, slug):
        if not self.job_kind and slug in dict(self.catalog):
            self.accounts.choose_model(slug)
            self.status = ""
            self.refresh()

    def replace(self, messages):
        if self.job_kind:
            return
        self.clear_scenes()
        self.last_line = None
        self.thread.replace(messages, self.accounts.active if messages else "")
        self.question = ""
        if self.w.mind.action.kind == "chat":
            self.w.mind.dismiss(self.w.clock())
        self.status = "已替换当前对话。" if messages else "已清空。下一句话是新的开始。"
        if self.bubble:
            self.bubble.edit.clear()
            self.bubble.resume()
        self.refresh()

    @Slot(object, str)
    def show_partial(self, cancel, raw):
        if (cancel is self.cancel and not cancel.is_set() and self.job_kind == "ask"
                and self.enabled and not self.w.quitting):
            text = personality.preview_text(raw).replace("{pet}", self.w.pet_name)
            if text and text != self.preview_text:
                self.preview_text = text
                self.refresh()

    def generate(self, question="", scene=None):
        owner = self.accounts.active
        history = [] if scene else self.thread.recent(owner)
        recent = self.line(for_prompt=True)
        if not scene and recent:
            history.append({"role": "assistant", "content": recent})
        move = self.w.allow_move and not scene and not self.w.reduced and not self.w.mind.quota.empty
        live = bool(self.w.rig.live)
        instructions, messages = personality.prompt(self.options["dragon_mode"], card=self.w.persona,
            history=history, question=question, scene=scene[0].kind if scene else "", allow_move=move, live=live)
        if not scene and self.bubble and self.bubble.context_scene in personality.SCENES:
            # A local line can include a nickname; the user is replying to an event, not sharing its text.
            context = personality.SCENES[self.bubble.context_scene]
            instructions += "\n用户接的是刚才的桌宠互动。背景提示（已发生，不必再演一遍）：" + context
        selected, known = self.accounts.current.get("model"), self.catalog.copy()

        def complete(cancel):
            token = self.accounts.access(cancel)
            choices = known or api.models(token, cancel)
            slug = selected if selected in dict(choices) else choices[0][0]
            preview = None if scene else lambda raw: self.partial.emit(cancel, raw)
            raw = api.respond(token, slug, instructions, messages, cancel, preview)
            api.check(cancel)
            text, steps = personality.performance(raw, allow_move=move, live=live)
            return choices, text, steps, owner
        self.inflight = scene
        self.begin("scene" if scene else "ask", complete)

    def send(self, question):
        if not self.enabled or self.different_owner:
            return
        if self.job_kind not in ("", "scene"):
            return
        try:
            q = clean_message("user", question)["content"]
        except ValueError as exc:
            self.status = str(exc)
            self.refresh()
            return
        self.clear_scenes()
        self.w.audio.stop()
        self.w.routine.cancel()
        self.question = q
        self.w.mind.last_touch = self.w.clock()
        self.w.mind.play("think", self.w.clock(), "chat_wait", text="", seconds=45, priority=3)
        if self.job_kind == "scene":
            self.refresh()  # The user's message takes precedence as soon as the worker exits.
        else:
            self.generate(question=q)

    def scene(self, beat):
        # Neither authored bubble text nor task references enter the network request.
        self.clear_scenes()
        w, now = self.w, self.w.clock()
        if (not self.enabled or not self.options["scene_ai"] or not beat.speakable or not beat.text
                or w.preview or w.theater or w.mind.in_chat or w.quitting or not w.isVisible() or w.mind.quota.empty
                or w.mind.focus_until > now or beat.kind not in personality.SCENES
                or self.job_kind not in ("", "scene") or self.question or now < self.backoff):
            return
        if beat.priority < 3:
            if w.mind.quiet(now) or now < self.next_auto:
                return
        self.pending = beat, beat.text
        # Keep original reply targets (including the game controls) usable while waiting.
        beat.text, beat.speakable = "…", False
        self.timer.start(460 if beat.priority == 3 else 250)

    def current(self, scene):
        w = self.w
        return (scene and w.mind.action is scene[0] and not w.quitting and w.isVisible()
                and not w.theater and not w.mind.quota.empty and not w.dragging and w.scrub is None
                and not w.mind.focus_until and (scene[0].priority >= 3 or w.mind.level != "quiet"))

    def restore(self, scene):
        if scene and self.w.mind.action is scene[0] and scene[0].text == "…":
            scene[0].text, scene[0].speakable = scene[1], True

    def clear_scenes(self):
        self.timer.stop()
        self.restore(self.pending)
        self.pending = None
        if self.job_kind == "scene":
            self.cancel.set()
            self.restore(self.inflight)

    def try_scene(self):
        if not self.pending:
            return
        if self.job_kind == "scene":
            return
        scene, self.pending = self.pending, None
        if (not self.enabled or not self.current(scene) or self.job_kind or self.question
                or self.w.clock() >= scene[0].until):
            self.restore(scene)
            return
        if scene[0].priority < 3:
            self.next_auto = self.w.clock() + 180
        self.scene_timeout.start(max(1, round(min(6., scene[0].until-self.w.clock()-.5)*1000)))
        self.generate(scene=scene)

    def expire_scene(self):
        # A game or reminder should never expire while waiting for a response.
        if self.job_kind == "scene" and self.current(self.inflight):
            beat = self.inflight[0]
            self.cancel.set()
            self.restore(self.inflight)
            if beat.reply not in ("reel", "retrieve", "burst"):
                beat.until = max(beat.until, self.w.clock() + 3.8)
            self.w.update()

    def present_scene(self, scene, text, steps=()):
        if not self.current(scene):
            self.restore(scene)
            return
        beat, now = scene[0], self.w.clock()
        if now >= beat.until and (beat.reply in ("reel", "retrieve", "burst") or self.w.mind.queue
                                  or now - beat.until > 4):
            self.restore(scene)
            return
        beat.text, beat.generated = personality.scene_text(text, self.w.pet_name), True
        self.last_line = (now + 120, self.accounts.active, text)
        if beat.reply not in ("reel", "retrieve", "burst"):
            beat.until = max(beat.until, now + 4.5)
        # Preserve interactive props, tasks, alerts, naps and user-directed flight.
        if (steps and not isinstance(steps, str) and beat.pose in ("idle", "wave", "wink", "hum", "peek", "think")
                and beat.priority != 2 and not beat.target and not self.w.routine.steps):
            self.w.routine.start(beat, steps[:1], now)
        self.w.mind.last_talk = now
        self.w.ensure_geometry()
        self.w.update()

    def line(self, *, for_prompt=False):
        if self.enabled and self.last_line:
            until, account, text = self.last_line
            if self.w.clock() < until and self.accounts.active == account:
                return personality.scene_text(text, "{pet}" if for_prompt else self.w.pet_name)
        return ""

    def present_answer(self, text, pose, owner):
        text = self.thread.remember(self.question, text, owner, self.w.pet_name)
        self.last_line = None
        self.question = ""
        if self.bubble:
            self.bubble.edit.clear()
        w, m, now = self.w, self.w.mind, self.w.clock()
        if m.in_chat:
            self.bubble.reply(text)
            from .choreography import plan
            steps = plan([pose], allow_move=False) if isinstance(pose, str) else pose
            if not w.allow_move or w.reduced:
                steps = tuple(plan(["flutter"])[0] if s.pose=="flight" else s for s in steps)
            m.play(steps[0].pose, now, "chat", text="", seconds=5.5, priority=3)
            w.routine.start(m.action, steps, now)
            w.say_reply(text)
            w.update()

    def failed(self, exc):
        self.status = str(exc)
        self.backoff = self.w.clock() + 90
        terminal = (exc.code in (api.LIMIT, "permission", "subscription_sharing_user_not_eligible",
                    "invalid_client", "no_models", "subscription_sharing_unsupported_capability")
                    or exc.code in api.CLOSED or exc.status in (401, 403))
        if terminal:
            self.last_line = None
            self.catalog = []
            self.options["chat_ai"] = False
            self.w.save()
            self.clear_scenes()
        if exc.code == api.LIMIT:
            w, m, now = self.w, self.w.mind, self.w.clock()
            if m.in_chat or (w.isVisible() and not m.quiet(now) and not w.theater):
                m.play("drool", now, "plan_limit", text="ChatGPT 用量碰到上限啦。我先用两滴口水顶班。",
                       priority=3 if m.in_chat else 2, seconds=7, reply="manage")
            if self.bubble and self.bubble.isVisible():
                self.bubble.limit()
        elif terminal and not (self.bubble and self.bubble.isVisible()):
            w, m, now = self.w, self.w.mind, self.w.clock()
            if w.isVisible() and not m.quiet(now) and not w.theater:
                m.play("peek", now, "chat_status", text="AI 暂停了，我先用本地台词陪你。", priority=2,
                       seconds=6, reply="chat")

    @Slot(object, object)
    def done(self, result, exc):
        kind, cancelled, scene = self.job_kind, self.cancel.is_set(), self.inflight
        self.job_kind, self.inflight = "", None
        self.preview_text = ""
        self.scene_timeout.stop()
        if self.w.quitting:
            return
        if scene and (cancelled or exc):
            self.restore(scene)
        try:
            if kind == "login" and exc is None:
                if self.bubble:
                    self.bubble.edit.clear()
                self.catalog = []
                self.change("chat_ai", False)
                self.status = "登录好啦。要让我即兴接话吗？" if result else "已登录，尚未授权使用套餐。请重新授权。"
                if result and self.bubble and self.bubble.isVisible() and not self.accounts.current.get("welcomed"):
                    self.accounts.mark_welcomed()
                    self.bubble.welcome()
            elif kind == "logout" and exc is None:
                self.status = ("已退出当前账号。" if result else
                               "已退出本机，远端撤销未确认。请在 ChatGPT 设置里断开应用。")
            elif exc and (not cancelled or exc.code == api.LIMIT or exc.code in api.CLOSED):
                if kind == "login":
                    self.status = str(exc)
                else:
                    self.failed(exc)
            elif cancelled:
                if not self.status and kind != "scene":
                    self.status = "已取消。"
            elif kind == "models":
                self.catalog = result
                self.backoff = 0
            elif self.enabled:
                self.catalog, text, pose, owner = result
                self.backoff = 0
                if owner == self.accounts.active:
                    if scene:
                        self.present_scene(scene, text, pose)
                    else:
                        self.present_answer(text, pose, owner)
        except (OSError, ValueError, RecursionError):
            self.status = "记录未能写入本机。请检查目录权限和可用空间。"
        if kind == "ask":
            self.question = ""  # Draft remains in the editor until a complete reply was saved.
        if kind == "scene" and self.question:
            if self.enabled and not self.different_owner:
                self.generate(self.question)
                return
            self.question = ""
        if not self.question and self.w.mind.action.kind == "chat_wait":
            self.w.mind.dismiss(self.w.clock())
        if self.pending and not self.timer.isActive():
            self.try_scene()
        self.refresh()
