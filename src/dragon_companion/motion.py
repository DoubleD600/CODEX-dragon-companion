"""Damped, independently articulated pose channels for the cutout rig."""
from dataclasses import dataclass
from math import exp, sin, cos, pi
from random import Random

from .quota import EMPTY_POSES
from .playtime import LEDGE, bite, ease, flight


def clamp(value, lo, hi):
    return min(hi, max(lo, value))


def share_point(age):
    # One anchor for the extended arm, the biscuit and the little cloud.
    reach = clamp(age / .74, 0, 1)
    reach = reach * reach * (3 - 2 * reach)
    return -35 - 21 * reach, 175 - 10 * reach + 1.7 * sin(age * 3.8)


def snack_pose(age):
    return 173 - 22 * max(0, sin(2 * age - .65)), 1 - .36 * clamp((age - 3.55) * 6, 0, 1)


@dataclass
class Pose:
    lift: float = 0
    sway: float = 0
    body: float = 0
    head: float = 0
    nod: float = 0
    gaze_x: float = 0
    gaze_y: float = 0
    hair: float = 0
    wing: float = 0
    tail: float = 0
    kick: float = 0
    left: float = 0
    right: float = 0
    cloud_x: float = 0
    cloud_y: float = 0
    lean: float = 0


def goal(pose, t, age, gaze, pressed=0, swing=0, reduced=False):
    gx, gy = gaze
    if reduced:
        t, age, swing = 0.55, 1.2, 0
        gx, gy = gx * .3, gy * .3
    breath, roll = sin(t * 2.32), sin(t * 1.51)
    fly = pose in ("lift", "wing", "drop", "wake")
    beat = sin(t * (10 if fly else 2.75))
    jump = sin(pi * clamp(age / .6, 0, 1))
    q = Pose(lift=1.55 * breath, sway=1.7 * roll, body=1.25 * roll, head=1.8 * sin(t * 1.6),
             nod=-breath, gaze_x=gx, gaze_y=gy, hair=3.4 * sin(1.6 * t - .5),
             wing=4.2 * beat, tail=-6 + 7 * sin(t * 1.92), kick=2 * cos(t * 1.8),
             left=2 * sin(t * 2.25), right=4 + 2.5 * sin(t * 2.25 - 1),
             cloud_x=-92 + 5.5 * sin(t * 1.4), cloud_y=115 + 6 * cos(t * 2.36))
    if pose in EMPTY_POSES:
        # Once the model goes offline even her cowlick is running on reserve.
        shiver = sin(29 * age) * exp(-2.9 * age)
        q.head = 7.8 * sin(1.62 * t) + 3 + 11 * shiver
        q.body = 2.7 * sin(1.62 * t - .6)
        q.sway = 3.3 * sin(1.62 * t - .45) + 3.2 * shiver
        q.nod = 6 + 2.2 * sin(2.17 * t) + 3 * jump
        q.lift = -3.3 + 1.3 * sin(2.17 * t) - 4 * jump
        q.gaze_x, q.gaze_y = gx * .38, gy * .25
        q.wing, q.tail = 13.5 + 2.3 * sin(2.3*t), 2.8 * sin(2.08*t) - 3
        q.left, q.right = -6 - 3 * breath, -6 + 3 * breath
        if pose == "flop":
            q.sway += 6 * sin(12*age) * exp(-.95*age)
            q.wing = 12 + 8 * sin(15 * age) * exp(-.64*age)
            q.head = 15 * cos(7.4*age) * exp(-.69*age) - 9
            q.tail = 10 * sin(8*age)
        if pose == "wipe":
            q.head = -5 + 4 * sin(6 * age)
            q.nod = 4 - 2.1 * cos(6 * age)
            q.wing = 5.5 + 4 * sin(5 * age)
        if pose == "bowl":
            q.head *= .46
            q.left = q.right = 7 + 2 * breath
        if pose == "empty_pat":
            q.tail, q.wing = 11 * sin(t*5), 10 * sin(t*6)
            q.lift += 6 * jump
        if pose == "dry_feed":
            q.head *= .45
            q.nod -= 6 * jump
    elif pose in ("flight", "flutter"):
        # Compress before takeoff. The body rises a little after each downstroke.
        flap = sin(13.6 * age)
        air = clamp((age-.13)*2.3, 0, 1)
        q.wing = (28 if pose == "flight" else 23) * flap * air
        q.lift = air * (7.6 + 2.3 * sin(13.6 * age - 1.2)) - 4.3 * sin(pi*clamp(age/.36, 0, 1))
        q.nod = -2.4 + 1.1 * flap
        q.hair += 6 * sin(6.8 * age)
        q.kick = 13 * sin(6.8 * age - .3)
        q.tail = -14 + 11 * sin(6.8 * age - 1)
        q.left, q.right = -28, -26
    elif pose == "bow":
        amount = sin(pi*clamp((age-.14)/1.66, 0, 1))**2
        q.head *= .38
        q.nod, q.gaze_y = 9*amount, .77*amount
        q.wing, q.lift = -10*amount, -6.5*amount
        q.left = q.right = -13*amount
        q.tail -= 11 * amount
    elif pose == "bounce":
        for start, height in ((0, 12), (.65, 8), (1.17, 3)):
            phase = age-start
            if 0 <= phase < .61:
                q.lift += (height * sin(pi*clamp((phase-.1)/.4, 0, 1))
                           - .32*height*sin(pi*clamp(phase/.14, 0, 1))
                           - .26*height*sin(pi*clamp((phase-.47)/.14, 0, 1)))
        q.wing, q.tail = -1.6*q.lift, 12*sin(9*age)
        q.head, q.kick = -6*sin(5*age), q.lift
    elif pose == "twirl":
        q.head, q.body, q.gaze_x = -6*sin(2.3*age), -4*sin(2*age), .7*cos(2.8*age)
        q.lift += 4*sin(pi*clamp(age/1.5,0,1))
        q.tail, q.wing = 17*sin(4*age), 13*sin(6*age)
    elif pose in ("read", "write", "run", "test", "draw", "compact"):
        q.gaze_x = .57 * sin(t * 3.75) + gx * .29
        q.gaze_y = .8 + .2 * gy
        q.nod = 4 + 1.8 * sin(t * (3 if pose == "read" else 6))
        q.head += -4.5 + sin(t * 1.8) * 3
        q.tail += 5 * sin(t * 4.5)
        q.cloud_y -= 11
        if pose in ("write", "draw"):
            q.body = 3 * sin(t * 4)
            q.right = 12 * sin(t * 8) - 34
        elif pose == "test":
            q.head = 7 * sin(2 * t)
        elif pose == "compact":
            q.lift -= 4 * abs(sin(t * 4))
    elif pose in ("think", "ask", "peek", "search", "cloud", "rain", "horn"):
        q.head += 10 + 2 * sin(t * 2)
        q.gaze_x = (.4 * gx + .48 * sin(t * 1.2)) if pose == "think" else gx
        q.gaze_y = -.66 if pose in ("think", "horn") else gy
        if pose in ("cloud", "rain"):
            q.head = -9
            q.gaze_x, q.gaze_y = -.98, -.25
            q.cloud_y = 64 + 4 * sin(3 * t) if pose == "rain" else 112 - 17 * abs(sin(t * 5))
            q.left = -27
        if pose == "search":
            q.head, q.gaze_x = 9 * sin(2.8 * t), .95 * sin(2.8 * t)
        if pose == "peek":
            q.sway += 10 * gx
            q.lean = .04
        if pose == "horn":
            q.lift += 8 * jump
            q.head = 13 * sin(13 * age) * exp(-2.4 * age) - 4
    elif pose in ("pat", "pet", "hug", "forgive"):
        q.head = 8 * sin(age * 5) + (3 if pose != "hug" else -7)
        q.nod = -4 + 3 * cos(age * 5)
        q.sway = 3 * sin(age * 5)
        q.lean = .04
        q.tail = 11 * sin(t * 6)
        q.wing = 7 * sin(t * 6)
        q.lift += 3.1 * cos(5 * age)
    elif pose in LEDGE:
        facing = 1 if pose == "ledge_left" else -1 if pose=="ledge_right" else 0
        q.head, q.gaze_x = -8*facing + 2*roll, .83*facing + .32*sin(1.8*t)
        q.gaze_y, q.tail = -.4 + .33*roll, 12*beat
        q.lift = 0
        if pose=="ledge_sleep":
            q.head, q.nod, q.wing = -10, 7+2*breath, 14
        if pose=="ledge_up":
            q.wing, q.head = -10, 9*sin(t*3)
    elif pose in ("huff","hot"):
        hot = pose=="hot"
        q.head = (-9 if hot else 7) + sin(age*29)*6*exp(-age*1.35)
        q.body = 2.4*cos(age*9)
        q.sway = (3 if hot else 1.2)*sin(age*21)*exp(-age*.8)
        q.gaze_x, q.gaze_y = (-.24 if hot else .84), -.44
        q.kick = (18 if hot else 11)*sin(age*11)
        q.tail, q.wing = 17*sin(t*7.6), (-15 if hot else -5) + 6*sin(age*9)
        q.lift = (5 if hot else 2)*abs(sin(age*8))*exp(-age*.85)
    elif pose == "sip":
        sip = ease((age-.35)/.7)*(1-ease((age-3)/.65))
        q.head, q.nod = 5-8*sip, 3-6*sip+1.3*sin(age*9)
        q.gaze_y, q.tail = .74, 8*sin(3.8*t)
    elif pose == "steps":
        q.sway, q.body, q.head = 8*sin(5*t), -4*sin(5*t), 5*sin(5*t-.55)
        q.kick, q.wing = 21*sin(t*5), 12*cos(10*t)
        q.lift = 5*abs(sin(t*5))
    elif pose == "angling":
        q.head, q.gaze_y, q.gaze_x = 6+2*roll, .8, .95
        q.nod, q.tail = 3+1.5*sin(t*2), 6*sin(t*3)
        if bite(age):
            q.wing, q.tail, q.lift = 11*sin(11*t), 17*sin(7*t), 2.6*abs(sin(6*t))
    elif pose == "airmail":
        x,y,_ = flight(age)
        q.head, q.gaze_x, q.gaze_y = x*.09, x/117, clamp((y-120)/76,-1,1)
        q.wing, q.tail = -7+7*cos(t*3), x*.1
    elif pose == "soap":
        q.head, q.gaze_x = 6*sin(t*2), .8
        q.gaze_y, q.nod = .4*sin(2*t), 2.5*cos(2*t)
    elif pose == "sneeze":
        buildup = ease(age/1.12)
        puff = sin(pi*clamp((age-1.15)/.53,0,1))
        q.nod = -8*buildup*(1-ease((age-1.1)/.24))+10*puff
        q.head, q.tail = sin(age*17)*(1.2+6*puff), 18*puff
        q.lift, q.wing = 10*puff, 20*puff
    elif pose in ("catch","sock","mail","pop","cool"):
        q.head, q.gaze_y, q.tail = 8*sin(t*2.5), .65, 12*beat
        q.lift += 9*jump
        q.wing = 11*sin(6*t)
    elif pose == "gift":
        q.gaze_y = .68 * max(0, 1 - age * .7)
        q.head = 4 * sin(t * 2)
        q.lift += 4 * jump
        q.tail, q.wing = 9 * sin(t*4), 6 * sin(t*5)
    elif pose in ("snack", "share", "full", "tea"):
        q.gaze_y = .95
        q.head = 6 if pose != "share" else -8
        q.gaze_x = -.9 if pose == "share" else .2
        q.nod = (3 if age >= 1.35 else 1.3) * sin(t * (3 if pose == "tea" else 9))
        if pose == "share":
            x, y = share_point(age)
            nibble = max(0, sin((age - .6) * 3.2)) ** 2 if age > .6 else 0
            q.cloud_x = x - 35 + 10 * nibble
            q.cloud_y = y - 1 + 4 * sin(age * 3.2)
        q.tail = -9 + 7 * sin(t * 3.7)
    elif pose in ("dizzy", "tail", "boop", "combo", "oops", "sulk"):
        q.head = 15 * sin(age * 7) if pose == "dizzy" else -8 + 7 * sin(age * 22) * exp(-age * 2)
        q.sway = 7 * sin(age * 7) if pose == "dizzy" else -5
        q.lift += 10 * jump
        q.tail = -1 + (16 if pose == "tail" else 10) * sin(t * 8)
        q.wing = 13 * beat
        if pose == "sulk":
            q.gaze_x, q.gaze_y = -.92, -.47
            q.head = -10
            q.left = q.right = 26
        if pose == "oops":
            q.left, q.right = -20, -18
            q.gaze_y = .71
    elif pose in ("done", "proud", "wave", "wink", "wing", "delegate", "wake"):
        q.lift += (12 if pose != "wave" else 6) * jump
        q.wing = 16 * sin(9 * t) - 8
        q.kick = 10 * sin(t * 5) + 13 * jump
        q.tail = 8 * sin(t * 4)
        q.left = -16
        q.head += -6
        if pose == "proud":
            q.nod = -3
            q.body = -3
        if pose == "wing":
            q.lift += 5 + 3 * beat
            q.right = -34
            q.left = -40
    elif pose in ("multi", "swamped"):
        q.sway, q.head = 8 * sin(t * 4), 9 * sin(t * 4 - .6)
        q.gaze_x = sin(t * 4 + .5)
        q.wing, q.tail = 11 * sin(t * 8), -8 * sin(t * 6)
        q.cloud_x, q.cloud_y = -88, 70 + 6 * sin(t * 6)
    elif pose == "hum":
        q.sway, q.head = 6 * sin(t * 4), 10 * sin(t * 4 - .3)
        q.kick = 13 * sin(t * 4)
        q.lift = 5 * abs(sin(t * 4))
        q.wing = 10 * sin(t * 4)
        q.left, q.right = 17 * cos(t * 4) - 20, -17 * cos(t * 4) - 20
    elif pose == "stretch":
        q.lift = 4 * sin(min(pi, age * .72))
        q.head = 12 * sin(t * 1.7)
        q.wing = -17
        q.left = q.right = -52
    elif pose in ("sleep", "yawn"):
        q.lift = -5 + 1.2 * sin(t * 1.48)
        q.nod, q.head = 9 + 1.72 * cos(t * 1.48), -11 if pose == "sleep" else 8
        q.cloud_x, q.cloud_y = -75, 179 + 2 * cos(t * 1.48)
        q.wing, q.tail, q.hair = 17 + 2 * breath, 2 * breath, 1.2 * roll
    elif pose in ("lift", "drop"):
        q.body, q.head = clamp(swing * .017, -13, 13), clamp(swing * -.013, -9, 9)
        q.kick, q.wing, q.tail = 13 * sin(t * 8), 14 * beat, 9 * sin(t * 7)
        q.lift = 5 if pose == "lift" else -4 * jump
        q.left = q.right = -24
    q.body += q.gaze_x * 1.4
    q.head += q.gaze_x * 2.4
    q.hair -= .55 * q.head + q.body * .75
    q.nod += 2.5 * q.gaze_y + 3.5 * pressed
    q.lift -= 4 * pressed
    if reduced:
        q.lift = q.sway = q.hair = q.kick = 0
        q.head *= .42
    return q


class Motion:
    def __init__(self, seed=None):
        self.rng = Random(seed)
        self.pose = ""
        self.began = self.last = 0
        self.q = self.vel = None
        self.blink_at = 0
        self.double = False

    def advance(self, t, pose, gaze=(0, 0), pressed=False, swing=0, reduced=False, snap_age=None):
        if self.pose != pose or snap_age is not None:
            self.pose, self.began = pose, t - (snap_age or 0)
        a = t - self.began
        target = goal(pose, t, a, gaze, int(pressed), swing, reduced)
        dt = t - self.last
        self.last = t
        if self.q is None or dt > .45 or dt < 0 or snap_age is not None or reduced:
            self.q, self.vel = target, Pose()
            self.blink_at = t + self.rng.uniform(1.7, 4.3)
        else:
            # Closed-form damped spring integration is stable across timer jitter.
            for key, desired in vars(target).items():
                freq = {"head": 14, "hair": 8, "gaze_x": 25, "gaze_y": 24, "tail": 12,
                        "lift": 20, "wing": 19, "kick": 17, "sway": 14}.get(key, 16)
                if reduced:
                    freq = 11
                offset = getattr(self.q, key) - desired
                speed = getattr(self.vel, key)
                f = dt * freq
                e, c, s = exp(-f), cos(f), sin(f)
                setattr(self.q, key, desired + e * (offset * (c + s) + speed * s / freq))
                setattr(self.vel, key, e * (speed * (c - s) - 2 * offset * freq * s))
        b = t - self.blink_at
        blink = sin(pi * b / .205) ** .75 if 0 < b < .205 else 0
        if b >= .205:
            self.double = not self.double and self.rng.random() < .16
            self.blink_at = t + (.10 if self.double else self.rng.uniform(2.3, 5.1))
        return self.q, a, blink
