import unittest
from dataclasses import replace

from dragon_companion.config import Settings
from dragon_companion.mind import Mind, greeting, task_scene, running
from dragon_companion.models import Snapshot, Task


def task(uid="one", state="running", what="read", **kwargs):
    return replace(Task(uid, "样例" + uid, state, updated_at=5000, activity=what, project_key="A",
                        project="样例", turn="abc", started_at=4950, activity_at=5000), **kwargs)


class DirectorTests(unittest.TestCase):
    def setUp(self):
        self.m = Mind(Settings(), 0, 12)
        self.m.tick(0, 5000)
        self.m.dismiss(1)

    def send(self, now, *tasks):
        self.m.ingest(Snapshot(list(tasks)), now, 5000+now)

    def test_people_take_priority_and_do_not_cancel_receipts(self):
        self.send(2, task())
        self.m.touch("head",3)
        self.send(4, task(state="ready",completed_at=5004))
        self.assertEqual(self.m.pose(4),"pat")
        self.m.tick(8,5008)
        self.assertEqual(self.m.pose(8),"done")
        self.assertEqual(self.m.action.target,"one")
        self.send(9, task(state="ready",completed_at=5004))
        self.assertFalse(self.m.queue)

    def test_past_failures_do_not_take_over(self):
        old = task("old","blocked",updated_at=50)
        self.send(2,old,task())
        self.assertEqual(self.m.pose(2),"read")
        self.assertEqual(self.m.current.id,"one")
        self.assertFalse(self.m.action.text)
        self.send(5,old,task(what="test"))
        self.assertEqual(self.m.pose(5),"test")
        self.send(6,old,task(state="ready",tools=12))
        self.assertEqual(self.m.pose(6),"proud")
        self.send(28,old,task(state="ready"))
        self.assertEqual(self.m.pose(28),"idle")

    def test_calm_on_restore_and_after_provider_failure(self):
        done=task(state="ready")
        self.send(2,done)
        self.assertEqual(self.m.pose(2),"idle")
        self.m.ingest(Snapshot(error="pending"),5,5005)
        self.send(6,done)
        self.assertEqual(self.m.pose(6),"idle")
        self.assertFalse(self.m.queue)

    def test_stale_turn_and_short_lived_error(self):
        self.assertFalse(running(task(updated_at=2),5001))
        self.assertEqual(task_scene(task(what="oops"),5001),"oops")
        self.assertEqual(task_scene(task(what="oops"),5008),"think")
        self.assertEqual(task_scene(task(what="ask"),5100),"ask")
        self.assertEqual(task_scene(task(what="read"),5027),"think")

    def test_thread_and_project_focus_and_back(self):
        a,b,c=task(),task("two",what="write"),task("three",project_key="B")
        self.send(2,a,b,c)
        self.assertEqual(len(self.m.busy),3)
        self.m.focus("project","A",3,False)
        self.assertEqual({t.id for t in self.m.tasks},{"one","two"})
        self.m.focus("thread","two",4,False)
        self.send(5,a,b,c)
        self.send(6,replace(a,state="ready"),b,c)
        self.assertEqual(self.m.pose(6),"write")
        self.m.focus("auto","",7,False)
        self.assertEqual(len(self.m.tasks),3)

    def test_different_endings(self):
        for end,pose in (("stopped","tea"),("blocked","oops"),("ready","done")):
            m=Mind(Settings(),0,33)
            m.ingest(Snapshot([task()]),0,5000)
            m.ingest(Snapshot([task(state=end,hiccups=1)]),6,5006)
            self.assertEqual(m.pose(6),pose)
            if end=="ready":
                self.assertEqual(m.action.kind,"comeback")

    def test_ask_above_parallel_activities(self):
        a,b=task(), task("two",what="run",project_key="B")
        self.send(2,a,b)
        self.send(3,a,replace(b,activity="ask"))
        self.assertEqual(self.m.pose(3),"ask")
        self.assertEqual(self.m.action.target,"two")
        self.assertEqual(self.m.current,replace(b,activity="ask"))

    def test_followup_and_dragon_memory(self):
        m=self.m
        for zone,at,key in (("head",2,"pat"),("head",2.4,"pet"),("feed",4,"snack"),
                            ("share",5,"share"),("feed",6,"full"),("head",8,"crumb"),
                            ("shake",9,"dizzy"),("shake",10,"sulk"),("head",11,"forgive"),
                            ("cloud",14,"cloud"),("rain",15,"rain"),("flick",18,"flick")):
            m.touch(zone,at)
            self.assertEqual(m.action.kind,key)
        self.assertLess(m.mad,18)
        m.touch("boop",21);m.touch("boop",21.3);m.touch("boop",21.6)
        self.assertEqual(m.action.kind,"combo")

    def test_chatter_no_repeat_and_sleep(self):
        m=self.m
        self.assertEqual(len({m.pick("idle") for _ in range(4)}),4)
        m.sleep_after=30
        m.tick(32,5032)
        self.assertEqual(m.pose(32),"sleep")
        m.touch("head",33)
        self.assertEqual(m.pose(33),"wake")
        m.touch("nap",35)
        self.send(37,task())
        m.tick(41,5041)
        self.assertEqual(m.pose(41),"sleep")
        m.touch("wake",42)
        self.assertFalse(m.manual_nap)

    def test_focus_timer_and_quiet(self):
        self.m.focus_until=66
        self.send(45,task())
        self.assertFalse(self.m.action.text)
        self.m.tick(67,5067)
        self.assertEqual(self.m.action.kind,"break")
        self.assertFalse(self.m.focus_until)
        self.m.level="quiet"
        self.m.touch("wing",68)
        self.assertTrue(self.m.action.text)
        self.m.dismiss(69)
        self.send(71,task(state="ready"))
        self.assertFalse(self.m.action.text)

    def test_no_private_title_in_unprompted_bubbles(self):
        self.send(2,task(title="PRIVATE-TITLE"))
        self.send(3,task(state="ready",title="PRIVATE-TITLE"))
        self.assertNotIn("PRIVATE",self.m.action.text)
        self.m.touch("report",4)
        self.assertIn("PRIVATE",self.m.action.text)
        self.assertEqual(self.m.action.target,"one")

    def test_quotas_need_a_changed_observation(self):
        def quota(used,stamp,reset):
            self.m.ingest(Snapshot([],{"secondary":dict(used_percent=used,window_minutes=10080,resets_at=reset)},rate_at=stamp),
                          stamp,stamp)
        quota(84,1,100)
        quota(86,85,100)
        self.assertEqual(self.m.action.kind,"low")
        quota(0,155,200)
        self.assertEqual(self.m.action.kind,"refill")

    def test_clock_boundaries(self):
        self.assertEqual([greeting(h) for h in [0,6,12,16,19,23]],
                         ["night","morning","noon","afternoon","evening","night"])
