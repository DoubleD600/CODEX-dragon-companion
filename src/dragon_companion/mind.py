"""A small event director. All local, deterministic under an injected clock / seed."""
from collections import deque
from dataclasses import dataclass, replace
from datetime import datetime
from random import Random

from .lines import ACTIVITY, LINES
from .models import Snapshot
from .playtime import ANSWERS, GAMES, LENGTH, OUTCOMES, bite
from .quota import EMPTY_POSES, Quota

WORK = frozenset("think read write run test draw search delegate compact ask oops".split())
REST = ("hum", "angling", "look", "flutter", "stretch", "airmail", "tea", "wink", "bounce",
        "soap", "peek", "turn", "sneeze", "twirl", "yawn")
TEASING = ("horn", "boop", "tail", "wing", "body", "flick", "tease")
LABELS = {"manage":"管理用量", "chat":"查看对话", "reel":"收线！", "retrieve":"接住它", "burst":"戳一个", "cool":"递冰袋", "tease":"再逗她",
          "angling":"再甩一竿", "soap":"再吹一串", "airmail":"再飞一趟", "snooze": "等十分钟", "feed": "喂点心", "share": "分一半", "rain": "下场雨", "pat": "摸摸头",
          "hug": "抱一下", "again": "再说一句", "report": "到哪了", "open": "看会话",
          "tea": "喝口茶", "wake": "叫醒她", "more": "再来一下", "wipe": "擦一擦",
          "bowl": "递个碗", "quota": "几点回", "limits": "看额度", "reverse": "反着转", "turn": "再转一圈"}


def running(task, wall):
    if task.state != "running":
        return False
    return not task.updated_at or wall - task.updated_at < (3600 if task.activity == "ask" else 1200)


def task_scene(t, wall):
    if t.state != "running":
        return t.state if t.state in ACTIVITY else "idle"
    if not running(t, wall):
        return "paused"
    if t.activity_at and t.activity != "ask" and wall - t.activity_at > (6 if t.activity == "oops" else 24):
        return "think"
    return t.activity if t.activity in WORK else "think"


def slots(rate):
    return [(key, rate[key]) for key in ("primary", "secondary") if (rate or {}).get(key)]


def matches(task, scope, key):
    return scope == "auto" or (task.id if scope == "thread" else task.project_key) == key


def greeting(hour):
    return ("night" if hour < 6 or hour >= 23 else "morning" if hour < 11 else
            "noon" if hour < 14 else "afternoon" if hour < 18 else "evening")


@dataclass
class Beat:
    pose: str
    since: float
    until: float
    text: str = ""
    reply: str = ""
    priority: int = 0
    target: str = ""
    kind: str = ""
    speakable: bool = False
    generated: bool = False


class Mind:
    def __init__(self, settings, now, seed=None):
        self.rng = Random(seed)
        self.pet_name = settings.pet_name
        self.level = settings.chatter
        self.sleep_after = settings.sleep_seconds
        self.scope, self.key = "auto", ""
        self.snapshot = Snapshot()
        self.previous = {}
        self.tasks, self.busy = [], []
        self.current = None
        self.baselined = False
        self.action = Beat("idle", now, now)
        self.on_beat = None
        self.in_chat = False
        self.queue = deque(maxlen=5)
        self.last_line = {}
        self.last_talk = now - 999
        self.next_idle = now + self.rng.uniform(12, 22)
        self.last_touch = self.last_work = now
        self.last_zone, self.combo, self.rest_index = "", 0, self.rng.randrange(len(REST))
        self.asleep = self.manual_nap = False
        self.mad = self.last_snack = self.resent = -999
        self.shakes = 0
        self.pokes = deque(maxlen=8)
        self.reduced = settings.reduced_motion
        self.focus_until = 0
        self.wall = 0
        self.last_period = ""
        self.alerts = {}
        self.had_greeting = False
        self.observe_since = None
        self.reward_until = -1
        self.quota = Quota()
        self.next_leak = self.leak_index = 0
        self.perched = False
        self.last_caught = -1000.

    def pick(self, name):
        choices = LINES.get(name, LINES["idle"])
        history = self.last_line.setdefault(name, [])
        pool = [v for v in choices if v not in history]
        if not pool:
            history[:] = history[-1:] if len(choices) > 1 else []
            pool = [v for v in choices if v not in history]
        line = self.rng.choice(pool)
        history.append(line)
        return line.replace("龙龙", self.pet_name)

    def quiet(self, now):
        return self.level == "quiet" or self.focus_until > now

    def rename(self, name):
        self.pet_name = name
        # Recompose only scripted beats. Reports and task titles can contain
        # the old nickname as user text and must remain byte-for-byte intact.
        for beat in self.queue:
            if beat.speakable and beat.text:
                beat.text = self.pick(beat.kind)

    def play(self, pose, now, kind=None, *, seconds=4.2, priority=3, reply="", target="", text=None):
        kind = kind or pose
        authored = text is None
        if authored:
            text = self.pick(kind)
        beat = Beat(pose, now, now + seconds, text, reply, priority, target, kind, authored)
        if self.in_chat and priority == 2 and kind != "plan_limit":
            self.queue.append(beat)
            return
        if self.action.until > now and self.action.priority > priority:
            if priority >= 2:
                self.queue.append(beat)
            return
        if self.action.until > now and priority == 2 == self.action.priority:
            self.queue.append(beat)
            return
        self.activate(beat)
        if text:
            self.last_talk = now

    def activate(self, beat):
        self.action = beat
        if self.on_beat is not None:
            self.on_beat(beat)

    def say_if_due(self, pose, now, kind=None, reply="", target="", seconds=4.8):
        if self.in_chat or self.quiet(now) or self.action.until > now or now - self.last_talk < (21 if self.level == "lively" else 65):
            return
        self.play(pose, now, kind, priority=1, seconds=seconds, reply=reply, target=target)

    def focus(self, scope, key, now, announce=True):
        self.scope, self.key = scope, key
        self.baselined = False
        self.observe_since = None
        self.previous.clear()
        self.queue.clear()
        self.sort_tasks()
        if announce:
            self.manual_nap = self.asleep = False
            self.play("wink", now, "focus" if scope == "thread" else scope, reply="report")

    def sort_tasks(self):
        chosen = (t for t in self.snapshot.tasks if matches(t, self.scope, self.key))
        self.tasks = sorted(chosen, key=lambda t: (not running(t, self.wall),
                             task_scene(t, self.wall) != "ask", -t.updated_at))
        self.busy = [t for t in self.tasks if running(t, self.wall)]
        self.current = self.tasks[0] if self.tasks else None

    def once(self, token, now, ttl=120):
        if self.alerts.get(token, -1) > now:
            return False
        self.alerts[token] = now + ttl
        if len(self.alerts) > 150:
            self.alerts = {k: t for k, t in list(self.alerts.items())[-100:] if t > now}
        return True

    def check_quota(self, before, snapshot, now):
        if before.rate_at and snapshot.rate_at <= before.rate_at:
            return
        for key, part in slots(snapshot.rate_limits):
            if key in self.quota.expired:
                continue
            old = (before.rate_limits or {}).get(key)
            if not old or old.get("window_minutes") != part.get("window_minutes"):
                continue
            used, was = part["used_percent"], old["used_percent"]
            low = was < 85 <= used
            refill = was >= 75 and used < 12 and part.get("resets_at", 0) > old.get("resets_at", 0)
            if (low or refill) and self.once(("rate", key, low), now, 1200):
                self.say_if_due("yawn" if low else "proud", now, "low" if low else "refill")
                break

    def update_quota(self, now, wall, snapshot=None):
        change = self.quota.update(wall, snapshot)
        if not change:
            return ""
        if change in ("expired", "refill"):
            self.queue = deque((b for b in self.queue if b.pose not in EMPTY_POSES), maxlen=5)
            if self.action.pose in EMPTY_POSES and self.action.priority < 4:
                self.dismiss(now)
        if self.manual_nap:
            return change
        if change == "empty":
            self.asleep = False
            self.next_leak, self.leak_index = now + 18, 0
            self.had_greeting = True
            self.last_period = greeting(datetime.fromtimestamp(wall).hour)
            self.play("drool", now, self.quota.line_key(), priority=2, seconds=7.2,
                      reply="wipe", text="" if self.quiet(now) else None)
        elif change == "refill":
            self.last_work = now
            self.play("proud", now, "recharged", seconds=6.2, priority=2, reply="pat",
                      text="" if self.quiet(now) else None)
        return change

    def ingest(self, snapshot, now, wall):
        self.wall = wall
        if snapshot.error:
            # Keep the last good baseline through a transient lock or missing file.
            self.snapshot = replace(self.snapshot, error=snapshot.error)
            return
        before, former = self.snapshot, self.current
        self.snapshot = snapshot
        self.sort_tasks()
        quota_event = self.update_quota(now, wall, snapshot)
        if self.observe_since is None:
            self.observe_since = wall
        if self.action.kind == "ask" and self.action.target and not any(
                t.id == self.action.target and t.activity == "ask" for t in self.busy):
            self.dismiss(now)
        if self.busy:
            self.last_work = now
            if not self.manual_nap:
                self.asleep = False
        if self.baselined and not self.manual_nap and not self.quota.empty:
            delivered = []
            for t in self.tasks:
                prev = self.previous.get(t.id)
                ended = t.state in ("ready", "blocked", "stopped")
                recent = not t.completed_at or wall - t.completed_at < 90
                new_turn = bool(prev and prev.turn and t.turn and prev.turn != t.turn)
                arrived = not prev and t.completed_at and t.completed_at > self.observe_since
                if (ended and recent and ((prev and prev.state == "running") or new_turn or arrived)
                        and self.once(("end", t.id, t.turn or t.completed_at or t.updated_at, t.state), now, 20)):
                    if t.state == "ready":
                        delivered.append(t)
                    else:
                        pose = "tea" if t.state == "stopped" else "oops"
                        self.play(pose, now, t.state, priority=2, seconds=5.8, reply="open", target=t.id,
                                  text="" if self.quiet(now) else None)
                if running(t, wall) and task_scene(t, wall) == "ask" and (
                        not prev or prev.activity != "ask" or new_turn):
                    self.play("ask", now, priority=2, seconds=6, reply="open", target=t.id,
                              text="" if self.quiet(now) else None)
            if delivered:
                t = max(delivered, key=lambda v:v.completed_at or v.updated_at)
                name = "comeback" if t.hiccups else "proud" if t.tools >= 8 else "done"
                extra = self.pick("many_done").format(n=len(delivered)) if len(delivered) > 1 else None
                self.play("proud" if name=="proud" else "done", now, name, priority=2, seconds=5.8,
                          reply="open", target=t.id, text="" if self.quiet(now) else extra)
                self.reward_until = now + 25
            if not quota_event:
                self.check_quota(before, snapshot, now)
        prev = self.previous.get(self.current.id) if self.current else None
        self.observe_since = wall
        self.previous = {t.id: t for t in self.tasks}
        self.baselined = True
        if self.busy and not self.manual_nap and not self.quota.empty:
            scene = self.work_pose(now)
            t = self.current
            long_turn = t.started_at and wall - t.started_at > 900
            if scene == "oops":
                self.say_if_due(scene, now, "retry" if t.hiccups > 1 else "oops", "report")
            elif scene != "ask":
                key = scene
                if prev and prev.activity == "oops" and scene in ("test", "write", "run", "read"):
                    key = "after_oops"
                elif prev and prev.activity == "read" and scene == "write":
                    key = "after_read"
                elif prev and prev.activity == "write" and scene == "test":
                    key = "after_write"
                elif (t.context_percent or 0) >= 85 and (prev and (prev.context_percent or 0)<85):
                    key = "last_drop"
                elif former and former.id != t.id and len(self.busy)==1:
                    key = "switched"
                elif long_turn and now - self.last_talk > 120:
                    key = "long"
                self.say_if_due(scene, now, key, "report")

    def work_pose(self, now):
        if not self.busy:
            return "idle"
        t = self.busy[0]
        if task_scene(t, self.wall) == "ask":
            return "ask"
        if len(self.busy) > 1:
            if now % 15 < 4:
                return "multi" if len(self.busy) == 2 else "swamped"
            t = self.busy[int(now // 5) % len(self.busy)]
        return task_scene(t, self.wall)

    def tick(self, now, wall):
        if int(wall) != int(self.wall):
            self.wall = wall
            self.update_quota(now, wall)
            if self.busy and not all(running(t, wall) for t in self.busy):
                self.sort_tasks()
        if self.focus_until and now >= self.focus_until:
            self.focus_until = 0
            self.play("stretch", now, "break", priority=2, seconds=8, reply="tea")
        if self.in_chat or now < self.action.until:
            return
        while self.queue:
            beat = self.queue.popleft()
            if now - beat.since < 35 and not (beat.kind == "ask" and
                    not any(t.id == beat.target and t.activity == "ask" for t in self.busy)):
                duration = beat.until - beat.since
                self.activate(replace(beat, since=now, until=now + duration))
                self.last_talk = now
                return
        if self.manual_nap:
            self.asleep = True
            return
        if self.quota.empty:
            # No fake work or silent switch back to a normal face at zero.
            self.asleep = False
            if now >= self.next_leak and now - self.last_touch > 6:
                options = ("flop", "drool_turn", "bowl", "drool", "wipe", "drool_reverse")
                pose = options[self.leak_index % len(options)]
                self.leak_index += 1
                self.next_leak = now + self.rng.uniform(18, 32)
                speak = not self.quiet(now) and now - self.last_talk > (40 if self.level=="lively" else 115)
                self.play(pose, now, priority=0, seconds=5.6, text=None if speak else "",
                          reply="quota" if pose == "bowl" else "wipe")
            return
        hour = datetime.fromtimestamp(wall).hour
        period = greeting(hour)
        if not self.had_greeting:
            self.had_greeting, self.last_period = True, period
            if not self.quiet(now):
                self.play("wave", now, period, priority=1, seconds=5.5, reply="again")
                return
        if self.busy:
            self.last_work = now
            return
        resting = now - max(self.last_work, self.last_touch)
        if self.sleep_after and resting >= self.sleep_after:
            self.asleep = True
            return
        if self.last_period != period and not self.asleep:
            self.last_period = period
            self.say_if_due("wave", now, period, "again")
        if now < self.mad:
            return
        if not self.perched and now >= self.next_idle and resting > 5:
            self.next_idle = now + self.rng.uniform(14, 27)
            pose = REST[self.rest_index % len(REST)]
            self.rest_index += 1
            if self.sleep_after and resting > self.sleep_after - 35:
                pose = "yawn"
            chat = (not self.quiet(now) and now - self.last_talk > (38 if self.level == "lively" else 110))
            self.play(pose, now, priority=0, seconds=LENGTH.get(pose,5.2), text=None if chat else "",
                      reply=ANSWERS.get(pose, "tea" if pose == "stretch" else "again"))

    def caught(self, now, pose):
        if (now-self.last_caught < 35 or self.quiet(now) or self.manual_nap or self.quota.empty
                or self.busy or self.asleep or self.action.until > now and self.action.priority > 0):
            return
        self.last_caught = now
        self.last_touch = now
        self.play("wink" if pose=="ledge_sleep" else "peek", now,
                  "caught_nap" if pose=="ledge_sleep" else "caught", seconds=3.8, priority=1, reply="pat")

    def pose(self, now):
        if now < self.action.until:
            if (self.quota.empty and self.action.priority < 4 and not self.manual_nap and
                    self.action.pose not in EMPTY_POSES):
                return "drool"
            return self.action.pose
        if self.asleep or self.manual_nap:
            return "sleep"
        if self.quota.empty:
            return "drool"
        if self.busy:
            return self.work_pose(now)
        if now < self.mad:
            return "sulk"
        return "idle"

    def report(self, now):
        t = self.current
        if self.snapshot.error or not t:
            self.play("peek", now, "offline", text=None if self.snapshot.error else
                      ("书签还在，暂时找不到这条记录。" if self.scope != "auto" else "这会儿还没收到任务。我先守着。"))
            return
        scene = task_scene(t, self.wall)
        subject = t.title[:10] + ("…" if len(t.title) > 10 else "")
        detail = ACTIVITY.get(scene, "待命")
        if t in self.busy and t.started_at:
            minutes = int((self.wall - t.started_at) / 60)
            if minutes > 0:
                detail += f" · 第 {minutes + 1} 分钟"
        self.play(scene if scene in WORK else "read", now, "report", text=f"「{subject}」{detail}",
                  target=t.id, reply="open", seconds=7)

    def spin_reaction(self, distance, now):
        """The player's gesture can interrupt small talk, never a task alert."""
        if (distance < 357 or self.manual_nap or self.focus_until > now or self.queue
                or (self.action.until > now and self.action.priority >= 2)):
            return None
        return "spinout" if distance >= 717 else "lap"

    def touch(self, zone, now):
        earlier = now - self.last_touch
        self.combo = self.combo + 1 if earlier < 0.85 and zone == self.last_zone else 1
        self.last_touch, self.last_zone = now, zone
        self.next_idle = now + self.rng.uniform(12, 23)
        asleep = self.manual_nap or self.asleep
        self.manual_nap = self.asleep = False
        if zone in TEASING and not asleep and not self.quota.empty:
            if earlier >= 1.65:
                self.pokes.clear()
            self.pokes.append(now)
        else:
            self.pokes.clear()
        impatience = sum(now-p < 5 for p in self.pokes)
        if zone == "nap":
            self.manual_nap = True
            self.queue.clear()
            self.play("yawn", now, "nap", seconds=3.6, reply="wake")
        elif zone == "report":
            self.report(now)
        elif zone == "quota":
            self.play("drool" if self.quota.empty else "read", now, "quota", seconds=7.2,
                      text=self.quota.report(self.wall), reply="limits")
        elif zone in ("wipe","bowl"):
            self.play(zone, now, seconds=5.8, reply="bowl" if zone == "wipe" else "quota")
        elif zone in ("lap","spinout","rear_pat"):
            if self.quota.empty:
                self.play("flop" if zone!="rear_pat" else "empty_pat", now,
                          "dry_rear" if zone=="rear_pat" else "dry_lap", reply="wipe")
            else:
                pose={"lap":"wing", "spinout":"dizzy", "rear_pat":"wink"}[zone]
                self.play(pose, now, zone, reply="pat" if zone!="lap" else "reverse")
        elif self.quota.empty:
            pose = {"turn":"drool_turn", "reverse":"drool_reverse", "back":"drool_back", "shake":"flop", "feed":"dry_feed", "again":"drool",
                    "wake":"drool", "boop":"wipe", "tea":"bowl", "tail":"flop",
                    "cloud":"wipe", "rain":"bowl", "drop":"flop","look":"drool_turn"}.get(zone, "empty_pat")
            self.next_leak = now + 23
            self.play(pose, now, seconds=5.8, reply={"wipe":"bowl","bowl":"quota","empty_pat":"quota"}.get(pose,"wipe"))
        elif zone in GAMES:
            self.play(zone, now, reply=ANSWERS[zone], seconds=LENGTH[zone])
        elif zone in ("reel", "retrieve", "burst"):
            game = {"reel":"angling", "retrieve":"airmail", "burst":"soap"}[zone]
            if self.action.pose != game or self.action.until < now:
                return
            landed = self.reduced or bite(now - self.action.since)
            outcome = OUTCOMES.get(zone, "catch" if landed else "sock")
            self.play(outcome, now, reply=game, seconds=4.6)
        elif zone == "cool":
            self.mad = self.shakes = 0
            self.play("cool", now, seconds=4.8, reply="hug")
        elif zone == "feed":
            if now - self.last_snack < 12:
                self.play("full", now, reply="tea")
            else:
                self.last_snack = now
                self.mad = 0
                self.play("snack", now, reply="share", seconds=6.2)
        elif zone in ("share", "rain", "tea", "hug"):
            self.play(zone, now, "hold" if zone == "hug" else zone, seconds=5.5,
                      reply="pat" if zone in ("rain", "hug") else "again")
        elif asleep or zone == "wake":
            self.play("wake", now, "welcome" if earlier > 600 else "wake", reply="pat")
        elif zone == "shake":
            self.shakes = self.shakes + 1 if now - self.resent < 30 else 1
            self.resent, self.mad = now, now + 22
            self.play("dizzy" if self.shakes < 2 else "sulk" if self.shakes==2 else "hot", now,
                      reply="cool" if self.shakes>=3 else "pat")
        elif zone in ("pat", "head", "rub") and now < self.mad:
            self.mad = self.shakes = 0
            self.play("forgive", now, reply="hug")
        elif zone == "praise":
            self.play("forgive", now, "praise", reply="pat")
        elif zone in ("pat", "head", "rub") and now < self.reward_until:
            self.reward_until = -1
            self.play("pet", now, "reward", reply="hug")
        elif zone in ("pat", "head", "rub"):
            kind = "pet" if self.combo > 1 or zone == "rub" else "crumb" if now - self.last_snack < 40 else "pat"
            self.play("pet" if kind == "pet" else "pat", now, kind, reply="hug")
        elif zone == "cloud":
            self.play("cloud", now, reply="rain", seconds=5)
        elif zone in TEASING and (impatience >= 4 or zone == "tease" or now < self.mad):
            red = impatience >= 6 or (now < self.mad and (zone=="tease" or self.action.kind=="hot"))
            if zone == "tease" and self.action.kind == "huff":
                red = True
            self.mad = now + (20 if red else 10)
            self.play("hot" if red else "huff", now, seconds=5.5,
                      reply="cool" if red else "tease")
        elif self.combo >= 3 and zone in ("horn", "boop", "tail", "body", "wing"):
            self.play("combo", now, reply="pat")
        elif zone in ("look", "turn", "back", "reverse"):
            self.play(zone, now, seconds=5.3, reply="pat")
        elif zone in ("horn", "flick", "wing", "tail", "boop", "drop"):
            self.play(zone, now, reply="pat" if zone in ("horn", "boop") else "again")
        elif zone == "again":
            if self.busy:
                self.play(self.work_pose(now), now, reply="report")
            else:
                self.play(self.rng.choice(("hum", "wink", "wave", "peek")), now, "idle", reply="feed")
        else:
            self.play("wink", now, reply="report" if self.busy else "feed")

    def dismiss(self, now):
        self.action = Beat("idle", now, now)
