"""Small hand-drawn accents that stay legible without an emoji font."""
from math import sin, cos, pi
from PySide6.QtCore import QPointF, QRectF
from PySide6.QtGui import QColor, QPainterPath, QPolygonF
from .face import star, ink, oval, curve, NoPen, NoBrush
from .motion import clamp, share_point, snack_pose


def paint(p, pose, t, age, q):
    from .rig import heart
    p.save()
    if pose in ("pat", "pet", "hug", "forgive", "share", "snack", "wink"):
        for i in range(4):
            k = (t * .61 + .27 * i) % 1
            x = (-1 if i % 2 else 1) * (70 + 18 * k + 6 * sin(4 * t + i))
            heart(p, x, 110 - 83 * k, (8 + i) * sin(k * pi), "#ff88ae" if i < 2 else "#c293fa")
    elif pose in ("done", "proud", "wake", "draw", "wing", "stretch", "catch", "mail"):
        for i in range(10):
            k = (t * .74 + i * .17) % 1
            x = (-1 if i % 2 else 1) * (72 + 12 * cos(i) + 36 * k)
            y = 36 + (i % 5) * 31 - 21 * k
            star(p, x, y, (7 + i % 4) * sin(pi * k), ("#ffd273", "#9fdbef", "#ffa2bc")[i % 3],
                 4, .48 * sin(i + 2 * t), ink("#fffdfa", 1.25))
    elif pose == "dizzy":
        for i in range(4):
            a = 4.7 * t + i * pi / 2
            star(p, 68 * cos(a), 37 + 13 * sin(a), 9, "#ffdf72", 5, t, ink("#ac7f60", 1.35))
    elif pose in ("sleep", "yawn", "ledge_sleep"):
        for i in range(3):
            k = (t * .32 + .333 * i) % 1
            p.save()
            p.translate(60 + 39 * k, 105 - 72 * k)
            p.rotate(12 * sin(3 * t + i))
            p.setOpacity(min(1, sin(pi * k) * 1.7))
            r = 3 + k * 4.5
            z = QPainterPath(QPointF(-r, -r))
            z.lineTo(r, -r)
            z.lineTo(-r, r)
            z.lineTo(r, r)
            p.setPen(ink("#fffaff", 5.6))
            p.drawPath(z)
            p.setPen(ink("#8e77c1", 3))
            p.drawPath(z)
            p.restore()
    elif pose == "hum":
        for i in range(3):
            k = (.5 * t + i / 3) % 1
            x, y = 74 + 18 * sin(pi * k), 136 - 114 * k
            c = ("#a378d4", "#639fbe", "#e683a6")[i]
            p.save()
            p.setOpacity(min(1, 1.5 * sin(pi * k)))
            p.setPen(ink(c, 2.8))
            p.drawLine(QPointF(x, y), QPointF(x + 2, y - 14))
            curve(p, ink(c, 3), x + 2, y - 14, x + 5, y - 11, x + 8, y - 10)
            oval(p, x - 3, y, 4.6, 3.4, c)
            p.restore()
    elif pose in ("think", "ask", "peek", "search", "delegate"):
        x, y = 86, 67 + 4 * sin(t * 3)
        for dx, dy, r in ((-20, 25, 2.6), (-14, 17, 4), (0, 0, 16)):
            oval(p, x + dx, y + dy, r, r, "#fffcff", ink("#a795ce", 1.1))
        if pose in ("ask", "peek"):
            curve(p, ink("#9062c1", 3.6), x - 5, y - 4, x - 5, y - 13, x + 10, y - 9, x + 4, y - 2)
            curve(p, ink("#9062c1", 3.6), x + 4, y - 2, x, y, x, y + 2)
            oval(p, x, y + 7, 2, 2, "#9062c1")
        elif pose == "search":
            star(p, x, y, 10, "#ffd680", 4, .3 * t, ink("#bf874d", 1))
        else:
            for i in range(3):
                oval(p, x - 7 + 7 * i, y - 3 * max(0, sin(6 * t - i * 1.35)), 2.4, 2.4, "#9678c5")
    elif pose == "rain":
        for i in range(3):
            k = (t * .91 + i / 3) % 1
            x, y = q.cloud_x - 22 + (i - 1) * 11, q.cloud_y + 17 + k * 62
            oval(p, x, y, 2.25, 4.6, "#87d5fa", ink("#729ad6", 1))
    elif pose in ("multi", "swamped"):
        for i in range(2 if pose == "multi" else 3):
            p.save()
            p.translate(94 - 188 * (i % 2), 105 + i * 18 + 4 * sin(6 * t + i * 2))
            p.rotate(10 if not i % 2 else -10)
            p.setPen(ink("#8b7dbb", 1.5))
            p.setBrush(QColor("#fffaff"))
            p.drawRoundedRect(QRectF(-14, -11, 28, 20), 4, 4)
            for j in range(2):
                p.setPen(ink("#87c8c2" if i == 0 else "#bca7e7", 2.4))
                p.drawLine(QPointF(-8, -4 + j * 7), QPointF(3 + 4 * sin(t * 5 + j), -4 + j * 7))
            p.restore()
    elif pose in ("tail", "horn", "boop", "combo", "lift", "drop", "oops"):
        for i in range(3):
            x, y = (108, 162) if pose == "tail" else (72, 49)
            a = (i - 1) * .64 - .65
            k = 1 + .14 * sin(8 * t)
            for c, w in (("#fff9ec", 5.5), ("#ee9c53", 3.2)):
                p.setPen(ink(c, w))
                p.drawLine(QPointF(x + 6 * cos(a), y + 6 * sin(a)),
                           QPointF(x + 17 * k * cos(a), y + 17 * k * sin(a)))
    elif pose in ("wave", "wake", "flick"):
        for i in range(2):
            x, y = 87 + 11 * i, 86 - 20 * i
            size = 4.3 + 2.7 * sin(t * 3 + i * 2.7)
            star(p, x, y, size, "#ffdb86" if not i else "#c8aeff", stroke=ink("#ffffff", .9))
    p.restore()



def book(p, t, turn=True):
    for side in (-1, 1):
        p.save()
        p.scale(side, 1)
        for shift, fill in ((-3, "#fffaf5"), (0, "#eee9fb")):
            cover = QPainterPath(QPointF(0, -10+shift))
            cover.quadTo(8, -17+shift, 28, -17+shift)
            cover.lineTo(30, 12+shift)
            cover.quadTo(11, 12+shift, 0, 18+shift)
            cover.closeSubpath()
            p.setPen(ink("#706680", 1.15))
            p.setBrush(QColor(fill))
            p.drawPath(cover)
        curve(p, ink("#b3a6d1", .9), 2, 14, 12, 9, 28, 9)
        star(p, 15, -3, 5.1, "#faf9ff", 4, .2, ink("#ada1c8", .82))
        p.restore()
    if turn:
        progress = t % 2.8
        if progress < .78:
            x = cos(progress * pi / .78)
            h = sin(progress * pi / .78)
            leaf = QPainterPath(QPointF(0, -11))
            leaf.quadTo(8*x, -17-11*h, 25*x, -18-9*h)
            leaf.lineTo(25*x, 11-7*h)
            leaf.quadTo(8*x, 11-7*h, 0, 17)
            p.setPen(ink("#9e8faf", 1))
            p.setBrush(QColor("#fffdf8"))
            p.drawPath(leaf)


def hands(p, spread, y, sides=(-1, 1)):
    for side in sides:
        p.save()
        p.translate(spread*side, y)
        p.scale(side, 1)
        hand = QPainterPath(QPointF(4.4, -2))
        hand.cubicTo(1,-9, -7,-3, -5,.9)
        hand.cubicTo(-4,4, 1,6, 4,2.8)
        hand.quadTo(6,1, 4.4,-2)
        p.setBrush(QColor("#ffede9"))
        p.setPen(ink("#654755", 1.06))
        p.drawPath(hand)
        for dx in (-2,0):
            p.setPen(ink("#dfadac",.71))
            p.drawLine(QPointF(dx, 2.8), QPointF(dx-.72, 1.3))
        p.restore()


def accessory(p, pose, t, age, q):
    p.save()
    p.translate(0, 182 + q.nod * .15 + 1.4 * sin(3.6*t))
    outline = ink("#69617e", 1.22)
    if pose in ("read", "write", "compact"):
        p.rotate(sin(t*2.4)*2)
        book(p, t, pose == "read")
        hands(p, 27, 1.7, (-1,) if pose == "write" else (-1,1))
        if pose == "write":
            p.translate(19+4*sin(4*t), 4+2.8*cos(7*t))
            p.rotate(-7+8*sin(5*t))
            nib = QPainterPath(QPointF(0,0))
            nib.lineTo(2,-10)
            nib.cubicTo(3,-24, 19,-26, 22,-34)
            nib.cubicTo(20,-9, 11,-11, 0,0)
            p.setBrush(QColor("#d6caef"))
            p.setPen(ink("#69617e", 1.1))
            p.drawPath(nib)
            curve(p, ink("#776591", 1.35), -3, 6, 7, -15, 17, -24)
            oval(p, 3, -4, 4.5, 4.8, "#ffebe4", ink("#725569", .98))
    elif pose in ("run", "test", "multi", "swamped"):
        p.setPen(outline)
        p.setBrush(QColor("#ebe8f8"))
        p.drawRoundedRect(QRectF(-33, -18, 66, 34), 4, 4)
        p.setBrush(QColor("#565573"))
        p.drawRoundedRect(QRectF(-29, -14, 58, 26), 2.6, 2.6)
        p.setBrush(QColor("#cfcae7"))
        p.drawRoundedRect(QRectF(-37, 14, 74, 5), 2, 2)
        if pose == "test":
            for i in range(3):
                x = -17 + i * 17
                oval(p, x, -2, 5.3, 5.3, "#847fa0")
                if t % 2.3 > .5*i:
                    p.setPen(ink("#a4ecd6", 2))
                    p.drawPolyline(QPolygonF([QPointF(x-3,-2),QPointF(x-.4,.5),QPointF(x+3,-4)]))
        else:
            for j in range(3):
                p.setPen(ink(("#aae2e0", "#e6c6ec", "#feebc0")[j], 2))
                p.drawLine(QPointF(-23+5*j, -8+7*j), QPointF(-9+27*((t*.9 + .39*j)%1),-8+7*j))
        hands(p, 32, 3)
    elif pose == "draw":
        oval(p, -3, 1, 28, 19, "#fff4e9", outline)
        for i, c in enumerate(("#e8819e", "#ffd896", "#92ccb4", "#76adf0", "#b686db")):
            a = i * .83 - 1.2
            oval(p, -4 - 19*cos(a), -11*sin(a), 4.5, 3.4, c)
        p.translate(6+sin(t*4)*8, -6+cos(t*3)*5)
        p.setPen(ink("#866c5c", 4.2))
        p.drawLine(QPointF(0,0), QPointF(29,-21))
        oval(p, -3, 2, 5, 3.2, "#be9ae7", outline)
        hands(p, 12, -8, (1,))
    elif pose == "search":
        p.translate(45+7*sin(t*2.6), -42+5*cos(t*3))
        p.rotate(6*sin(t*2.8))
        p.setPen(ink("#716482", 6))
        p.drawLine(QPointF(10, 10), QPointF(24, 24))
        oval(p, 0, 0, 15, 15, QColor(217, 237, 255, 93), ink("#86769c", 3))
        curve(p, ink("#ffffff", 2), -10,-2,-10,-9,-2,-10)
    elif pose == "tea":
        p.translate(0,-8-7*max(0,sin(t*2)))
        oval(p, 14,-1,7,7,"#f5edf8",outline)
        cup = QPainterPath(QPointF(-16,-8))
        cup.cubicTo(-16,19, 16,19, 16,-8)
        p.setPen(outline)
        p.setBrush(QColor("#f8f6ff"))
        p.drawPath(cup)
        oval(p,0,-8,16,4,"#cf9877",outline)
        star(p,0,3,4,"#b09cd5")
        hands(p,15,4)
        for i in (-1,1):
            k = (t * .65 + i*.23) % 1
            curve(p, ink(QColor(154,125,149,int(180*(1-k))),1.3), 4*i,-15-13*k,
                  4*i+4,-21-13*k,4*i,-24-13*k)
    elif pose in ("snack", "share"):
        if pose == "share":
            x, y = share_point(age)
            p.translate(x, y - 182)
            size = .64 - .16 * clamp((age - 1.2)*6,0,1)
        else:
            y, size = snack_pose(age)
            p.translate(0, y - 182)
        p.rotate(-7+6*sin(t*3))
        p.scale(size, size)
        for y,c in ((5,"#bdd88d"),(1,"#fff4df"),(-4,"#d6eda6")):
            oval(p,0,y,16.5,7.1,c,ink("#77815a",1.05))
        star(p,-6,-6,3.2,"#ffffea")
        if pose == "share" and 1.17 < age < 1.76:
            k = (age - 1.17) / .59
            for i in range(3):
                oval(p, -15 - (i+1)*8*k, 21*k*k - 15*sin((.6+.2*i)*k*pi) + 4*i,
                     1.9*(1-k), 2.4*(1-k), "#bdd88d")
    elif pose == "sleep":
        p.translate(0, 8)
        p.rotate(-9)
        star(p, 0, 0, 34, "#e5dbfb", 5, 0, ink("#8d7eab", 1.35), .69)
        for i in (-1,1):
            curve(p,ink("#806794",1.6),i*8-3,-2,i*8,3,i*8+3,-2)
        curve(p,ink("#ad80a0",1.3),-2,4,0,6,2,4)
        hands(p,24,0)
    elif pose == "proud":
        p.translate(-7,-137+2*cos(4*t))
        p.rotate(-8)
        p.setPen(ink("#b08452",1.3))
        p.setBrush(QColor("#ffe5a3"))
        p.drawPolygon(QPolygonF([QPointF(x,y) for x,y in
                      ((-15,6),(-19,-10),(-8,-3),(0,-16),(8,-3),(19,-10),(15,6))]))
        oval(p,0,0,3.5,4,"#bb92e1",ink("#fff7e2",1))
    p.restore()
