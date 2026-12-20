"""Exercise production widgets through Qt mouse events on an offscreen display."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtCore import QPoint, QPointF, QRect, QEvent, QThreadPool, Qt
from PySide6.QtGui import QMouseEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from dragon_companion.config import Settings
from dragon_companion.layout import arrange
from dragon_companion.mind import Mind
from dragon_companion.models import Snapshot, Task
from dragon_companion.preferences import read_prefs
from dragon_companion.skins import COSTUMES
from dragon_companion.surface import Surface
from dragon_companion.ui import PetWindow, SHOWCASE, QUOTA_SHOW


class Demo:
    def __init__(self):
        self.last = None
        self.choice = None

    def set_focus(self, scope, key):
        self.choice = scope, key

    def open_task(self, key):
        self.last = key

    def snapshot(self):
        return Snapshot([Task(str(i),"私密示例"+str(i),"ready",project="测试",project_key=str(i % 2))
                         for i in range(7)])


class PetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.data = Demo()
        self.file = Path(d.name) / "companion.json"
        # Keep the entire 2.0 gesture and artwork suite on the original rig.
        self.w = w = PetWindow(Settings(skin="longlong"),self.data,self.data,self.file)
        w.timer.stop()
        w.refresh_timer.stop()
        QThreadPool.globalInstance().waitForDone()
        self.app.processEvents()
        w.mind = Mind(w.settings,100,seed=2)
        w.frame_time = w.prev_tick = 100
        w.mind.had_greeting = True
        w.mind.ingest(self.data.snapshot(),100,5000)
        w.anchor = self.app.primaryScreen().availableGeometry().center()
        w.show_pet()
        self.paint()

    def tearDown(self):
        self.w.quitting = True
        self.w.tray.hide()
        self.w.close()
        QThreadPool.globalInstance().waitForDone()
        self.app.processEvents()
        self.w.deleteLater()

    def paint(self, delta=.05):
        self.w.frame_time += delta
        self.w.ensure_geometry()
        self.w.repaint()
        self.app.processEvents()

    def click(self, point):
        QTest.mouseClick(self.w,Qt.MouseButton.LeftButton,Qt.KeyboardModifier.NoModifier,point)
        self.paint()

    def command(self, name):
        w = self.w
        pt = next(r.center() for r,cmd,_,_ in w.actions if cmd == name)
        pos = (pt*w.scale).toPoint()
        self.assertEqual(w.target(pos)[1],name)
        self.click(pos)

    def region(self, zone):
        w = self.w
        for y in range(12,245,2):
            for x in range(28,270,2):
                pt = ((w.box.origin + QPointF(x,y))*w.scale).toPoint()
                if w.hit(pt) == zone:
                    return pt
        self.fail("Missing click region " + zone)

    def test_hit_testing_on_real_views_and_resized_controls(self):
        w = self.w
        self.assertEqual(w.rig.skin,"longlong")
        for zoom,zone in zip((1,.7,1.8,1.1,.85,1.4,1.2),("head","horn","flick","boop","wing","tail","body")):
            w.mind.dismiss(w.frame_time)
            w.resize_pet(zoom)
            self.paint(.5)
            self.assertIsNone(w.hit(QPoint(0,0)))
            self.click(self.region(zone))
            self.assertEqual(w.mind.last_zone,zone)
        self.assertAlmostEqual(read_prefs(self.file)["scale"],1.2)

    def test_treat_and_cloud_replies(self):
        w = self.w
        w.hovered = True
        self.paint()
        self.command("feed")
        self.assertEqual(w.current_state(),"snack")
        self.command("reply")
        self.assertEqual(w.current_state(),"share")
        self.paint(.8)
        self.click(self.region("cloud"))
        self.assertEqual(w.current_state(),"cloud")
        self.command("reply")
        self.assertEqual(w.current_state(),"rain")
        self.command("dismiss")
        self.assertFalse(w.speaking())

    def test_long_press_move_and_reconciliation(self):
        w = self.w
        left = Qt.MouseButton.LeftButton
        none = Qt.KeyboardModifier.NoModifier
        pt = self.region("head")
        QTest.mousePress(w,left,none,pt)
        w.frame_time += .72
        w.tick()
        QTest.mouseRelease(w,left,none,pt)
        self.assertEqual(w.mind.action.kind,"pet")
        self.paint()
        pt = self.region("head")
        QTest.mousePress(w,left,none,pt)
        origin = QPointF(w.press_point)
        for x in (58,-42,64,-48,65,0):
            w.frame_time += .10
            pos = origin + QPointF(x,0)
            event = QMouseEvent(QEvent.Type.MouseMove,w.mapFromGlobal(pos),pos,
                                Qt.MouseButton.NoButton,left,none)
            self.app.sendEvent(w,event)
        self.assertEqual(w.current_state(),"lift")
        QTest.mouseRelease(w,left,none,pt)
        self.assertEqual(w.current_state(),"dizzy")
        self.paint(.6)
        self.click(self.region("head"))
        self.assertEqual(w.current_state(),"forgive")

    def test_panel_paging_bookmark_and_deep_link(self):
        w = self.w
        w.hovered = True
        self.paint()
        self.command("panel")
        self.assertTrue(w.expanded)
        self.command("page")
        self.assertEqual(w.page,1)
        self.command("open")
        self.assertEqual(self.data.last,"4")
        self.command("pin")
        w.focus_menu.actions()[1].trigger()
        w.focus_menu.hide()
        self.paint()
        self.assertEqual(self.data.choice,("project","0"))
        self.assertEqual(len(w.mind.tasks),4)
        self.assertEqual(read_prefs(self.file)["scope"],"project")
        self.assertNotIn("私密",self.file.read_text(encoding="utf-8"))
        self.command("pin")
        w.focus_menu.actions()[0].trigger()
        w.focus_menu.hide()
        self.paint()
        self.assertEqual(len(w.mind.tasks),1)
        self.assertEqual(w.mind.action.kind,"focus")
        self.command("timer")
        self.assertGreater(w.mind.focus_until,w.clock())
        self.command("timer")
        self.assertFalse(w.mind.focus_until)

    def test_front_profile_back_and_preview_exit(self):
        w = self.w
        w.act("turn")
        self.paint()
        for dt,expect in ((.05,"front"),(.63,"profile"),(1.25,"back"),(1.65,"profile"),(.59,"front")):
            self.paint(dt)
            self.assertEqual(w.rig.last_frame,expect)
        w.toggle_showcase()
        self.paint()
        for expected in SHOWCASE:
            self.assertEqual(w.current_state(),expected)
            self.command("reply")
        self.assertFalse(w.theater)

    def test_other_wardrobes(self):
        w = self.w
        for key in COSTUMES:
            w.set_skin("crosspet",key)
            self.paint(.4)
            self.assertEqual(w.rig.last_frame,"fest_"+key)
        w.set_skin("classic")
        self.paint()
        self.assertTrue(w.rig.last_frame.endswith(".png"))
        w.set_skin("longlong")
        self.paint()
        self.assertEqual(w.rig.last_frame,"front")

    def test_depleted_stage_preview_and_recovery_restore_skin(self):
        w = self.w
        w.set_skin("crosspet","spring")
        self.paint()
        w.mind.dismiss(w.clock())
        w.quota_preview()
        self.paint()
        for pose in QUOTA_SHOW:
            self.assertEqual(w.current_state(),pose)
            if pose == "drool_turn":
                for dt,frm in ((.56,"profile"),(1,"back"),(2.7,"front")):
                    self.paint(dt)
                    self.assertEqual(w.rig.last_frame, "depleted-"+frm)
            self.command("reply")
        self.assertFalse(w.theater)
        self.assertFalse(w.mind.quota.empty)
        self.assertEqual(w.rig.last_frame, "fest_spring")
        w.receive_snapshot(Snapshot(rate_limits={"primary":{"used_percent":100}}))
        self.paint()
        self.assertEqual(w.rig.last_frame,"depleted-front")
        self.click(self.region("boop"))
        self.assertEqual(w.current_state(),"wipe")
        self.command("reply")
        self.assertEqual(w.current_state(),"bowl")
        self.command("reply")
        self.assertEqual(w.mind.action.kind,"quota")
        self.command("reply")
        self.assertTrue(w.expanded)
        w.receive_snapshot(Snapshot(rate_limits={"primary":{"used_percent":0}}))
        self.paint(7)
        self.assertEqual(w.rig.last_frame,"fest_spring")

    def test_fallback_keeps_white_hair_and_transparent_edges(self):
        with patch("dragon_companion.surface.library",return_value=None):
            for texture in Surface().textures.values():
                self.assertEqual(texture.pixelColor(0,0).alpha(),0)
                self.assertGreater(texture.pixelColor(500,500).alpha(),240)

    def test_panel_bubble_and_bar_fit_screen_corners(self):
        for area in (QRect(0,0,800,550), QRect(-1920,-172,1920,1080), QRect(0,0,1280,646)):
            for pt in (area.topLeft(),area.topRight(),area.bottomLeft(),area.bottomRight(),area.center()):
                for zoom in (.7,1,1.8):
                    box = arrange(area,pt,zoom,True,True,True)
                    self.assertTrue(area.contains(box.bounds), (area,pt,zoom,box))
                    self.assertFalse(box.bar.intersects(box.bubble))
                    self.assertFalse(box.stage.intersects(box.panel))
