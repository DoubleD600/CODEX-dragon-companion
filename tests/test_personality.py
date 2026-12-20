"""The pet name never changes source data. Speech accepts only authored lines."""
from pathlib import Path
import json
import os
import tempfile
import threading
import unittest

os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from PySide6.QtWidgets import QApplication, QLineEdit, QPushButton
from PySide6.QtCore import QThreadPool
from dragon_companion.audio import Audio
from dragon_companion.identity import nickname, ask_name, menu_text
from dragon_companion.config import Settings
from dragon_companion.models import Snapshot
from dragon_companion.mind import Mind
from dragon_companion.ui import PetWindow
from dragon_companion.preferences import read_prefs


class Local:
    def snapshot(self):
        return Snapshot()


class IdentityTests(unittest.TestCase):
    def test_bad_and_normal_names(self):
        for text in (" ", "a\nb", "\u202eboom", "x"*13, None, "\u200d"):
            with self.assertRaises(ValueError):
                nickname(text)
        self.assertEqual(nickname("  眠眠🐉  "), "眠眠🐉")
        self.assertEqual(nickname("e\u0301"), "é")
        self.assertEqual(nickname("云"*12), "云"*12)
        self.assertEqual(menu_text("A&B"), "A&&B")
        name = "A&B"
        m=Mind(Settings(pet_name=name),80)
        self.assertIn(name, m.pick("voice_on"))
        m.play("wave",80,"report",text="龙龙的练习本")
        self.assertEqual(m.action.text, "龙龙的练习本")
        self.assertFalse(m.action.speakable)

    def test_configuration_round_trip_and_invalid_types(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/"config.json"
            good=Settings(pet_name="小棉花", tts=True, sound=True, skin="longlong")
            good.save(path)
            self.assertEqual(Settings.load(path),good)
            for item in ({"pet_name": True}, {"pet_name":"\u200b"}, {"sound":1},
                         {"reduced_motion":[]}, {"tts":"false"}, {"skin":"missing"}):
                path.write_text(json.dumps(item),encoding="utf8")
                with self.subTest(value=item), self.assertRaises(ValueError):
                    Settings.load(path)
                self.assertEqual(read_prefs(path),{})

    def test_rename_only_rewrites_queued_script_lines(self):
        m=Mind(Settings(),10)
        m.play("pat",10,priority=4)
        m.play("wave",11,"voice_on",priority=2)
        m.play("read",12,"report",priority=2,text="龙龙的着陆程序")
        m.rename("梨子")
        self.assertIn("梨子",m.queue[0].text)
        self.assertNotIn("龙龙",m.queue[0].text)
        self.assertEqual(m.queue[1].text,"龙龙的着陆程序")
        self.assertFalse(m.queue[1].speakable)

    def test_unavailable_voice_and_cue_are_private_and_recoverable(self):
        failed=threading.Event()
        def broken():
            raise OSError("private details")
        class BrokenCue:
            def play(self, event): broken()
        audio=Audio(broken, BrokenCue(), failed.set)
        m=Mind(Settings(pet_name="小梨"),10)
        m.play("wave",11,"voice_on")
        with self.assertLogs(level="WARNING") as log:
            audio.announce(m.action)
            self.assertTrue(failed.wait(2))
            audio.effect("feed")
        self.assertIsNone(audio._worker)
        self.assertIsNone(audio._pending)
        self.assertNotIn("private details",str(log.output))
        self.assertNotIn("小梨",str(log.output))

    def test_reopen_name_dialog_and_restore(self):
        app=QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as folder:
            prefs=Path(folder)/"pet.json"
            for before,after in (("龙龙","小梨"),("小梨","龙龙")):
                widget=PetWindow(Settings(),Local(),Local(),prefs)
                try:
                    widget.timer.stop()
                    widget.refresh_timer.stop()
                    QThreadPool.globalInstance().waitForDone()
                    app.processEvents()
                    self.assertEqual(widget.pet_name,before)
                    ask_name(widget)
                    dialog=widget.name_dialog
                    entry=dialog.findChild(QLineEdit,"nickname")
                    button=dialog.findChild(QPushButton,"save")
                    entry.setText(" ")
                    self.assertFalse(button.isEnabled())
                    if after=="龙龙":
                        dialog.findChild(QPushButton,"reset").click()
                    else:
                        entry.setText(after)
                    button.click()
                    app.processEvents()
                    self.assertEqual(read_prefs(prefs)["pet_name"],after)
                    self.assertIn(after,widget.tray.toolTip())
                    self.assertIn(after,widget.windowTitle())
                    self.assertIn(after,widget.mind.pick("voice_on"))
                    self.assertIsNone(widget.name_dialog)
                    self.assertIsNone(widget.audio._worker)
                finally:
                    widget.quitting=True
                    widget.tray.hide()
                    widget.close()
                    widget.deleteLater()
                    app.processEvents()

    def test_voice_and_cue_routing(self):
        called=[]
        ready=threading.Event()
        class Engine:
            def speak(self,line):
                called.append(line)
                ready.set()
            def busy(self): return True
            def close(self): called.append("close")
        class Cue:
            def play(self,k): called.append(k)
        audio=Audio(Engine,Cue())
        m=Mind(Settings(pet_name="蓝莓"),12)
        m.play("read",14,text="演示任务：龙龙",kind="report")
        audio.announce(m.action)
        self.assertIsNone(audio._worker)
        audio.effect("feed")
        m.play("wave",15,"voice_on")
        audio.announce(m.action)
        self.assertTrue(ready.wait(1))
        audio.stop(True)
        self.assertIsNone(audio._worker)
        self.assertEqual(called,["feed",m.action.text,"close"])
        self.assertIn("蓝莓",called[1])
