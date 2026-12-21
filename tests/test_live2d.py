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
from dragon_companion.performance import Performer, advance_angle, nearest
from dragon_companion.preferences import read_prefs
from dragon_companion.preview import FirstFlight, settings
from dragon_companion.rig import Rig, STAGE_W, STAGE_H
from dragon_companion.surface import LIBRARY, FORMAT
from dragon_companion.ui import PetWindow, SHOWCASE, QUOTA_SHOW


class MotionTests(unittest.TestCase):
    def test_lap_can_interrupt_greeting_but_not_work_alerts(self):
        mind = Mind(settings(), 100)
        mind.play("wave", 100, "morning", priority=1, seconds=5.5)
        self.assertIsNone(mind.spin_reaction(346, 103))
        self.assertEqual(mind.spin_reaction(360, 103), "lap")
        self.assertEqual(mind.spin_reaction(720, 104), "spinout")
        mind.play("ask", 104, priority=2)
        self.assertIsNone(mind.spin_reaction(720, 105))
        mind.play("done", 105, priority=2)
        self.assertIsNone(mind.spin_reaction(360, 109))
        mind.queue.clear()
        self.assertEqual(mind.spin_reaction(360, 109), "lap")
        mind.focus_until = 180
        self.assertIsNone(mind.spin_reaction(720, 110))
        mind.manual_nap = True
        self.assertIsNone(mind.spin_reaction(720, 200))

    def test_whole_turn_each_frame_rate_and_pose(self):
        for fps in (18,30,60):
            for pose in ("turn","drool_turn","reverse","drool_reverse"):
                driver = Performer()
                track = []
                trace = []
                for i in range(int(fps*5.3)+1):
                    t = i/fps
                    q = goal(pose,t,t,(0.,0.))
                    v = driver.drive(q,pose,t,t,0.,0.,False)
                    self.assertTrue(0<=v["ParamTurn"]<=360)
                    self.assertAlmostEqual(v["ParamTurn"]%360,driver.turn%360)
                    track.append(driver.turn*(-1 if pose.endswith("reverse") else 1))
                    trace.append(v)
                    self.assertEqual(v["ParamDepleted"],float(pose.startswith("drool")))
                self.assertAlmostEqual(track[-1],360,delta=.1)
                self.assertTrue(all(u<=v+.005 for u,v in zip(track,track[1:])))
                self.assertGreater(sum(267<a<273 for a in track),1)
                self.assertLess(max(abs(a-b) for a,b in zip(track,track[1:])),194/fps)
                self.assertGreater(sum(87<a<93 for a in track), 1)
                for channel in ("HairBack","HairTip","HairFront","Ahoge","WingL","WingR",
                                "TailRoot","TailTip","SkirtL","SkirtR","Tassel"):
                    values = [item["Param"+channel] for item in trace]
                    self.assertGreater(max(values)-min(values),.055,channel)
                self.assertNotEqual(trace[fps]["ParamTailRoot"], trace[fps]["ParamTailTip"])

    def test_manual_rotation_unwrapped_and_short_return(self):
        self.assertEqual(nearest(359,2),362)
        self.assertEqual(nearest(-365,0),-360)
        self.assertEqual(nearest(720,358),718)
        p=Performer()
        q=goal("idle",0,0,(0,0))
        elapsed=0.
        for dest in (-375,380,765):
            for _ in range(184):
                prior=p.turn
                p.drive(q,"idle",elapsed,0,0,0,False,manual=dest)
                elapsed+=1/30
                if elapsed>.04:
                    self.assertLessEqual(abs(p.turn-prior),193/30+.0001)
            self.assertAlmostEqual(p.turn,dest,delta=.1)
        for _ in range(32):
            p.drive(q,"idle",elapsed,0,0,0,False)
            elapsed+=1/30
        self.assertAlmostEqual(p.turn,720,delta=.1)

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
        self.assertEqual(set(refs["Motions"]),{"Idle","Turn","Reverse","Flight","Quota","Wave","Pat"})
        for group,clips in refs["Motions"].items():
            motion=json.loads((folder/clips[0]["File"]).read_text())
            self.assertEqual(len(motion["Curves"]),motion["Meta"]["CurveCount"])
            self.assertTrue(all(item["Id"] in params for item in motion["Curves"]))
            if group in ("Turn","Reverse","Quota"):
                seg=next(m["Segments"] for m in motion["Curves"] if m["Id"]=="ParamTurn")[1::3]
                self.assertEqual((seg[0],seg[-1]), (360,0) if group=="Reverse" else (0,360))
                self.assertLess(max(abs(a-b) for a,b in zip(seg,seg[1:])),6.5)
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
        for a in (0,45,90,135,180,225,270,315,360):
            vals={"ParamTurn":a}
            im=m.render(vals,320)
            h=im.height()
            zones={m.hit(x/320,y/h) for y in range(0,h,3) for x in range(0,320,3)}
            self.assertIn("flick",zones)
            self.assertIn("horn",zones)
            self.assertIn("body",zones)
            self.assertIn("head",zones)
            if a in (0,90,180,270,360):
                self.assertIn("tail",zones)
                self.assertIn("wing",zones)
            if min(a,360-a)<100:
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

    def test_continuous_seam_shoulders_ornament_and_eyes(self):
        m=LiveModel()
        self.addCleanup(m.close)
        raised=dict(ParamArmL=.87,ParamElbowL=.68,ParamArmR=-.73,ParamElbowR=.4,
                    ParamAngleZ=7,ParamBodyAngleZ=-3,ParamHairL=.63,ParamTassel=-.51)
        front=m.render(raised,320).copy()
        for heading in (360,-360,720):
            self.assertEqual(front,m.render(dict(raised,ParamTurn=heading),320))
        for heading in range(361):
            m.update(dict(raised,ParamTurn=heading))
            for side in "LR":
                arm=m.sample(*m.pins["Arm"+side])
                joint=m.sample(*m.pins["Socket"+side])
                self.assertAlmostEqual(arm[0],joint[0],delta=.000002)
                self.assertAlmostEqual(arm[1],joint[1],delta=.000002)
        for heading,eyes,pin in ((90,(1,0),1),(180,(0,0),1),(270,(0,1),0),(-90,(0,1),0)):
            m.update({"ParamTurn":heading})
            self.assertEqual(tuple(m.sample("ArtEye"+s)[2] for s in "LR"),eyes)
            self.assertEqual(m.sample("ArtFlower")[2],pin)
            self.assertEqual(m.sample("ArtRibbon")[2],pin)

    def test_turn_material_tracks_and_hem_handedness(self):
        m = LiveModel()
        self.addCleanup(m.close)
        names = "fringe partL partR rearL rearR collar placket hipL hipR trainL trainR".split()
        def at(a, **params):
            m.update(dict(params, ParamTurn=a))
            return {n: m.sample(*m.pins[n])[0]*640 for n in names}
        series = [at(a) for a in range(361)]
        for first in (123, 216):
            for name in ("partL", "partR", "rearL", "rearR"):
                # Both sides of the parting travel around the crown. Sliding
                # only the entire head would not pass the placket tests.
                for a in range(first, first + 19):
                    self.assertGreater(series[a][name]-series[a+1][name], .65, (a,name))
        for direction in (1, -1):
            for a in range(24, 108):
                delta = series[direction*a]["fringe"]-series[direction*(a+1)]["fringe"]
                self.assertGreater(delta*direction, .3, a)
            for name in ("collar", "placket"):
                self.assertGreater(-direction*series[direction*60][name], 94)
            self.assertGreater(-direction*(series[direction*60]["placket"] -
                                           series[direction*60]["collar"]), 23)
        for heading, visible in ((90, "L"), (270, "R")):
            m.update({"ParamTurn":heading})
            self.assertGreater(m.sample("ArtDressSide")[2], .99)
            self.assertLess(m.sample("ArtDress")[2], .01)
            for side in "LR":
                self.assertAlmostEqual(m.sample("ArtWaist"+side)[2], float(side==visible))
        for key in ("hip", "train"):
            deltas = [p[key+"L"] - p[key+"R"] for p in series]
            crossings = [a for a in range(360) if (deltas[a]>0)!=(deltas[a+1]>0)]
            self.assertEqual(len(crossings), 2)
            for a, expected in zip(crossings, (90,270)):
                self.assertLess(abs(a-expected), 7)
            for n in (key+"L", key+"R"):
                self.assertLess(max(abs(x[n]-y[n]) for x,y in zip(series,series[1:])), 7.)
        for heading in (0,45,90,135,180,225,270,315):
            for side, other in (("L","R"),("R","L")):
                bent = at(heading, **{"ParamSkirt"+side:.85})
                self.assertGreater(bent["train"+side]-series[heading]["train"+side], 19)
                self.assertAlmostEqual(bent["train"+other], series[heading]["train"+other], places=3)

    def test_mouth_moves_with_profile_and_boot_does_not_trigger_head_pat(self):
        m=LiveModel()
        self.addCleanup(m.close)
        m.render({"ParamShine":1},320)
        for eye in ("ArtEyeLightR","ArtEyeLightL"):
            self.assertGreater(m.sample(eye)[2],.95)
        for boot in ("ArtBootFlowerL","ArtBootFlowerR"):
            i=m.regions[:].index(m.ids.index(boot)+1)
            self.assertEqual(m.hit((i%320+.5)/320, (i//320+.5)/m.frame.height()),"body")
        for turn,mouth in ((0,"ArtMouthDrops"),(90,"ArtMouthProfile"),(270,"ArtMouthProfile")):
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

    def test_two_laps_during_greeting_and_rear_pat(self):
        w = PetWindow(settings(), FirstFlight(), object())
        try:
            QThreadPool.globalInstance().waitForDone()
            self.app.processEvents()
            w.show_pet()
            w.timer.stop()
            w.refresh_timer.stop()
            w.frame_time = w.clock()

            def frames(count):
                for _ in range(count):
                    w.frame_time += .025
                    w.tick()
                    w.repaint()
                    self.app.processEvents()

            def head():
                return ((w.box.origin + QPointF(160, 90))*w.scale).toPoint()

            frames(2)
            anchor = QPoint(w.anchor)
            start = w.rig.performer.turn
            pt = head()
            QTest.mousePress(w, Qt.LeftButton, Qt.ShiftModifier, pt)
            dest = pt + QPoint(round(630*w.scale), 0)
            QTest.mouseMove(w, dest)
            QTest.mouseRelease(w, Qt.LeftButton, Qt.ShiftModifier, dest)
            w.mind.play("wave", w.clock(), "morning", priority=1, seconds=5.5)
            frames(184)
            self.assertEqual(w.mind.action.kind, "spinout")
            self.assertLess(w.rig.performer.turn - start, -710)
            self.assertIsNone(w.rig.manual)
            self.assertEqual(w.anchor, anchor)
            w.act("back")
            frames(90)
            self.assertAlmostEqual(w.rig.performer.turn % 360, 180, delta=1)
            QTest.mouseClick(w, Qt.LeftButton, Qt.NoModifier, head())
            frames(60)
            self.assertEqual(w.mind.action.kind, "rear_pat")
            self.assertEqual(w.current_state(), "wink")
        finally:
            w.quitting = True
            w.tray.hide()
            w.close()
            QThreadPool.globalInstance().waitForDone()
            self.app.processEvents()
            w.deleteLater()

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
            # Start from the current interpolated heading, then go the
            # opposite way through the seam. Only an actual lap earns a cue.
            start=w.rig.performer.turn
            QTest.mousePress(w,Qt.LeftButton,Qt.ShiftModifier,pt)
            dest=pt+QPoint(round(320*w.scale),0)
            QTest.mouseMove(w,dest)
            self.assertLess(w.rig.manual-start,-360)
            QTest.mouseRelease(w,Qt.LeftButton,Qt.ShiftModifier,dest)
            for i in range(120):
                w.frame_time+=.025
                w.repaint()
                self.app.processEvents()
                w.tick()
                if w.rig.manual is None:
                    break
            self.assertLess(w.rig.performer.turn-start,-356)
            self.assertEqual(w.mind.action.kind,"lap")
            self.assertEqual(w.anchor,anchor)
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
