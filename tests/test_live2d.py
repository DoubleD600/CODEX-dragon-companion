"""Exercise the shipping model, the legacy switch and the real Qt gestures."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt, QPoint, QPointF, QThreadPool
from PySide6.QtGui import QPainter, QImage
from PySide6.QtTest import QTest

from dragon_companion.__main__ import profile, preferences
from dragon_companion.cubism import FOLDER, LiveModel
from dragon_companion.mind import Mind
from dragon_companion.motion import goal
from dragon_companion.performance import Performer, advance_angle
from dragon_companion.preferences import read_prefs
from dragon_companion.preview import FirstFlight, settings
from dragon_companion.rig import Rig, STAGE_W, STAGE_H
from dragon_companion.surface import LIBRARY, FORMAT
from dragon_companion.ui import PetWindow, SHOWCASE, QUOTA_SHOW


class MotionTests(unittest.TestCase):
    def test_whole_turn_each_frame_rate_and_pose(self):
        for fps in (18,30,60):
            for pose in ("turn","drool_turn"):
                driver = Performer()
                track = []
                trace = []
                for i in range(int(fps*5.3)+1):
                    t = i/fps
                    q = goal(pose,t,t,(0.,0.))
                    v = driver.drive(q,pose,t,t,0.,0.,False)
                    track.append(v["ParamTurn"])
                    trace.append(v)
                    self.assertEqual(v["ParamDepleted"],float(pose=="drool_turn"))
                self.assertGreater(max(track),179.9)
                self.assertLess(track[-1],.1)
                self.assertLess(max(abs(a-b) for a,b in zip(track,track[1:])),194/fps)
                self.assertGreater(sum(87<a<93 for a in track), 1)
                for channel in ("HairBack","HairTip","HairFront","Ahoge","WingL","WingR",
                                "TailRoot","TailTip","SkirtL","SkirtR","Tassel"):
                    values = [item["Param"+channel] for item in trace]
                    self.assertGreater(max(values)-min(values),.055,channel)
                self.assertNotEqual(trace[fps]["ParamTailRoot"], trace[fps]["ParamTailTip"])

    def test_interrupt_and_repeated_redraw_preserve_momentum(self):
        x,v = 90.,150.
        a,b = advance_angle(x,v,0,.02)
        self.assertGreater(a,x)
        self.assertGreater(b,0.)
        self.assertLess(b,v)
        p = Performer()
        for i in range(22):
            t = i/30
            q = goal("turn",t,t,(0,0))
            p.drive(q,"turn",t,t,0,0,False)
        before = p.dynamics.copy()
        p.drive(q,"turn",t,t,0,0,False)
        self.assertEqual(before,p.dynamics)
        d = p.drive(q,"idle",t+.01,0,0,0,False)
        self.assertGreater(d["ParamTurn"],12)
        d = p.drive(q,"turn",t+.02,2.,0,0,False,reduced=True)
        self.assertEqual(d["ParamTurn"],0)
        self.assertEqual(d["ParamWingL"],0)

    def test_preview_story_and_isolated_settings(self):
        with patch("dragon_companion.preview.time",return_value=1234) as clock:
            pet = FirstFlight()
            brain = Mind(settings(),100)
            for t,activity in ((1,"read"),(14,"write"),(24,"test"),(38,""),(45,""),(67,"")):
                clock.return_value=1234+t
                sample=pet.snapshot()
                self.assertEqual(sample.tasks[0].activity,activity)
                brain.ingest(sample,100+t,1234+t)
                self.assertEqual(bool(brain.quota.empty),44<=t<66)
        with tempfile.TemporaryDirectory() as d, patch("dragon_companion.__main__.config_directory",return_value=Path(d)):
            legacy = Path(d)/"companion.json"
            data = '{"skin":"longlong","pet_name":"小梨","scale":1.2,"tts":"false"}'
            legacy.write_text(data,encoding="utf8")
            self.assertNotEqual(profile(True),profile())
            self.assertEqual(read_prefs(preferences(profile(True),preview=True)),{})
            self.assertEqual(read_prefs(preferences(profile())),{"pet_name":"小梨","scale":1.2})
            self.assertEqual(legacy.read_text(encoding="utf8"),data)
            self.assertNotEqual(preferences(profile(),Path(d)/"app.json"),Path(d)/"app.pet.json")

    def test_missing_renderer_does_not_hide_the_original(self):
        with patch("dragon_companion.rig.LiveModel",side_effect=OSError("unavailable")):
            with self.assertLogs(level="WARNING"):
                rig=Rig(skin="live2d")
            self.assertTrue(rig.fallback)
            self.assertEqual(rig.skin,"longlong")

    def test_runtime_model_manifest(self):
        folder=FOLDER/"Longlong"
        refs=json.loads((folder/"Longlong.model3.json").read_text(encoding="utf8"))["FileReferences"]
        self.assertEqual((folder/refs["Moc"]).read_bytes()[:4],b"MOC3")
        self.assertEqual(len(refs["Textures"]),2)
        self.assertTrue(all((folder/f).is_file() for f in refs["Textures"]))
        manifest=json.loads((folder/refs["DisplayInfo"]).read_text(encoding="utf8"))
        params={item["Id"] for item in manifest["Parameters"]}
        self.assertEqual(len(params),38)
        self.assertTrue({"ParamDab","ParamDrip","ParamShine","ParamTurn","ParamDepleted"} <= params)
        self.assertEqual({row["Name"] for row in refs["Expressions"]},
                         {"Calm","Delight","Smile","Wink","Surprise","Sleep","Empty"})
        self.assertEqual(set(refs["Motions"]),{"Idle","Turn","Flight","Quota","Wave","Pat"})
        for group,clips in refs["Motions"].items():
            motion=json.loads((folder/clips[0]["File"]).read_text())
            self.assertEqual(len(motion["Curves"]),motion["Meta"]["CurveCount"])
            self.assertTrue(all(item["Id"] in params for item in motion["Curves"]))
        for record in refs["Expressions"]:
            expr=json.loads((folder/record["File"]).read_text())
            self.assertTrue(all(item["Id"] in params for item in expr["Parameters"]))
        physics=json.loads((folder/refs["Physics"]).read_text())
        self.assertEqual(physics["Meta"]["PhysicsSettingCount"],9)
        for chain in physics["PhysicsSettings"]:
            for link in chain["Output"]:
                self.assertIn(link["Destination"]["Id"],params)


@unittest.skipUnless(LIBRARY.is_file(),"requires scripts/build_renderer.py")
class NativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=QApplication.instance() or QApplication([])

    def test_art_mesh_regions_facial_switch_and_scale(self):
        m=LiveModel()
        self.assertEqual(m.dim,1024)
        for a in (0,45,90,135,180):
            vals={"ParamTurn":a}
            im=m.render(vals,320)
            h=im.height()
            zones={m.hit(x/320,y/h) for y in range(0,h,3) for x in range(0,320,3)}
            self.assertIn("flick",zones)
            self.assertIn("horn",zones)
            self.assertIn("body",zones)
            self.assertIn("head",zones)
            if a in (0,90,180):
                self.assertIn("tail",zones)
                self.assertIn("wing",zones)
            if a<100:
                self.assertIn("boop",zones)
            else:
                self.assertNotIn("boop",zones)
            self.assertIsNone(m.hit(0,0))
            self.assertEqual(m.render(vals,320).cacheKey(),im.cacheKey())
        m.render({"ParamDepleted":1},320)
        self.assertGreater(m.sample("ArtMouthDrops")[2],.95)
        self.assertLess(m.sample("ArtEyeL")[2],.05)
        self.assertLess(m.pin("left").x(),m.pin("right").x())
        m.render({},744)
        self.assertEqual(m.dim,2048)
        m.render({},621)
        self.assertEqual(m.dim,2048)
        m.render({},332)
        self.assertEqual(m.dim,1024)
        m.close()
        with self.assertRaises(RuntimeError):
            m.render({},332)

    def test_mouth_moves_with_profile_and_boot_does_not_trigger_head_pat(self):
        m=LiveModel()
        self.addCleanup(m.close)
        m.render({"ParamShine":1},320)
        for eye in ("ArtEyeLightR","ArtEyeLightL"):
            self.assertGreater(m.sample(eye)[2],.95)
        for boot in ("ArtBootFlowerL","ArtBootFlowerR"):
            i=m.regions[:].index(m.ids.index(boot)+1)
            self.assertEqual(m.hit((i%320+.5)/320, (i//320+.5)/m.frame.height()),"body")
        for turn,mouth in ((0,"ArtMouthDrops"),(90,"ArtMouthProfile")):
            def low(dab):
                m.render({"ParamDepleted":1,"ParamTurn":turn,"ParamDab":dab},320)
                self.assertGreater(m.sample(mouth)[2],.95)
                return min(m.sample(mouth,i)[1] for i in range(m.sample(mouth)[3]))
            self.assertLess(low(0)+.04,low(1))
        m.render({"ParamDepleted":1,"ParamTurn":180},320)
        for mouth in ("ArtMouthDrops","ArtMouthProfile"):
            self.assertLess(m.sample(mouth)[2],.05)

    def test_all_actions_and_legacy_switch(self):
        r=Rig(2,"live2d")
        self.assertIsNotNone(r.live)
        self.assertIsNone(r._surface)
        im=QImage(STAGE_W, STAGE_H, FORMAT)
        for n,pose in enumerate(SHOWCASE+QUOTA_SHOW):
            im.fill(Qt.transparent)
            p=QPainter(im)
            try:
                r.paint(p,pose,10+n,snap_age=1.12)
            finally:
                p.end()
            self.assertIn("live2d",r.last_frame)
            self.assertIsNotNone(r.hit(QPointF(160,102)),pose)
            self.assertEqual(im.pixelColor(0,0).alpha(),0)
        old=r.live
        r.skin="longlong"
        self.assertIsNone(old.instance)
        self.assertIsNone(r.live)
        self.assertIsNotNone(r.surface.lib)
        r.skin="live2d"
        self.assertIsNotNone(r.live)
        self.assertIsNone(r._surface)

    def test_shift_drag_releases_without_moving_pet_and_hide_suspends(self):
        w=PetWindow(settings(),FirstFlight(),object())
        try:
            QThreadPool.globalInstance().waitForDone()
            self.app.processEvents()
            w.show_pet()
            w.timer.stop()
            w.refresh_timer.stop()
            w.frame_time=w.clock()
            w.mind.dismiss(w.frame_time)
            w.repaint()
            self.app.processEvents()
            anchor=QPoint(w.anchor)
            pt=((w.box.origin+QPointF(160,90))*w.scale).toPoint()
            self.assertTrue(w.hit(pt))
            QTest.mousePress(w,Qt.LeftButton,Qt.ShiftModifier,pt)
            self.assertIsNotNone(w.scrub)
            dest=pt-QPoint(round(99*w.scale),0)
            QTest.mouseMove(w,dest)
            self.assertGreater(w.rig.manual,90.)
            for i in range(22):
                w.frame_time+=.025
                w.repaint()
                self.app.processEvents()
            self.assertGreater(w.rig.performer.turn,60.)
            QTest.mouseRelease(w,Qt.LeftButton,Qt.ShiftModifier,dest)
            self.assertEqual(w.anchor,anchor)
            self.assertIsNone(w.scrub)
            self.assertIsNotNone(w.rig.manual)
            w.frame_time+=.6
            w.tick()
            self.assertIsNone(w.rig.manual)
            w.hide()
            self.assertTrue(w.paused)
            self.assertFalse(w.timer.isActive())
            self.assertFalse(w.refresh_timer.isActive())
            w.show_pet()
            self.assertTrue(w.timer.isActive())
            self.assertTrue(w.refresh_timer.isActive())
        finally:
            w.quitting=True
            w.tray.hide()
            w.close()
            QThreadPool.globalInstance().waitForDone()
            self.app.processEvents()
            w.deleteLater()
