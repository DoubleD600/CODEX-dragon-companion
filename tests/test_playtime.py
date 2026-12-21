"""Character, clock, edge and prop checks with simulated time and input."""
import math
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from PySide6.QtCore import QPoint, QPointF, QRect, QThreadPool, Qt
from PySide6.QtGui import QPainter, QImage
from PySide6.QtWidgets import QApplication

from dragon_companion import breaks, playtime
from dragon_companion.config import Settings
from dragon_companion.desktop import DesktopAdapter
from dragon_companion.layout import arrange
from dragon_companion.ledge import BOTTOM, Perch, side_for, draw_grip
from dragon_companion.mind import Mind
from dragon_companion.preview import FirstFlight, settings
from dragon_companion.preferences import read_prefs, save_prefs
from dragon_companion.rig import Rig
from dragon_companion.ui import PetWindow


class BreakTests(unittest.TestCase):
    def test_defer_gap_snooze_and_disable(self):
        b=breaks.Breaks(0,{"water_minutes":1, "move_minutes":1})
        self.assertIsNone(b.tick(60,0,True))
        self.assertEqual(b.tick(70,0,False),"water")
        b.reset("water",True)
        self.assertIsNone(b.tick(90,0,False))
        self.assertEqual(b.tick(100,0,False),"move")
        b.configure("move",0)
        for t in range(130,670,30):
            self.assertIsNone(b.tick(t,0,False))
        self.assertEqual(b.tick(670,0,False),"water")
        b.configure("water",0)
        self.assertIsNone(b.tick(840,0,False))
        for n in (-1,241,True,"30"):
            with self.assertRaises(ValueError):
                b.configure("water",n)

    def test_idle_suspend_and_hide_do_not_accumulate_a_backlog(self):
        b=breaks.Breaks(0,{"water_minutes":2,"move_minutes":2})
        b.tick(80,0,False)
        self.assertIsNone(b.tick(90,61,False))
        self.assertEqual(b.left["water"],40)
        self.assertIsNone(b.tick(100,190,False))
        self.assertEqual(b.left["move"],120)
        self.assertIsNone(b.tick(8600,None,False))
        b.resume(20000)
        self.assertIsNone(b.tick(20010,0,False))
        self.assertEqual(b.tick(20040,0,False),"water")
        self.assertEqual(b.left["move"],80)
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/"prefs.json"
            save_prefs(path,dict(b.save(),dock_hint="bottom",unknown=True))
            self.assertEqual(read_prefs(path), dict(b.save(),dock_hint="bottom"))

    def test_disabled_and_invalid_settings(self):
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/"prefs.json"
            save_prefs(path,dict(water_minutes=False,move_minutes=360, dock_hint="wrong"))
            self.assertFalse(read_prefs(path))
            self.assertEqual(breaks.Breaks(0,read_prefs(path)).minutes,breaks.DEFAULTS)

    def test_elapsed_time_only(self):
        with patch("dragon_companion.breaks._reader",return_value=lambda:315.5):
            self.assertEqual(breaks.idle_seconds(),315.5)
        with patch("dragon_companion.breaks._reader",side_effect=OSError):
            self.assertIsNone(breaks.idle_seconds())


class SceneTests(unittest.TestCase):
    def test_edges_at_fractional_scales_and_secondary_monitor(self):
        screen=QRect(-1900,-80,1920,1024)
        for scale in (.7,1,1.5,1.8):
            for corner, side in ((screen.bottomLeft(),-1),(screen.bottomRight(),1)):
                box=arrange(screen,corner,scale,False,False,False)
                self.assertTrue(box.bottom)
                self.assertEqual(side_for(box,"bottom"),BOTTOM)
                self.assertEqual(side_for(box,"side"),side)
                self.assertTrue(screen.contains(box.bounds))
            center=arrange(screen,QPoint(-890,1040),scale,False,False,False)
            self.assertEqual(side_for(center,"side"),BOTTOM)
            self.assertFalse(arrange(screen,screen.center(),scale,False,False,False).bottom)
        per=Perch()
        per.advance(BOTTOM,0,1)
        self.assertEqual(per.pose,"ledge_hold")
        per.advance(BOTTOM,6,1)
        self.assertEqual(per.pose,"ledge_up")
        self.assertLess(per.y,60)
        per.advance(BOTTOM,12,1)
        self.assertEqual(per.pose,"ledge_sleep")
        per.advance(0,12.6,.6)
        self.assertEqual((per.x,per.y,per.pose),(0,0,""))

    def test_grumpiness_is_not_a_permanent_lock(self):
        m=Mind(Settings(),0,seed=1)
        for i in range(3):
            m.touch("boop",i*.38)
        self.assertEqual(m.action.kind,"combo")
        m.touch("horn",1.04)
        self.assertEqual(m.action.kind,"huff")
        m.touch("wing",1.42)
        m.touch("tail",1.74)
        self.assertEqual(m.action.kind,"hot")
        self.assertEqual(m.pose(8),"sulk")
        m.touch("cool",9)
        self.assertEqual(m.action.pose,"cool")
        self.assertLess(m.mad,9)
        m.touch("tease",22)
        m.touch("tease",23)
        self.assertEqual(m.action.pose,"hot")
        m.touch("head",24)
        self.assertEqual(m.action.pose,"forgive")
        m.touch("tease",25)
        m.touch("tease",26)
        self.assertEqual(m.pose(49),"idle")

    def test_idle_game_resolution_and_protection(self):
        m=Mind(Settings(),0,seed=1)
        for start, age, result in ((1,.7,"sock"),(7,2.4,"catch"),(12,6.2,"catch")):
            m.touch("angling",start)
            m.touch("reel",start+age)
            self.assertEqual(m.action.pose,result)
        for game,reply,outcome in (("airmail","retrieve","mail"),("soap","burst","pop")):
            m.touch(game,20)
            self.assertEqual(m.action.reply,reply)
            m.touch(reply,21)
            self.assertEqual(m.action.pose,outcome)
        m.reduced=True
        m.touch("angling",25)
        m.touch("reel",26)
        self.assertEqual(m.action.pose,"catch")
        m.caught(27,"ledge_sleep")
        self.assertEqual(m.action.pose,"catch")
        m.caught(40,"ledge_sleep")
        self.assertEqual(m.action.kind,"caught_nap")
        m.caught(45,"ledge_hold")
        self.assertEqual(m.action.kind,"caught_nap")

    def test_paper_plane_tangent_and_stage_margins(self):
        points=[playtime.flight(i/100) for i in range(700)]
        for (x,y,a),(nx,ny,b) in zip(points,points[1:]):
            self.assertLess(abs(x),131)
            self.assertTrue(18<y<229)
            self.assertLess(math.hypot(nx-x,ny-y),3)
            self.assertLess(abs((a-b+180)%360-180),8)


class RenderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=QApplication.instance() or QApplication([])

    def test_props_receive_hits_after_scaling_and_movement(self):
        image=QImage(600,550,QImage.Format_ARGB32_Premultiplied)
        for skin in ("live2d","longlong","classic","crosspet"):
            r=Rig(4,skin)
            for pose,event in (("angling","reel"),("soap","burst"),("airmail","retrieve")):
                image.fill(Qt.transparent)
                p=QPainter(image)
                try:
                    p.translate(51,40)
                    p.scale(1.5,1.5)
                    r.paint(p,pose,2.4,snap_age=2.4)
                finally:
                    p.end()
                self.assertTrue(r.hit_games)
                for inverse,x,y,_,code in r.hit_games:
                    pos=inverse.inverted()[0].map(QPointF(x,y))
                    self.assertEqual(code,event)
                    self.assertEqual(r.hit(pos),event)
                    self.assertGreater(image.pixelColor(pos.toPoint()).alpha(),10)
            p=QPainter(image)
            r.paint(p,"idle",5.)
            p.end()
            self.assertFalse(r.hit_games)

    def test_all_new_scenes_render(self):
        image=QImage(320,264,QImage.Format_ARGB32_Premultiplied)
        r=Rig(32,"live2d")
        for pose in playtime.EXTRA:
            image.fill(Qt.transparent)
            p=QPainter(image)
            try:
                per=Perch()
                if pose in playtime.LEDGE:
                    per.advance(BOTTOM,0,1)
                p.save()
                p.translate(per.x,per.y)
                r.paint(p,pose,2.,snap_age=2.)
                p.restore()
                draw_grip(p,per)
            finally:
                p.end()
            self.assertGreater(image.pixelColor(160,137).alpha(),0,pose)

    def test_timer_buttons_pause_and_resume(self):
        options=settings()
        w=PetWindow(options,FirstFlight(),DesktopAdapter(options))
        try:
            w.show_pet()
            self.assertFalse(w.break_timer.isActive())
            w.preview=False
            w.set_break("water",1)
            w.set_break("move",0)
            self.assertTrue(w.break_timer.isActive())
            w.remind("water",sample=True)
            w.ensure_geometry()
            w.grab()
            replies=[a[2][0] for a in w.actions if a[1]=="reply"]
            self.assertEqual(replies,["tended","snooze"])
            w.handle("reply",("snooze","water"))
            self.assertEqual(w.breaks.left["water"],600)
            w.hide()
            self.assertFalse(w.break_timer.isActive())
            w.show_pet()
            self.assertTrue(w.break_timer.isActive())
            w.set_break("water",0)
            self.assertFalse(w.break_timer.isActive())
        finally:
            w.quitting=True
            w.tray.hide()
            w.close()
            QThreadPool.globalInstance().waitForDone()
            self.app.processEvents()
            w.deleteLater()
