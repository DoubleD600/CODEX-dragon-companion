"""Small, declarative model vocabulary. No desktop commands or arbitrary coordinates."""
from dataclasses import dataclass, field
from math import isfinite, pi, sin

from .motion import clamp

POSES = ("idle", "wave", "wink", "hum", "tea", "think", "look", "look_right", "hug", "proud", "peek",
         "stretch", "forgive", "pat", "sneeze", "yawn", "huff", "hot", "cool", "turn", "reverse", "back",
         "cloud", "wing", "snack", "bow", "bounce", "flutter", "twirl", "flight")
LIMITS = {"tilt": (-12, 12), "gaze_x": (-1, 1), "gaze_y": (-1, 1), "left_arm": (-1, 1),
          "right_arm": (-1, 1), "wings": (0, 1), "tail": (-1, 1), "blush": (0, 1),
          "heading": (-180, 180)}
DURATION = {"turn": 5.2, "reverse": 5.2, "flight": 4.2, "twirl": 3.7, "bow": 2.5, "bounce": 2.3,
            "flutter": 2.9, "snack": 4.4, "back": 3., "sneeze": 2.5}


def smooth(v):
    v = clamp(v, 0., 1.)
    return v*v*(3-2*v)


def bounded(value, lo, hi, default):
    if type(value) in (float, int) and -1e10 < value < 1e10 and isfinite(value):
        return clamp(value, lo, hi)
    return default


@dataclass(frozen=True)
class Cue:
    pose: str
    seconds: float
    direction: int = -1
    distance: int = 0
    controls: dict = field(default_factory=dict)

    def weight(self, age):
        return smooth(age/.38) * smooth((self.seconds-age)/.42)

    def airborne(self, age):
        return smooth((age-.15)/.68) * smooth((self.seconds-age-.14)/.8)


def plan(motions, fallback="wink", *, allow_move=True, live=True):
    """Validate one response. One bounded flight maximum, no chained screen traversal."""
    result = []
    for item in (motions[:3] if isinstance(motions, (list, tuple)) else []):
        item = {"pose": item} if isinstance(item, str) else item
        if not isinstance(item, dict) or item.get("pose") not in POSES:
            continue
        pose = item["pose"]
        if pose == "flight" and (not allow_move or any(c.pose == "flight" for c in result)):
            pose = "flutter"
        minimum = DURATION.get(pose, 1.2) if pose in ("turn", "reverse", "twirl") else 3.2 if pose == "flight" else 1.2
        seconds = bounded(item.get("seconds"), minimum, 5.5, DURATION.get(pose, 3.2))
        controls = {}
        if live:
            for key, (lo, hi) in LIMITS.items():
                value = bounded(item.get(key), lo, hi, None)
                if value is not None:
                    controls[key] = value
        if "heading" in controls:
            seconds = max(seconds, min(3.4, abs(controls["heading"]) / 90 + 1.4))
        side = 1 if item.get("direction") == "right" else -1
        dist = round(bounded(item.get("distance"), 48, 420, 238)) if pose == "flight" else 0
        result.append(Cue(pose, seconds, side, dist, controls))
    if not result:
        return plan([fallback if fallback in POSES else "wink"], allow_move=allow_move, live=live)
    return tuple(result)


def directions(*, allow_move, live):
    names = [p for p in POSES if allow_move or p != "flight"]
    rules = (
        '只返回一个 JSON 对象，先写 text（气泡里直接说的纯文本），再写 pose（一个动作名）。'
        '可选 motions 为一至三个按顺序表演的动作对象，有它时以它为准。动作对象必填 pose，'
        '可选 seconds 为 1.2 到 5.5 秒。省略时用自然时长。不写代码块，不把指令说出来。'
        '从这些动作里挑：' + '、'.join(names) + '。'
        '按语气表演，日常轻微动作就好。turn 和 reverse 是相反的整圈，twirl 是回身偷看，'
        'back 是背对，bow 鞠躬，bounce 小跳，flutter 原地扑翅。'
    )
    if live:
        rules += ('动作对象可直接调模型。tilt 歪头 ±12 度，heading 朝向 -180 到 180 度（左侧身 90，右侧身 -90，'
                  '不与转身或飞行叠用）。gaze_x、gaze_y 目光向右、向下为正，left_arm、right_arm 抬爪，'
                  'tail 甩尾，均为 -1 到 1。wings 扑翅、blush 脸红为 0 到 1。没用的参数省略。')
    if allow_move:
        rules += ('对方希望你挪动、起飞时可用一次 flight，direction 取 left 或 right，distance 为 48 到 420 像素，'
                  '只在当前屏幕内滑翔。示例 {"text":"坐稳啦！","pose":"flight","motions":'
                  '[{"pose":"flight","direction":"right","distance":240},{"pose":"bow"}]}。')
    else:
        rules += '留在原位，不承诺挪动桌面位置。'
    return rules


class Routine:
    """Run on the pet's existing frame timer. Manual gestures always take control."""
    def __init__(self, window):
        self.w = window
        self.beat = self.origin = None
        self.steps = ()
        self.moved = False

    def cancel(self):
        if self.steps and self.beat is self.w.mind.action:
            self.beat.pose = "idle"
        self.steps = ()
        self.w.rig.cue = None
        self.beat = self.origin = None
        if self.moved:
            self.moved = False
            self.w.save()

    def start(self, beat, steps, now):
        self.cancel()
        if self.w.mind.quota.empty or not steps:
            return
        self.beat, self.steps, self.start_time = beat, steps, now
        beat.until = max(beat.until, now + sum(step.seconds for step in steps))
        self.enter()
        self.advance(now)

    def enter(self):
        from PySide6.QtCore import QPoint
        w, cue = self.w, self.steps[0]
        w.rig.cue = cue
        self.beat.pose = cue.pose
        w.rig.motion.pose = ""
        self.origin = None
        if cue.pose == "flight" and not w.reduced:
            from PySide6.QtWidgets import QApplication
            screen = QApplication.screenAt(w.anchor) or QApplication.primaryScreen()
            bounds = screen.availableGeometry().adjusted(4, 4, -4, -4)
            half = round(w.box.stage.width() * w.scale / 2)
            goal = clamp(w.anchor.x() + cue.direction * cue.distance, bounds.left()+half, bounds.right()-half)
            self.origin = QPoint(w.anchor)
            self.dx = goal - w.anchor.x()
            self.height = max(0, min(56*w.scale, w.anchor.y()-bounds.top()-w.box.stage.height()*w.scale/2))
            w.perch.clear()

    def advance(self, now):
        w = self.w
        if self.steps and (self.beat is not w.mind.action or w.mind.quota.empty or w.dragging or w.scrub is not None):
            self.cancel()
        while self.steps:
            step = self.steps[0]
            age = max(0., now-self.start_time)
            if self.origin is not None:
                from PySide6.QtCore import QPoint
                u = smooth((age-.65)/(step.seconds-1.48))
                arc = sin(pi*smooth((age-.32)/(step.seconds-.75)))
                w.anchor = self.origin + QPoint(round(self.dx*u), -round(self.height*arc))
                self.moved |= bool(self.dx)
            if age < step.seconds:
                break
            self.start_time += step.seconds
            self.steps = self.steps[1:]
            if self.steps:
                self.enter()
            else:
                # Let the final pose settle without repeating the flight.
                self.beat.pose = "idle"
                self.cancel()
