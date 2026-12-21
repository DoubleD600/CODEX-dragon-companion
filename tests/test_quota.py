import unittest

from dragon_companion.config import Settings
from dragon_companion.mind import Mind
from dragon_companion.models import Snapshot, Task
from dragon_companion.quota import EMPTY_POSES, Quota


def usage(primary, secondary, stamp, reset=7200, week=24000):
    limits = {}
    for key, used, period, ends in (("primary",primary,300,reset), ("secondary",secondary,10080,week)):
        if used is not None:
            limits[key] = dict(used_percent=used, window_minutes=period, resets_at=ends)
    return Snapshot([Task("work","test","running",updated_at=stamp,activity="write")],
                    limits,rate_at=stamp)


class QuotaTests(unittest.TestCase):
    def setUp(self):
        self.m = Mind(Settings(),0,seed=5)
        self.m.had_greeting = True

    def send(self, values, t):
        self.m.ingest(usage(*values,t),t,t)

    def test_not_until_the_last_fraction_and_no_repeated_notice(self):
        self.send((99.99,62),100)
        self.assertFalse(self.m.quota.empty)
        self.assertNotIn(self.m.pose(101),EMPTY_POSES)
        self.send((100,62),101)
        event = self.m.action
        self.assertEqual((event.pose,event.kind,event.reply),("drool","dry_short","wipe"))
        for now in range(102,118):
            self.send((100,62),now)
            self.m.tick(now,now)
        self.assertIs(self.m.action,event)
        self.assertFalse(self.m.queue)
        self.assertEqual(self.m.pose(117),"drool")
        self.m.tick(119,119)
        self.assertEqual(self.m.pose(119),"flop")

    def test_exhausted_at_start_and_interaction_chain(self):
        self.send((12,100),1)
        self.assertEqual(self.m.action.kind,"dry_week")
        for action,pose,button in (("boop","wipe","bowl"),("bowl","bowl","quota"),
                                   ("quota","drool","limits"),("feed","dry_feed","wipe"),
                                   ("head","empty_pat","quota"),("turn","drool_turn","wipe")):
            self.m.touch(action,2)
            self.assertEqual((self.m.pose(2),self.m.action.reply),(pose,button))
            if action=="quota":
                self.assertIn("预计",self.m.action.text)
        self.assertEqual(self.m.pose(12),"drool")

    def test_turning_replies_respect_quota(self):
        for move,normal,empty in (("lap","wing","flop"),("spinout","dizzy","flop"),
                                  ("rear_pat","wink","empty_pat"),("reverse","reverse","drool_reverse")):
            self.m.touch(move,3)
            self.assertEqual(self.m.pose(3),normal)
            self.assertTrue(self.m.action.text)
        self.send((12,100),20)
        for move,pose in (("lap","flop"),("spinout","flop"),("rear_pat","empty_pat"),("reverse","drool_reverse")):
            self.m.touch(move,21)
            self.assertEqual((self.m.pose(21),self.m.action.reply),(pose,"wipe"))
            self.assertTrue(self.m.action.text)

    def test_two_empty_windows_partial_and_out_of_order_reports(self):
        self.send((100,100),10)
        self.assertEqual(self.m.action.kind,"dry_both")
        self.send((5,None),11)
        self.assertEqual(self.m.quota.empty,("secondary",))
        self.send((5,60),9)
        self.assertTrue(self.m.quota.empty)
        self.m.ingest(Snapshot(error="offline"),12,12)
        self.assertEqual(self.m.pose(20),"drool")
        self.send((None,0),21)
        self.assertEqual((self.m.pose(22),self.m.action.kind),("proud","recharged"))
        self.assertEqual(self.m.pose(29),"write")
        self.send((6,0),30)
        self.assertFalse(self.m.queue)

    def test_deadline_without_reading_is_neither_empty_nor_refilled(self):
        self.send((100,None),7198)
        self.m.tick(7200,7200)
        self.assertFalse(self.m.quota.empty)
        self.assertIn("primary",self.m.quota.expired)
        self.assertNotEqual(self.m.action.kind,"recharged")
        self.m.ingest(usage(100,None,7198),7201,7201)
        self.assertFalse(self.m.quota.empty)
        self.m.ingest(usage(4,None,7202,reset=18000),7202,7202)
        self.assertEqual(self.m.action.kind,"recharged")
        self.assertFalse(self.m.quota.pending)
        q = Quota()
        self.assertFalse(q.update(7202,usage(100,None,7198)))
        self.assertFalse(q.empty)

    def test_refill_cancels_queued_emergency_and_quiet_has_no_dialogue(self):
        self.m.touch("head",2)
        self.send((100,60),3)
        self.assertEqual(len(self.m.queue),1)
        self.send((4,60),4)
        self.assertEqual([x.kind for x in self.m.queue],["recharged"])
        self.m.tick(8,8)
        self.assertEqual(self.m.pose(8),"proud")
        m = Mind(Settings(chatter="quiet"),0)
        m.ingest(usage(100,75,1),1,1)
        self.assertEqual(m.pose(1),"drool")
        self.assertEqual(m.action.text,"")
        m.touch("head",2)
        self.assertTrue(m.action.text)
        m.touch("nap",4)
        m.tick(10,10)
        self.assertEqual(m.pose(10),"sleep")
        m.touch("wake",11)
        self.assertEqual(m.pose(11),"drool")

    def test_window_without_timestamp(self):
        m = Mind(Settings(),0)
        m.ingest(Snapshot(rate_limits={"primary":{"used_percent":100}}),0,1000)
        self.assertEqual(m.pose(0),"drool")
        m.touch("quota",2)
        self.assertIn("还没收到",m.action.text)
        m.ingest(Snapshot(rate_limits={"primary":{"used_percent":0}}),3,1003)
        self.assertEqual(m.action.kind,"recharged")
