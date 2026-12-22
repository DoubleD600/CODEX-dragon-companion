"""The real transparent pet and input widgets with generated, strictly offline data."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import time
from threading import Event
import unittest
from unittest.mock import patch

from PySide6.QtCore import QPoint, QRect, QSize, Qt, QThreadPool
from PySide6.QtGui import QInputMethodEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QFileDialog

from dragon_companion import dialogue, openai_api as api, personality, private
from dragon_companion.chat import Chat
from dragon_companion.desktop import DesktopAdapter
from dragon_companion.layout import arrange
from dragon_companion.preferences import read_prefs
from dragon_companion.preview import settings, FirstFlight
from dragon_companion.ui import PetWindow


class ThreadTests(unittest.TestCase):
    def test_roles_export_reset_import_and_owner(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            d = dialogue.Dialogue(root / "private")
            d.remember("早安", "早！", "owner")
            self.assertEqual(dialogue.Dialogue(d.path.parent).messages, d.messages)
            with self.assertRaises(ValueError):
                d.recent("other")
            d.export_to(root / "export.json")
            exported = json.loads((root / "export.json").read_text("utf-8"))
            self.assertEqual(exported, {"format": dialogue.FORMAT, "messages": d.messages})
            with self.assertRaises(ValueError):
                d.export_to(d.path)
            d.replace([])
            self.assertFalse(d.messages)
            d.replace(d.imported(root / "export.json"))
            self.assertEqual(d.messages, exported["messages"])
            for bad in ({"role":"system","content":"example"}, {"role":"user","content":"hello","token":1},
                        {"role":"assistant","content":" "}, {"role":"developer","content":"x"},
                        {"role":"user","content":"a"*4001}, {"role":"user","content":"\u0005"}):
                with self.assertRaises(ValueError):
                    d.replace([bad])
                self.assertEqual(dialogue.Dialogue(d.path.parent).messages, exported["messages"])
            with patch.object(private.os,"replace",side_effect=OSError), self.assertRaises(OSError):
                d.replace([])
            self.assertEqual(dialogue.Dialogue(d.path.parent).messages, exported["messages"])

    def test_bounded_input_and_scene_isolation(self):
        with TemporaryDirectory() as folder:
            d = dialogue.Dialogue(Path(folder) / "chat")
            d.replace([dialogue.clean_message("user", "a"*1000)]*25,"demo")
            self.assertEqual(len(d.recent("demo")),12)
        for on in (True, False):
            role, data = personality.prompt(on, question="你好")
            self.assertIn("桌宠",role)
            self.assertNotIn("龙龙", role)
            self.assertIn("{pet}", role)
            self.assertEqual("dragon-girl" in role, on)
            self.assertEqual(data, [{"role":"user","content":"你好"}])
            self.assertGreater(len(personality.SCENES),75)
            for key in personality.SCENES:
                _, scene = personality.prompt(on, question="unknown-test-title", history=data, scene=key)
                self.assertEqual(len(scene),1)
                self.assertNotIn("unknown-test-title", str(scene))
                self.assertIn(personality.SCENES[key],scene[0]["content"])
                self.assertNotIn("龙龙", scene[0]["content"])
        with self.assertRaises(ValueError):
            personality.prompt(True,scene="not-an-event")
        text, pose = personality.answer('{"text":"{pet}在！","pose":"open-file"}')
        text = personality.scene_text(text, "小豆")
        self.assertEqual((text,pose),("小豆在！","wink"))
        self.assertLessEqual(len(personality.scene_text("a"*80,"豆")),36)

    def test_action_suffix_is_not_dialogue(self):
        line = "想呀～再摸摸头顶，顺便轻轻揉揉龙角中间，好舒服的！"
        raw = line + '{"pose":"pat"}'
        self.assertEqual(personality.answer(raw), (line, "pat"))
        self.assertEqual(personality.answer('{"pose":"pat","text":"你好"}'), ("你好","pat"))
        self.assertEqual(personality.answer(raw+'{"pose":"bow"}'), (line,"bow"))
        mixed = line + '{"motions":[{"pose":"flight","distance":9999},{"pose":"bow"}]}'
        text, steps = personality.performance(mixed, allow_move=False)
        self.assertEqual(text, line)
        self.assertEqual([s.pose for s in steps], ["flutter", "bow"])
        for bad in ('{"pose":"run-command"}', '{"pose":pat}', '{"pose":"pat"', '{"pose"', '{"pose":"pat","command":"hidden"}'):
            self.assertEqual(personality.answer(line + bad), (line, "wink"))
        # Action JSON inside the text field is hidden; structured controls win.
        embedded = json.dumps({"text":raw,"pose":"hug"}, ensure_ascii=False)
        self.assertEqual(personality.answer(embedded), (line, "hug"))
        self.assertEqual(personality.preview_text(embedded), line)
        for fragment in ('{', '{"', '{"po', '{"pose"', '{"pose":"pa'):
            partial = json.dumps({"text":line+fragment}, ensure_ascii=False)[:-2]
            self.assertEqual(personality.preview_text(partial), line)
        # A non-protocol example or fenced code is ordinary dialogue, not a cue.
        example = '示例：{"name":"小龙"}'
        self.assertEqual(personality.answer(example), (example, "wink"))
        example = '示例：`{"pose":"pat"}`'
        self.assertEqual(personality.answer(example), (example, "wink"))

    def test_name_history_survives_restart_without_pinning_prompts(self):
        with TemporaryDirectory() as root:
            folder = Path(root) / "account"
            d = dialogue.Dialogue(folder)
            text = d.remember("叫什么？", "我是{pet}。", "owner", "小糖")
            self.assertEqual(text, "我是小糖。")
            d = dialogue.Dialogue(folder)
            self.assertEqual(d.messages[-1]["content"], "我是小糖。")
            self.assertEqual(d.recent("owner")[-1]["content"], "我是{pet}。")
            self.assertEqual(d.remember("现在呢？", "{pet}！", "owner", "棉&花"), "棉&花！")
            self.assertNotIn("小糖", str(d.recent("owner")))
            self.assertNotIn("棉&花", str(d.recent("owner")))
            d.export_to(Path(root)/"out.json")
            history = d.imported(Path(root)/"out.json")
            self.assertEqual(history, d.messages)
            self.assertNotIn("{pet}", str(history))
            d.replace([dict(role="user", content="小糖和{pet}都好听")], "owner")
            self.assertEqual(d.recent("owner"), d.messages)

    def test_bubble_geometry(self):
        for screen in (QRect(-1920,0,1920,1010), QRect(0,0,1024,680), QRect(1700,-120,960,530)):
            for point in (screen.topLeft(),screen.topRight(),screen.center(),screen.bottomLeft(),screen.bottomRight()):
                for zoom in (.7,1.,1.35,1.8):
                    for height in (94,135,254):
                        b = arrange(screen,point,zoom,True,False,False,QSize(310,height))
                        self.assertTrue(screen.contains(b.bounds))
                        self.assertAlmostEqual(b.bubble.width()*b.scale,310)
                        self.assertAlmostEqual(b.bubble.height()*b.scale,height)
                        self.assertFalse(b.stage.adjusted(0,1,0,-1).intersects(b.bubble))
                        self.assertGreater(b.stage.center().x(), b.bubble.left())
                        self.assertLess(b.stage.center().x(), b.bubble.right())


class BubbleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=QApplication.instance() or QApplication([])

    def setUp(self):
        self.tmp=TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        blocked = patch.object(api,"_fetch",side_effect=AssertionError("Network forbidden"))
        self.addCleanup(blocked.stop)
        self.transport=blocked.start()
        opts=settings()
        w=self.w=PetWindow(opts,FirstFlight(),DesktopAdapter(opts), self.root / "prefs.json")
        self.addCleanup(self.finish)
        w.show_pet()
        w.timer.stop()
        w.refresh_timer.stop()
        self.wait()
        w.open_chat()
        self.assertIsNone(w.chat, "Offline preview must stay offline")
        w.preview=False
        w.frame_time=w.clock()+10
        w.mind.dismiss(w.clock())
        w.chat=self.c=Chat(w,self.root / "local")
        self.catalog=[("sample","Sample")]

    def finish(self):
        self.w.quitting=True
        if self.w.chat:
            self.w.chat.stop()
        self.w.tray.hide()
        self.w.close()
        self.wait()
        self.w.deleteLater()
        self.transport.assert_not_called()

    def wait(self):
        for i in range(3):
            self.assertTrue(QThreadPool.globalInstance().waitForDone(6000))
            self.app.processEvents()

    def connect(self, show=True):
        c=self.c
        c.accounts._save(dict(client_id="demo",subject="test",access_token="example",expires_at=time.time()+600,
                              scopes=[api.PLAN],signed=True),active="demo")
        c.catalog = self.catalog
        c.change("chat_ai", True)
        if show:
            self.w.handle("chat")
            return c.bubble

    def test_preview_does_not_commit_partial_messages(self):
        bubble = self.connect()
        c = self.c
        c.job_kind = "ask"
        c.partial.emit(c.cancel, '{"text":"你好{pe')
        self.assertEqual(bubble.plain, "你好")
        c.partial.emit(c.cancel, '{"text":"你好{pet}","pose":"hug"}')
        self.assertEqual(bubble.plain, "你好" + self.w.pet_name)
        c.cancel.set()
        c.partial.emit(c.cancel, '{"text":"late')
        self.assertNotIn("late", bubble.plain)
        c.done(None, None)
        self.assertFalse(c.preview_text)
        self.assertFalse(c.thread.messages)

    def test_plain_reply_with_action_suffix_reaches_bubble_voice_history_clean(self):
        w, c = self.w, self.c
        bubble = self.connect()
        line = "想呀～再摸摸头顶，顺便轻轻揉揉龙角中间，好舒服的！"
        with patch.object(api,"respond",return_value=line+'{"pose":"pat"}'), patch.object(w,"say_reply") as speak:
            c.send("摸摸头")
            self.wait()
            speak.assert_called_once_with(line)
        self.assertEqual(bubble.plain, line)
        self.assertEqual(w.current_state(), "pat")
        self.assertEqual(c.thread.messages[-1]["content"], line)

    def test_typing_send_and_reply_in_a_child_widget(self):
        w,c=self.w,self.c
        w.open_chat()
        bubble=c.bubble
        self.assertEqual(bubble.mode,"login")
        self.assertFalse(bubble.login.icon().isNull())
        self.assertFalse(bubble.isWindow())
        self.assertIs(bubble.parentWidget(),w)
        self.assertFalse(c.enabled)
        self.connect()
        self.assertIs(c.bubble,bubble)
        self.assertTrue(w.mind.in_chat)
        self.assertTrue(bubble.edit.isVisible())
        self.assertLess(bubble.body.geometry().bottom(),bubble.edit.geometry().top())
        self.assertTrue(w.rect().contains(bubble.geometry()))
        for text in ("今天","开心吗？"):
            event=QInputMethodEvent()
            event.setCommitString(text)
            self.app.sendEvent(bubble.edit,event)
            if text=="今天":
                QTest.keyClick(bubble.edit,Qt.Key_Return,Qt.ShiftModifier)
        with patch.object(api,"respond",return_value='{"text":"开心呀！","pose":"hum"}') as ask:
            QTest.keyClick(bubble.edit, Qt.Key_Return)
            self.assertEqual(bubble.mode,"pending")
            self.wait()
            ask.assert_called_once()
            self.assertEqual(ask.call_args.args[3], [dict(role="user",content="今天\n开心吗？")])
        self.assertEqual((bubble.mode,bubble.plain,w.current_state()),("answer","开心呀！","hum"))
        self.assertFalse(bubble.edit.isVisible())
        self.assertFalse(w.mind.action.speakable)
        QTest.mouseClick(bubble.reply_button,Qt.LeftButton)
        self.assertTrue(bubble.edit.isVisible())
        self.assertFalse(bubble.edit.toPlainText())
        self.assertEqual(len(c.thread.messages),2)
        QTest.keyClick(bubble.edit,Qt.Key_Escape)
        self.assertFalse(bubble.isVisible())
        self.assertFalse(w.mind.in_chat)
        self.assertTrue(read_prefs(w.prefs_path)["chat_ai"])
        self.assertNotIn("今天",w.prefs_path.read_text("utf-8"))

    def test_scene_action_suffix_does_not_pollute_speech_or_followup(self):
        self.connect(False)
        c,w = self.c,self.w
        line = "想呀～再摸摸头顶，好舒服！"
        w.mind.play("pat",w.clock(),"pat",priority=3)
        self.assertIsNotNone(c.pending)
        with patch.object(api,"respond",return_value=line+'{"pose":"pat"}'):
            c.try_scene()
            self.wait()
        self.assertTrue(w.mind.action.generated)
        self.assertEqual(w.mind.action.text,line)
        self.assertEqual(c.line(for_prompt=True),line)
        self.assertFalse(c.thread.messages)

    def test_improv_only_emits_scene_and_can_answer_it(self):
        self.connect(False)
        c,w=self.c,self.w
        c.thread.remember("private draft","private answer","demo")
        w.mind.play("proud",w.clock(),"done",priority=2,target="internal-id")
        self.assertIsNotNone(c.pending)
        with patch.object(api,"respond",return_value='{"text":"接住星星！"}') as ask:
            c.try_scene()
            self.wait()
            self.assertTrue(w.mind.action.generated)
            self.assertFalse(w.mind.action.speakable)
            self.assertEqual(w.mind.action.target,"internal-id")
            self.assertEqual(len(c.thread.messages),2)
            self.assertNotIn("private",str(ask.call_args.args))
            self.assertNotIn("internal-id",str(ask.call_args.args))
            self.assertEqual(w.mind.action.text,"接住星星！")
            w.ensure_geometry()
            w.grab()
            self.assertIn("chat", [a[1] for a in w.actions])
            w.open_chat()
            c.send("是什么颜色？")
            self.wait()
            self.assertEqual(ask.call_args.args[3][-2],{"role":"assistant","content":"接住星星！"})
        c.bubble.fold()
        w.mind.play("peek",w.clock(),"think",priority=1)
        self.assertIsNone(c.pending)
        w.mind.play("wave",w.clock(),"report",text="task information")
        self.assertIsNone(c.pending)

    def test_tab_completes_without_sending_including_scene_and_nickname(self):
        self.connect(False)
        w,c=self.w,self.c
        c.change("scene_ai",False)
        w.mind.play("sock",w.clock(),"sock")
        c.open()
        b=c.bubble
        e=b.edit
        self.app.processEvents()
        self.assertTrue(e.visible_hint())
        self.assertEqual(e.hint, "那另一只袜子呢？")
        self.assertFalse(e.toPlainText())
        self.assertFalse(b.send.isEnabled())
        e.insertPlainText("那另")
        self.assertEqual(e.hint,"一只袜子呢？")
        QTest.keyClick(e, Qt.Key_Tab)
        self.assertEqual(e.toPlainText(),"那另一只袜子呢？")
        self.assertTrue(b.send.isEnabled())
        self.assertEqual(c.job_kind,"")
        self.assertFalse(c.thread.messages)
        e.undo()
        self.assertEqual(e.toPlainText(),"那另")
        w.set_pet_name("小弦")
        e.clear()
        e.insertPlainText("小")
        self.assertTrue(e.hint.startswith("弦"))
        QTest.keyClick(e, Qt.Key_Tab)
        self.assertEqual(e.toPlainText(),"小弦，在吗？")
        self.assertFalse(self.transport.called)

    def test_tab_ignores_composition_selection_caret_and_can_be_disabled(self):
        b=self.connect()
        self.app.processEvents()
        e=b.edit
        e.insertPlainText("今天")
        self.assertTrue(e.visible_hint())
        self.app.sendEvent(e, QInputMethodEvent("xin", []))
        self.assertFalse(e.visible_hint())
        QTest.keyClick(e,Qt.Key_Tab)
        self.assertTrue(e.hasFocus() and e.ime)
        QTest.keyClick(e,Qt.Key_Return)
        self.assertFalse(self.c.job_kind)
        self.assertEqual(e.toPlainText(),"今天")
        self.app.sendEvent(e, QInputMethodEvent())
        e.setFocus()
        e.selectAll()
        self.assertFalse(e.visible_hint())
        cur=e.textCursor()
        cur.setPosition(1)
        e.setTextCursor(cur)
        self.assertFalse(e.visible_hint())
        cur.setPosition(2)
        e.setTextCursor(cur)
        self.assertTrue(e.visible_hint())
        b.option("tab_complete",False)
        self.assertFalse(e.visible_hint())
        self.assertFalse(read_prefs(self.w.prefs_path)["tab_complete"])
        QTest.keyClick(e,Qt.Key_Tab)
        self.assertEqual(e.toPlainText(),"今天")
        self.assertFalse(self.transport.called)

    def test_rename_while_generating_uses_the_current_nickname(self):
        b=self.connect()
        c,w=self.c,self.w
        w.set_pet_name("小弦")
        with patch.object(api, "respond", return_value='{"text":"我是{pet}。","pose":"wink"}') as sent:
            c.send("你叫什么？")
            w.set_pet_name("小雪")
            self.wait()
            self.assertEqual(b.plain, "我是小雪。")
            self.assertEqual(b.edit.context[0], "小雪")
            self.assertNotIn("小弦", str(sent.call_args.args))
            b.expand()
            w.set_pet_name("小星")
            c.send("再说一次")
            self.wait()
            self.assertEqual(b.plain, "我是小星。")
            self.assertNotIn("小雪", str(sent.call_args.args))
            self.assertNotIn("龙龙", str(sent.call_args.args))
            self.assertEqual(c.thread.messages[1]["content"], "我是小雪。")
            self.assertEqual(c.thread.messages[3]["content"], "我是小星。")

    def test_reply_to_scripted_action_gets_only_a_safe_scene_hint(self):
        self.connect(False)
        w,c = self.w,self.c
        c.change("scene_ai", False)
        w.mind.play("sock", w.clock(), "sock", priority=3)
        w.mind.action.text = "example-nickname"
        c.last_line=(w.clock()+20, c.accounts.active, "older unrelated improv")
        c.open()
        self.assertEqual(c.bubble.plain, "example-nickname")
        with patch.object(api, "respond", return_value="在这儿呢。") as ask:
            c.send("然后呢？")
            self.wait()
            a = ask.call_args.args
            self.assertIn(personality.SCENES["sock"], a[2])
            self.assertNotIn("example-nickname", str(a))
            self.assertNotIn("older unrelated improv", str(a))
            c.bubble.expand()
            c.send("今天怎么样？")
            self.wait()
            self.assertNotIn(personality.SCENES["sock"], ask.call_args.args[2])

    def test_plan_consent_and_limits_stay_in_the_bubble(self):
        b = self.connect()
        c = self.c
        c.change("chat_ai", False)
        b.enable()
        self.assertEqual(b.mode, "consent")
        self.assertTrue(b.agree.isVisible() and b.usage.isVisible())
        self.assertIn("使用套餐", b.plain)
        self.assertFalse(c.enabled)
        b.option("scene_ai", False)
        self.assertIn("已关场景即兴", b.plain)
        QTest.mouseClick(b.agree, Qt.LeftButton)
        self.assertEqual(b.mode, "type")
        self.assertTrue(c.enabled)
        c.failed(api.failure({"error": {"code": api.LIMIT}},429))
        self.assertFalse(c.enabled)
        self.assertEqual(b.mode, "limit")
        self.assertTrue(b.billing.isVisible() and b.decline.isVisible())
        self.assertFalse(b.agree.isVisible())
        QTest.mouseClick(b.decline, Qt.LeftButton)
        self.assertFalse(b.isVisible())

    def test_unattended_composer_stows_draft_and_releases_alerts(self):
        b = self.connect()
        b.edit.setPlainText("话还没说完")
        b.edit.clearFocus()
        self.assertTrue(b.timeout.isActive())
        with patch.object(b, "underMouse", return_value=False):
            b.rest()
        self.assertFalse(self.w.mind.in_chat)
        self.c.open()
        self.assertEqual(b.edit.toPlainText(), "话还没说完")

    def test_stale_reply_focus_hide_and_disable(self):
        self.connect(False)
        c,w=self.c,self.w
        gate, started=Event(),Event()
        def wait_for_next(*_):
            started.set()
            gate.wait(3)
            return '{"text":"stale reply"}'
        with patch.object(api,"respond",side_effect=wait_for_next):
            w.act("wing")
            c.try_scene()
            self.assertTrue(started.wait(2))
            w.act("tease")
            gate.set()
            self.wait()
            self.assertNotEqual(w.mind.action.text,"stale reply")
            self.assertEqual(w.mind.action.kind,"huff")
        w.hide()
        self.assertIsNone(c.pending)
        w.show_pet()
        w.start_focus(25)
        w.act("wing")
        self.assertIsNone(c.pending)
        w.start_focus(0)
        c.change("chat_ai",False)
        w.act("feed")
        self.assertTrue(w.mind.action.speakable)
        self.assertIsNone(c.pending)

    def test_queued_alerts_and_no_overwriting_draft(self):
        b=self.connect()
        c,w=self.c,self.w
        b.edit.setPlainText("还没说完")
        w.mind.play("ask",w.clock(),"ask",priority=2,target="demo")
        w.mind.play("done",w.clock(),"done",priority=2)
        self.assertEqual(len(w.mind.queue),2)
        w.mind.tick(w.clock()+3,w.mind.wall)
        self.assertEqual(b.edit.toPlainText(),"还没说完")
        b.fold()
        w.mind.tick(w.clock()+4,w.mind.wall)
        self.assertEqual(w.mind.action.kind,"done")
        c.open()
        self.assertEqual(b.edit.toPlainText(),"还没说完")
        c.change("dragon_mode",False)
        self.assertFalse(read_prefs(w.prefs_path)["dragon_mode"])
        c.change("scene_ai",False)
        self.assertFalse(read_prefs(w.prefs_path)["scene_ai"])

    def test_questions_cancel_errors_and_usage_limit(self):
        b=self.connect()
        c,w=self.c,self.w
        b.edit.setPlainText("test")
        with patch.object(api,"respond",return_value="cancelled answer"):
            b.submit()
            b.cancel()
            self.wait()
        self.assertFalse(c.thread.messages)
        self.assertEqual(b.edit.toPlainText(),"test")
        with patch.object(api,"respond",side_effect=api.Problem("网络不可用","network")):
            b.submit()
            self.wait()
        self.assertTrue(c.enabled)
        self.assertIn("网络",b.plain)
        with patch.object(b,"limit") as limit, patch.object(api,"respond",
                    side_effect=api.failure({"error":{"code":api.LIMIT}},429)):
            b.submit()
            self.wait()
            limit.assert_called_once()
        self.assertEqual(w.current_state(),"drool")
        self.assertFalse(c.enabled)
        self.assertTrue(c.accounts.available)
        self.assertFalse(c.thread.messages)
        self.assertIn("上限",b.plain)

    def test_history_import_export_reset_and_model_pick(self):
        b=self.connect()
        c=self.c
        file=str(self.root/"out.json")
        c.thread.remember("a", "<img src='example'>", "demo")
        b.browse(-1)
        self.assertIn("<img",b.body.toPlainText())
        b.browse(-1)
        self.assertEqual(b.plain,"a")
        with patch.object(QFileDialog,"getSaveFileName",return_value=(file,"")):
            b.export_file()
        with patch.object(b,"confirm",return_value=True):
            b.reset()
            self.assertEqual(c.thread.messages,[])
            with patch.object(QFileDialog,"getOpenFileName",return_value=(file,"")):
                b.import_file()
        self.assertEqual(c.thread.messages[0]["content"],"a")
        c.choose_model("sample")
        self.assertEqual(c.accounts.current["model"],"sample")
        b.edit.setPlainText("x")
        with patch.object(api,"respond",return_value="你好"*120):
            b.submit()
            self.wait()
        self.assertGreater(b.body.verticalScrollBar().maximum(),0)
        self.assertIn("你好"*120,b.body.toPlainText())

    def test_switching_accounts_cannot_send_old_messages(self):
        b=self.connect()
        c=self.c
        c.thread.remember("history", "test","demo")
        c.accounts._save(dict(client_id="another",subject="other",access_token="test",scopes=[api.PLAN],
                              signed=True,expires_at=time.time()+600))
        c.select_account("another")
        c.catalog=self.catalog
        c.change("chat_ai",True)
        self.assertTrue(c.different_owner)
        self.assertEqual(b.mode,"problem")
        self.assertFalse(b.edit.isVisible())
        c.send("never")
        self.assertFalse(c.job_kind)
        c.replace([])
        self.assertFalse(c.different_owner)
        self.assertTrue(b.edit.isVisible())
