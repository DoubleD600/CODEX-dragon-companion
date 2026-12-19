"""Physical props bound to the exhausted drawing's two mouth corners."""
from math import pi, sin, cos, exp

from PySide6.QtCore import QPointF, QRectF
from PySide6.QtGui import QPainterPath, QLinearGradient, QColor, QPolygonF

from .face import ink, oval, curve, star, NoPen, NoBrush
from .motion import clamp


def ease(v):
    v = clamp(v, 0, 1)
    return v * v * (3 - 2 * v)


def dab(age):
    return ease((age-.24)*3) * ease((3.85-age)*3) * (.76 + .24*cos(6*age))


def bead(p, x, y, length):
    p.save()
    p.translate(x, y)
    p.scale(.94, length)
    shape = QPainterPath(QPointF(0, -4.8))
    shape.cubicTo(-.6,-2.8, -3.5,.1, -2.2,2.3)
    shape.cubicTo(-1.15,4, 1.35,4, 2.2,2.3)
    shape.cubicTo(3.35,.3,.67,-2.9,0,-4.8)
    p.setBrush(QColor("#b4ecff"))
    p.setPen(ink("#489fc4",.78))
    p.drawPath(shape)
    oval(p,-.79,.78,.72,1.06,"#ffffff")
    p.restore()


def basin(p, x, y, age):
    p.save()
    p.translate(x, y)
    edge = ink("#685b91",1.27)
    p.setPen(edge)
    p.setBrush(QColor("#d7cdf0"))
    p.drawRoundedRect(QRectF(-12, 15, 24, 5), 2.1, 2.1)
    body = QPainterPath(QPointF(-35,0))
    body.cubicTo(-28,25,26,25,35,0)
    body.closeSubpath()
    shine = QLinearGradient(-30,0,30,12)
    shine.setColorAt(0,QColor("#b6a3dc"))
    shine.setColorAt(.38,QColor("#faf9ff"))
    shine.setColorAt(1,QColor("#d6c7ee"))
    p.setBrush(shine)
    p.drawPath(body)
    oval(p,0,0,35,6,"#fffaff",edge)
    oval(p,0,1,31,4.1,"#c8effc",ink("#81bdde",.72))
    star(p,0,11.9,5.4,"#b19be4",stroke=ink("#7f6fac",.65))
    for side in (-1,1):
        curve(p,ink("#a994d5",1.1),side*8,11,side*17,11,side*22,8)
    p.restore()


def tissue(p, anchor, age):
    from .rig import cloud
    u = ease(age/.64) * ease((4.55-age)/.82)
    x = anchor.x() + 4 + 8*sin(6*age) + (1-u)*95
    y = anchor.y() - 3 + 3*cos(6*age) + (1-u)*31
    p.save()
    p.setOpacity(ease(age*6)*ease((4.75-age)*4))
    cloud(p,x+40,y-3,age,False)
    p.translate(x,y)
    p.rotate(-9+7*sin(6*age))
    p.setPen(ink("#8d7db8",1.1))
    paper = QPainterPath(QPointF(-16,-9))
    paper.quadTo(-8,-6, 4,-9)
    paper.quadTo(11,-11, 23,-6)
    paper.lineTo(20,13)
    paper.quadTo(8,10, 1,14)
    paper.lineTo(-18,10)
    paper.closeSubpath()
    p.setBrush(QColor("#fffefe"))
    p.drawPath(paper)
    curve(p,ink("#b4a6d5",.9),-15,7,4,13,18,8)
    star(p,12,3,4,"#c9b4ec")
    p.restore()
    if 3.9 < age < 5.4:
        for j in (-1,1):
            star(p,anchor.x()+j*16,anchor.y()-5,5*sin(pi*(age-3.9)/1.5),
                 "#ffe7a1",stroke=ink("#d59855",.8))


def battery(p, age):
    p.save()
    p.translate(87, 66 + 2.8*sin(3*age))
    p.rotate(14+10*sin(age*13)*exp(-age))
    p.setPen(ink("#7e577e",1.25))
    p.setBrush(QColor("#fffcfd"))
    p.drawRoundedRect(QRectF(13,-3,4,6),1,1)
    p.drawRoundedRect(QRectF(-15,-8,29,16),4,4)
    p.setPen(NoPen)
    p.setBrush(QColor("#ee8096"))
    p.drawRoundedRect(QRectF(-12,-5,2.7,10),1,1)
    p.setPen(ink("#d27188",1.9))
    p.setBrush(NoBrush)
    p.drawEllipse(QPointF(1.8,0),3.2,4.4)
    p.restore()


def paint_empty(p, pose, age, q, surface, side, reduced):
    p.save()
    try:
        if pose in ("flop", "drool") and age < 5.1:
            p.save()
            p.setOpacity(1 if reduced else ease((5.1-age)*3))
            battery(p, age)
            p.restore()
        if side == 2:
            return
        mouth = ([(422,729),(493,731)] if side == 0 else [(1054,731)])
        points = [surface.point(side, x, y) for x,y in mouth]
        if pose == "wipe":
            tissue(p, (points[0] + points[-1]) * .5, age)
            return
        if pose == "dry_feed":
            p.save()
            hair = surface.point(0, 464, 245)
            p.translate(hair.x(), hair.y() - 8 - 18 * (1-ease(age*2)))
            p.rotate(7*sin(age*3))
            for y,c in ((4,"#bed993"),(0,"#fff5d2"),(-3.5,"#daefac")):
                oval(p,0,y,13,5.8,c,ink("#788358",.98))
            star(p,-4,-5,3.1,"#ffffff")
            p.restore()
        collecting = pose == "bowl"
        y = 175 + .75 * sin(3.7*age) + 23 * (1-ease(age*2.7))
        if collecting:
            p.save()
            p.setOpacity(ease(age*5))
            basin(p,0,y,age)
            p.restore()
        if reduced:
            return
        # Begin each fall at the projected corner, including head tilt and nod.
        period = 1.16 if collecting else 2.48
        for i, point in enumerate(points):
            clock = age - .2 - i * period * .51
            if clock < 0:
                continue
            a = (clock % period) / .48
            x = point.x()
            if a < 1:
                end = y if collecting else point.y()+33
                p.save()
                p.setOpacity(ease(a*9) * (1 if collecting else ease((1-a)*3)))
                bead(p, x, point.y() + 2.1 + (end-point.y()-2.1)*a*a, .64+.52*a)
                p.restore()
            elif collecting and a < 1.82:
                b = (a-1)/.82
                p.save()
                p.setOpacity(1-b)
                oval(p,x,y+1,1+11*b,.45+2*b,NoBrush,ink("#499ecf",1))
                for sign in (-1,1):
                    oval(p,x+sign*(1+7*b),y-6*sin(pi*b),1.2,1.55,"#79ceed")
                p.restore()
    finally:
        p.restore()
