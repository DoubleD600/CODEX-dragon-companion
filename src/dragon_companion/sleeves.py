"""Shoulder pivots, sleeves and hands for the front view, in the supplied art's units."""
from math import atan2, degrees, hypot, sin, cos

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QImage, QLinearGradient, QPainter, QPainterPath, QPainterPathStroker

from .face import ink, oval
from .playtime import EXTRA, grips
from .motion import clamp, share_point, snack_pose

UNIT = 224 / 1136
HINGE = ((398, 909), (602, 909))
PALM = ((305, 1038), (701, 1038))


def outlines():
    l = QPainterPath(QPointF(418, 918))
    l.quadTo(408, 908, 384, 894)
    l.cubicTo(379, 877, 359, 899, 358, 910)
    l.cubicTo(354, 916, 308, 943, 289, 955)
    l.quadTo(277, 960, 298, 999)
    l.cubicTo(271, 1014, 251, 1053, 287, 1062)
    l.quadTo(305, 1069, 311, 1060)
    l.quadTo(319, 1069, 329, 1054)
    l.quadTo(342, 1048, 343, 1032)
    l.lineTo(352, 1019)
    l.lineTo(362, 1030)
    l.lineTo(390, 993)
    l.quadTo(383, 971, 404, 967)
    l.quadTo(408, 958, 414, 959)
    l.lineTo(417, 942)
    l.closeSubpath()
    r = QPainterPath(QPointF(581, 920))
    r.quadTo(604, 900, 622, 899)
    r.cubicTo(632, 866, 648, 902, 654, 920)
    r.cubicTo(661, 931, 715, 947, 729, 959)
    r.quadTo(728, 983, 714, 1004)
    r.cubicTo(745, 1028, 750, 1059, 719, 1064)
    r.quadTo(714, 1067, 699, 1061)
    r.cubicTo(690, 1068, 687, 1058, 675, 1051)
    r.lineTo(664, 1033)
    r.lineTo(654, 1017)
    r.lineTo(639, 1036)
    r.lineTo(607, 995)
    r.quadTo(613, 979, 594, 967)
    r.lineTo(585, 956)
    r.closeSubpath()
    return l, r


def prepare(front):
    """Assemble the occluded hair and bodice only for gestures that raise an arm."""
    base = front.copy()
    arms = []
    for index, path in enumerate(outlines()):
        x, y = HINGE[index]
        arm = QImage(362, 362, front.format())
        arm.fill(Qt.GlobalColor.transparent)
        paint = QPainter(arm)
        paint.setRenderHint(QPainter.RenderHint.Antialiasing)
        paint.translate(181 - x, 181 - y)
        paint.setClipPath(path)
        paint.drawImage(0, 128, front)
        paint.setClipping(False)
        paint.setPen(ink("#443957", 2.6))
        paint.setBrush(Qt.BrushStyle.NoBrush)
        paint.drawPath(path)
        paint.end()
        arms.append(arm.scaledToWidth(182, Qt.TransformationMode.SmoothTransformation))
        p = QPainter(base)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.translate(0, -128)
        stroker = QPainterPathStroker()
        stroker.setWidth(13)
        gap = path.united(stroker.createStroke(path))
        p.setClipPath(gap)
        grad = QLinearGradient(0, 884, 0, 1070)
        grad.setColorAt(0, QColor("#c1b8e3"))
        grad.setColorAt(.59, QColor("#d7cef1"))
        grad.setColorAt(1, QColor("#c0b6df"))
        p.fillPath(gap, grad)
        if index:
            p.translate(1000, 0)
            p.scale(-1, 1)
        # The white bodice and wing only become visible behind lifted sleeves.
        skirt = QPainterPath(QPointF(417, 919))
        skirt.quadTo(410, 976, 384, 1002)
        skirt.quadTo(332, 1031, 279, 1102)
        skirt.lineTo(460, 1102)
        skirt.lineTo(460, 864)
        skirt.closeSubpath()
        p.setPen(ink("#554769", 3.5))
        p.setBrush(QColor("#f5f2fc"))
        p.drawPath(skirt)
        hair = QPainterPath(QPointF(260, 992))
        hair.cubicTo(269, 956, 320, 959, 332, 971)
        hair.quadTo(354, 934, 373, 933)
        hair.quadTo(378, 922, 377, 885)
        hair.lineTo(259, 899)
        hair.closeSubpath()
        p.setBrush(QColor("#c3bde9"))
        p.setPen(ink("#5f5477", 3))
        p.drawPath(hair)
        p.setPen(ink("#aa9fd4", 1.8))
        p.setBrush(Qt.BrushStyle.NoBrush)
        detail = QPainterPath(QPointF(330,948))
        detail.cubicTo(309,982, 278,1031, 314,1063)
        p.drawPath(detail)
        arm_top = QPainterPath(QPointF(390,881))
        arm_top.quadTo(376,903,380,927)
        arm_top.cubicTo(386,951,416,944,417,913)
        arm_top.lineTo(430,873)
        p.setPen(ink("#674855", 3))
        p.setBrush(QColor("#fff0ec"))
        p.drawPath(arm_top)
        p.end()
    return base, arms


def target(pose, side, t, age):
    """Hand positions use the same local anchors as the book, snack and cup."""
    if pose in EXTRA:
        return grips(pose,side,t,age)
    a = sin(t * 4 + side)
    if pose in ("wave", "wink", "delegate", "wake") and side > 0:
        return 47 + 4*cos(t*8), 146 + 7*sin(t*8)
    if pose in ("done", "proud", "stretch", "wing"):
        return side*(47+3*a), 151+7*sin(t*4 + (0 if pose=="done" else side))
    if pose in ("oops", "horn", "combo", "tail", "dizzy", "lift"):
        return side * (43+5*a), 158+5*sin(7*t)
    if pose in ("pat", "pet", "hug", "forgive", "full", "yawn"):
        return side * (7 + 1.7*a), 177 + 1.5*cos(t*4)
    if pose in ("think", "ask", "boop", "peek") and side>0:
        return 5 + a, 151 + cos(t*3)
    if pose == "sleep":
        return side * 25, 191
    if pose in ("read", "write", "compact"):
        if side > 0 and pose == "write":
            return 22+4*sin(t*4), 182+3*cos(t*7)
        return side * 27.5, 185 + 1.8*a
    if pose in ("run", "test", "multi", "swamped"):
        return side * 29, 183 + 2.2*sin(t*9+side)
    if pose == "draw":
        return (-23, 183) if side<0 else (18+7*sin(t*4), 171+4*cos(t*3))
    if pose == "search" and side>0:
        return 60+6*sin(t*2.6), 158+3*cos(t*3)
    if pose == "gift":
        return side * 21, 187 + 1.4 * sin(t * 3.6)
    if pose == "tea":
        return 14*side, 180-7*max(0,sin(t*2))
    if pose == "snack":
        y, size = snack_pose(age)
        return (16 * size + 1) * side, y + 4 * size
    if pose == "share" and side<0:
        x, y = share_point(age)
        return x + 9, y + 3
    if pose in ("cloud", "rain") and side<0:
        return -49, 159+3*a
    if pose == "hum":
        return side * (36+11*a), 167+16*cos(t*4+side)
    return side*39, 188


class Sleeves:
    def __init__(self, front):
        self.torso, self.arms = prepare(front)
        self.hits = []

    def draw(self, p, pose, t, age, q):
        self.hits.clear()
        for i, side in enumerate((-1,1)):
            x, y = HINGE[i]
            hx, hy = PALM[i]
            joint = QPointF((x-500)*UNIT+q.body*.14, 17+(y-168)*UNIT+sin(t*2.32)*.85)
            tx, ty = target(pose,side,t,age)
            if pose in ("read","write","compact","test","run","tea","snack","draw","search","sleep","share"):
                ty += q.nod*.15 + 1.4*sin(3.6*t)
            dest = QPointF(tx, ty)
            rest = QPointF((hx-500)*UNIT, 17+(hy-168)*UNIT)
            weight = clamp(age*5.6,0,1)
            weight = weight*weight*(3-2*weight)
            dest = rest + (dest-rest)*weight
            # The hand in front of each prop replaces the far end of its sleeve.
            # Pull the original grip just behind the prop on the same beat.
            if pose in ("read","write","compact","run","test","tea","sleep","draw","multi","swamped"):
                dest.setX(dest.x()-side*min(4.5, abs(dest.x())*.25)*weight)
            dx, dy = (dest-joint).toTuple()
            length = max(4, hypot(dx,dy))
            a = degrees(atan2(dy,dx))
            orig = degrees(atan2(hy-y,hx-x))
            p.save()
            p.translate(joint)
            p.rotate(a)
            p.scale(length/hypot(hy-y,hx-x), UNIT)
            p.rotate(-orig)
            p.scale(362/182,362/182)
            p.translate(-91,-91)
            self.hits.append((self.arms[i], p.worldTransform().inverted()[0]))
            p.drawImage(QPointF(),self.arms[i])
            p.restore()
