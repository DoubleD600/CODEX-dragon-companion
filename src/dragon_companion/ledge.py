"""Motion along the usable left, right and bottom edges of a screen."""
from math import exp, pi, sin
from PySide6.QtCore import QPointF, QRectF
from PySide6.QtGui import QColor
from .face import ink, curve, oval
from .motion import clamp

BOTTOM = 2


def side_for(box, hint):
    if box.bottom and (not box.edge or hint == "bottom"):
        return BOTTOM
    return box.edge


def motion(side, age, asleep=False, reduced=False, compact=False):
    """Lean out, steal a glance, then doze off. Age follows entry, not wall time."""
    t = 0 if reduced else age % 32.
    peek = max(0, sin(pi*clamp((t-3.6)/4.9, 0, 1))) ** 2
    hide = max(0, sin(pi*clamp((t-16)/7, 0, 1))) ** 2
    if asleep:
        hide, peek = 1., 0.
    rest = hide > .42 or (11 < t < 15)
    if side == BOTTOM:
        return (0., 78 + 7*hide - 22*peek + .8*sin(2*t),
                "ledge_sleep" if rest else "ledge_up" if peek>.2 else "ledge_hold")
    shift = (109 if compact else 132) + 8*hide - 30*peek
    return (shift*side, 0., "ledge_sleep" if rest else "ledge_left" if side < 0 else "ledge_right")


class Perch:
    def __init__(self):
        self.clear()

    def clear(self):
        self.x = self.y = self.since = 0.
        self.side = self.last_side = 0
        self.pose = ""
        self.fade = 0.

    def advance(self, side, now, dt, *, asleep=False, reduced=False, compact=False):
        if side != self.side:
            self.since = now
            self.side = side
        self.pose = ""
        x = y = 0.
        if side:
            self.last_side = side
            x, y, self.pose = motion(side, now-self.since, asleep, reduced, compact)
        settle = 1 if reduced else 1-exp(-dt*(6 if side else 10))
        self.x += (x-self.x)*settle
        self.y += (y-self.y)*settle
        if abs(self.x-x) < .3:
            self.x = x
        if abs(self.y-y) < .3:
            self.y = y
        distance = self.y if self.last_side == BOTTOM else abs(self.x)
        self.fade = clamp((distance - (58 if self.last_side == BOTTOM else 103))/16, 0, 1)


def draw_grip(p, perch):
    """The fingertips overlap the edge after the sleeve has reached it."""
    if not perch.fade:
        return
    p.save()
    p.setOpacity(perch.fade)
    bottom = perch.last_side == BOTTOM
    if bottom:
        p.translate(160, 259)
    else:
        p.translate(4 if perch.last_side < 0 else 316, 163)
        p.rotate(-90 if perch.last_side < 0 else 90)
    p.setPen(ink("#fdfaff", 5.8))
    p.drawLine(QPointF(-46, 0), QPointF(46, 0))
    p.setPen(ink("#aa8edb", 2))
    p.drawLine(QPointF(-46, .7), QPointF(46, .7))
    # On a vertical edge only the nearer hand is wrapped around the rim.
    for idx in ((-1, 1) if bottom else (perch.last_side,)):
        p.save()
        p.translate((25 if bottom else 18)*idx, -3)
        p.rotate(idx*5)
        p.setPen(ink("#815763", 1.1))
        p.setBrush(QColor("#fff0e7"))
        p.drawRoundedRect(QRectF(-7,-5,14,10.5),5,5)
        for x in (-2.4, 2.2):
            curve(p, ink("#df9e94", .9), x, 1.5, x+.8, 3.3, x+.3, 5)
        oval(p, -3, -2.2, 1.2, .7, "#fffafd")
        p.restore()
    p.restore()
