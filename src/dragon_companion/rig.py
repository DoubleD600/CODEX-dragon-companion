"""Longlong's transparent stage, selectable original art and per-part hit testing."""
from datetime import datetime
import logging
from math import sin, cos, pi
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QImage, QPainter, QPainterPath, QRadialGradient

from .face import oval, ink, star, curve
from .motion import Motion, clamp
from .surface import Surface, channels
from .sleeves import Sleeves
from .quota import EMPTY_POSES
from .skins import classic_frame, crosspet_frame, direction, resized
from .cubism import LiveModel
from .performance import Performer
from . import playtime

STAGE_W, STAGE_H = 320, 264


def heart(p, x, y, size, hue="#f48fac"):
    p.save()
    p.translate(x, y)
    p.scale(size, size)
    h = QPainterPath(QPointF(0, .84))
    h.cubicTo(-2, -.23, -.59, -1.55, 0, -.58)
    h.cubicTo(.59, -1.55, 2, -.23, 0, .84)
    p.setPen(ink("#fffafb", .17))
    p.setBrush(QColor(hue))
    p.drawPath(h)
    p.restore()


def cloud(p, x, y, t, tickled):
    p.save()
    p.translate(x, y)
    p.rotate(4 * sin(t * 2.5))
    if tickled:
        p.scale(1.14, 1.14)
    puff = QPainterPath(QPointF(-14, 8))
    puff.cubicTo(-21, 7, -23, -6, -12, -6)
    puff.cubicTo(-9, -18, 6, -16, 9, -7)
    puff.cubicTo(21, -12, 26, 8, 12, 9)
    puff.cubicTo(7, 13, -5, 15, -14, 8)
    grad = QRadialGradient(-4, -8, 24)
    grad.setColorAt(0, QColor("#ffffff"))
    grad.setColorAt(.65, QColor("#dbedff"))
    grad.setColorAt(1, QColor("#b9cafa"))
    p.setPen(ink("#7279ae", 1.15))
    p.setBrush(grad)
    p.drawPath(puff)
    for s in (-1, 1):
        oval(p, 5.8 * s, -.5, 1.45, 2.1, "#5c5689")
        oval(p, 9.1 * s, 3, 2.1, 1.1, "#f2b9d5")
    from .face import curve
    curve(p, ink("#5c5689", 1.25), -2, 2, 0, 5, 2, 2)
    p.restore()


class Rig:
    def __init__(self, seed=None, skin="longlong"):
        self._surface = self._sleeves = self.dry_surface = None
        self.live = self.performer = None
        self.manual = None
        self.fine = False
        self.cue = None
        self.fallback = False
        self.motion = Motion(seed)
        self.skin = skin
        self.costume = ""
        self.friend = False
        self.last_side = 0
        self.alt_ms = 0
        self.hit_art = self.hit_cloud = None
        self.hit_games = []
        self.last_frame = None
        self.edge = 0
        self.edge_peek = 0
        self.look_since = None

    @property
    def skin(self):
        return self._skin

    @skin.setter
    def skin(self,value):
        if getattr(self,"_skin",None) == value:
            return
        self.hit_art = None
        self.manual = None
        self._surface = self._sleeves = self.dry_surface = None
        if self.live:
            self.live.close()
            self.live = self.performer = None
        self._skin = value
        self.fallback = False
        if value == "live2d":
            try:
                self.live = LiveModel()
                if not all(k in self.live.pins for k in ("left","right","side","crown")):
                    raise ValueError("Missing prop anchors")
                self.performer = Performer()
            except (OSError, KeyError, ValueError, AttributeError):
                logging.warning("Cubism assets unavailable, using original artwork")
                self.live = None
                self._skin = "longlong"
                self.fallback = True

    @property
    def surface(self):
        if self._surface is None:
            self._surface = Surface()
        return self._surface

    @property
    def sleeves(self):
        if self._sleeves is None:
            self._sleeves = Sleeves(self.surface.textures[0])
        return self._sleeves

    def hit(self, pos):
        for inverse, x, y, r, event in self.hit_games:
            at = inverse.map(pos)
            if (at.x()-x)**2+(at.y()-y)**2 <= r*r:
                return event
        for arm, transform in (self._sleeves.hits if self._sleeves else ()):
            pt = transform.map(pos)
            u,v = int(pt.x()),int(pt.y())
            if 0 <= u < arm.width() and 0 <= v < arm.height() and arm.pixelColor(u,v).alpha() >= 48:
                return "body"
        if self.hit_cloud:
            p = self.hit_cloud.map(pos)
            if (p.x()/21)**2 + (p.y()/14)**2 <= 1.12:
                return "cloud"
        if not self.hit_art:
            return None
        im, transform, rect, side, painted_surface = self.hit_art
        pt = transform.map(pos)
        u = (pt.x() - rect.x()) / rect.width()
        v = (pt.y() - rect.y()) / rect.height()
        if not (0 <= u < 1 and 0 <= v < 1):
            return None
        if im.pixelColor(int(u * im.width()), int(v * im.height())).alpha() < 48:
            return None
        if isinstance(painted_surface, LiveModel):
            return painted_surface.hit(u,v)
        if painted_surface is not None:
            x = u * 1280 - 640 if painted_surface.lib else u * 1000 - 500
            y = v * 1360 + 64 if painted_surface.lib else v * 1216 + 128
            if painted_surface.depleted:
                y += 45 * clamp((y - 300) / 340,0,1) * (1-clamp((y-1060)/215,0,1))
            if y < 294 and abs(x) < 141:
                return "flick"
            if y < 510 and ((abs(x) > 215 and side != 1) or (side == 1 and 56 < x < 233)):
                return "horn"
            if side != 2 and 583 < y < 827 and (-290 < x < 6 if side == 1 else abs(x) < 191):
                return "boop"
            if y < 829:
                return "head"
            if 824 <= y < 1010 and (abs(x)>218 if side != 1 else x > 65):
                return "wing"
            if (x < -248 if side != 1 else x > 179) and y >= 1070:
                return "tail"
            return "body"
        if v < .15 and .36 < u < .64:
            return "flick"
        if v < .25 and abs(u - .5) > .17:
            return "horn"
        if .32 <= v < .54 and abs(u - .5) < .22:
            return "boop"
        if v < .53:
            return "head"
        if v < .72 and abs(u - .5) > .25:
            return "wing"
        if v > .69 and u > .73:
            return "tail"
        return "body"

    def paint(self, p, pose, t, gaze=(0, 0), *, speaking=-1, pressed=False, swing=0,
              reduced=False, snap_age=None, kind="", viseme=None):
        from .effects import paint, accessory
        from .thirst import dab, paint_empty
        dry = pose in EMPTY_POSES
        if pose == "idle" and self.manual is None and (abs(gaze[0]) if self.live else -gaze[0]) > .72 and abs(gaze[1]) < .85 and not reduced:
            self.look_since = self.look_since or t
            if 1.1 < (t - self.look_since) % 10 < 3.9:
                pose = "look_right" if gaze[0] > 0 else "look"
        else:
            self.look_since = None
        q, age, blink = self.motion.advance(t, pose, gaze, pressed, swing, reduced, snap_age)
        if reduced:
            age, t, blink = (2.2 if pose == "angling" else 1.35), .55, 0
        voice = (abs(sin(speaking * 10.6)) * (.72 + .28 * sin(speaking * 4.3))
                 if 0 < speaking < 2.7 and not reduced else 0)
        if viseme is not None and not reduced:
            voice = viseme
        flying = self.cue and pose == "flight" and not reduced
        lift = self.cue.airborne(age) if flying else 0.
        p.save()
        p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
        p.translate(STAGE_W / 2, 0)
        p.save()
        p.translate(0, 243)
        p.setOpacity(1.-.91*lift)
        p.scale(71 - q.lift, 7)
        shadow = QRadialGradient(0, 0, 1)
        shadow.setColorAt(0, QColor(74, 58, 111, 77))
        shadow.setColorAt(.74, QColor(83, 63, 122, 30))
        shadow.setColorAt(1, QColor(88, 74, 128, 0))
        oval(p, 0, 0, 1, 1, shadow)
        p.restore()
        p.save()
        p.translate(q.sway, -q.lift)
        if lift:
            p.save()
            p.scale(-self.cue.direction, 1)
            for i in range(5):
                u = (age * 1.42 + i * .39) % 1
                x, y = 58 + 69*u, 114 + 27*i + 4*sin(6*u+i)
                p.setOpacity(sin(pi*u)*lift)
                curve(p, ink("#9d88d7", 2.8), x, y, x+8, y+3, x+17, y-1)
                curve(p, ink("#fcf9ff", 1.4), x, y, x+8, y+3, x+17, y-1)
                if i%2:
                    star(p, x+20, y-7, 4.5, "#ffdf90", twist=age, stroke=ink("#fffaff",1))
            p.restore()
        factor = abs(p.deviceTransform().determinant()) ** .5
        side, articulated = 0, False
        if self._sleeves:
            self._sleeves.hits.clear()
        surface = None
        if self.live:
            surface = self.live
            values = self.performer.drive(q,pose,t,age,blink,voice,pressed,swing,reduced,
                                           snap_age is not None,self.manual,self.cue)
            heading = values["ParamTurn"]
            angle = min(heading,360-heading)
            side = 2 if angle>=104 else 1 if angle>=61 else 0
            self.last_side = side
            self.last_frame = ("depleted-" if dry else "") + f"live2d-{heading:.1f}"
            dest = surface.rect()
            # Retina already gives us two physical pixels per logical pixel.
            # Keep one extra AA pass at low DPI, or on explicit request.
            aa = 1.31 if self.fine else 1. + .31*clamp(2.-factor, 0., 1.)
            res = min(1280, max(264, round(factor * dest.width() * aa)))
            # The legs alternately support weight as the torso turns.
            p.translate(0,-abs(values["ParamStep"])*2.6)
            im = surface.render(values,res)
        elif self.skin == "longlong" or dry:
            if dry and self.dry_surface is None:
                self.dry_surface = Surface(depleted=True)
            surface = self.dry_surface if dry else self.surface
            side = direction("turn" if pose in ("drool_turn","drool_reverse","reverse") else pose, age, gaze)
            if lift > .54:
                side = 1
                if self.cue.direction > 0:
                    p.scale(-1, 1)
            if side != self.last_side:
                self.last_side, self.alt_ms = side, t
            turn = clamp((t - self.alt_ms)*4, 0, 1)
            if not reduced and snap_age is None and turn < 1:
                p.translate(0, -3.7 * sin(pi * turn))
            values = channels(q, pose, t, age, blink, voice, pressed)
            if pose == "flick":
                values["forelock"] += 31 * sin(12 * age) / (1 + 1.7 * age)
            if pose == "dizzy":
                values["roll"] *= 1.31
            if pose == "wing":
                values["wing"] *= 1.33
            if pose in ("pat", "pet"):
                values["tail"] *= 1.42
            if dry:
                values.update(depleted=1, drip=sin(4.2*t), dab=dab(age) if pose=="wipe" else 0,
                              lidL=0, lidR=0, happy=0, voice=0, blush=0, hold=0,
                              forelock=5*sin(1.8*t)-9)
            if pose in ("turn", "look", "sulk", "drool_turn") or side:
                values.update(yaw=0, gx=0, pitch=0)
            if not surface.lib:
                p.translate(0, 129)
                p.rotate(q.head * .32)
                p.translate(0, -129)
            res = min(1280, max(392, round(factor * 304 + 138)))
            articulated = not dry and side == 0 and pose not in ("idle", "flick", "back", "turn", "sulk", "look", "drop")
            if articulated:
                values.update(hold=0, quill=0, left=0, right=0)
            im = surface.render(side, values, res, self.sleeves.torso if articulated else None)
            dest = surface.rect()
            self.last_frame = ("depleted-" if dry else "") + ("front", "profile", "back")[side]
        else:
            if self.skin == "crosspet":
                key = crosspet_frame(pose, age, blink, kind, self.costume, datetime.now().hour, self.edge)
                if self.edge_peek:
                    key = "edge_left_peek" if self.edge_peek < 0 else "edge_right_peek"
            else:
                key = classic_frame(pose, age)
            self.last_frame = key
            im = resized(key, round(factor * 262))
            h = 224 if self.skin == "crosspet" else 215
            w = im.width() * h / im.height()
            p.translate(0, 222)
            p.rotate(.38 * q.head + .72 * q.body)
            p.translate(0, -222)
            dest = QRectF(-w / 2, 241 - h, w, h)
        self.hit_art = (im, p.worldTransform().inverted()[0], dest, side, surface)
        p.drawImage(dest, im)
        if dry:
            paint_empty(p, pose, age, q, surface, side, reduced)
        elif self.skin in ("longlong","live2d") and side == 0:
            if articulated:
                self.sleeves.draw(p, pose, t, age, q)
            if age >= .18 or reduced:
                p.save()
                opacity = 1 if reduced else clamp((age-.18)*9,0,1)
                if self.live:
                    opacity *= clamp((51-angle)/28,0,1)
                p.setOpacity(opacity)
                accessory(p, pose, t, age, q)
                p.restore()
        self.hit_games.clear()
        if pose in playtime.EXTRA and self.manual is None and (not self.live or angle < 51):
            p.save()
            if not reduced:
                p.setOpacity(clamp((age-.08)*5.,0,1) * (clamp((51-angle)/22,0,1) if self.live else 1))
            playtime.paint(p,pose,t,age,q,side == 0 and self.skin in ("live2d","longlong"),self.hit_games)
            p.restore()
        p.restore()
        self.hit_cloud = None
        if (self.friend and pose!="wipe") or pose in ("cloud", "rain", "share"):
            p.save()
            cloud_x = q.cloud_x - (22 if pose != "share" else 3)
            p.translate(cloud_x, q.cloud_y)
            self.hit_cloud = p.worldTransform().inverted()[0]
            cloud(p, 0, 0, t, pose == "cloud")
            p.restore()
        paint(p, "pat" if pose == "empty_pat" else pose, t, age, q)
        p.restore()
