"""Interactive props in the same coordinate space as the animated shoulders."""
from math import atan2, cos, degrees, sin, pi

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QLinearGradient, QRadialGradient, QPainterPath, QPolygonF
from .face import NoPen, NoBrush, ink, oval, star, curve

GAMES = ("angling", "airmail", "soap", "sneeze")
TEMPERS = ("huff", "hot", "cool")
LEDGE = ("ledge_hold", "ledge_up", "ledge_left", "ledge_right", "ledge_sleep")
EXTRA = GAMES + TEMPERS + LEDGE + ("sip", "steps", "catch", "sock", "mail", "pop")
LENGTH = {"angling": 8.6, "airmail": 7., "soap": 7.5, "sneeze": 4.4}
ANSWERS = {"angling": "reel", "airmail": "retrieve", "soap": "burst", "sneeze": "pat"}
OUTCOMES = {"retrieve": "mail", "burst": "pop"}


def ease(x):
    x = max(0., min(1., x))
    return x*x*(3-2*x)


def bite(age):
    return 1.9 < age < 3.45 or 5.45 < age < 7.25


def float_point(age):
    return 106 + 7*sin(2.8*age), 204 + (6*sin(15*age) if bite(age) else 2.5*sin(5*age))


ROUTE = ((-4,192), (42,166), (104,103), (91,49), (13,26), (-84,48),
         (-112,111), (-83,175), (3,205), (100,182), (96,131), (42,166), (19,201))


def flight(age):
    # Catmull-Rom position and tangent. The nose follows the actual path,
    # including the banking turns at either side of the character.
    progress = min(len(ROUTE)-3.001,max(0.,(age-.56)*1.6))
    index = int(progress)
    f = progress-index
    def channel(a,b,c,d):
        v, k, j = c-a, 2*a-5*b+4*c-d, 3*(b-c)+d-a
        return b+.5*f*(v+f*(k+f*j)), .5*v+f*(k+1.5*f*j)
    (x,dx),(y,dy) = [channel(*values) for values in zip(*ROUTE[index:index+4])]
    return x,y,degrees(atan2(dy,dx))


def bubbles(age):
    for i in range(4):
        phase = (age*.31 + i*.25) % 1
        yield (43+63*sin(phase*pi*.69)+8*sin(age*2.6+i),
               150-phase*129, (12+3*(i%2))*min(1.,phase*9,(1-phase)*9))


def grips(pose, side, t, age):
    if pose == "sip":
        return side*14, 181-20*ease((age-.35)/.7)*(1-ease((age-3)/.65)) + sin(3*t)
    if pose in ("catch", "sock", "cool", "mail"):
        return side*19, 186 + 1.7*sin(3.8*t)
    if pose == "angling":
        return (41, 172+2*sin(2.8*age)) if side > 0 else (-10, 180)
    if pose in ("airmail", "soap"):
        return (42, 168-5*sin(3*t)) if side > 0 else (-32, 187+3*cos(3*t))
    if pose in ("huff", "hot"):
        return (side*6, 179 + side*3 + 2*sin(5*t))
    if pose in LEDGE:
        return (side*25, 181 if pose!="ledge_up" else 166 + side*5*sin(4*t))
    if pose == "sneeze":
        return (side*9, 174-3*sin(4*age))
    return side*43, 168 + (16 if pose=="steps" else 9)*sin(t*5+side)


def _parcel(p, t, age, pose):
    from .effects import hands
    p.save()
    _, y = grips(pose, 1, t, age)
    p.translate(0, y-4)
    outline=ink("#635381", 1.25)
    if pose == "sip":
        for i in range(3):
            v=(age*.74+i/3)%1
            curve(p, ink(QColor(152,183,210,int(200*(1-v))),1.5),
                  -8+8*i,-11-15*v,-5+8*i,-14-15*v,-9+8*i,-18-15*v)
        p.setPen(outline)
        p.setBrush(NoBrush)
        p.drawEllipse(QPointF(12,.3), 7,6)
        grad = QLinearGradient(-14,0,13,0)
        for f, c in ((0,"#9fc9ea"),(.35,"#ecfbff"),(1,"#95bfeb")):
            grad.setColorAt(f,QColor(c))
        p.setBrush(grad)
        p.drawRoundedRect(QRectF(-14,-9,28,23),6,6)
        oval(p,0,-7.5,13.4,3.7,"#f6fdff",outline)
        oval(p,0,-7.3,11.2,2.2,"#78bede")
        star(p,-1,4.2,6,"#fff4b6",5,0,ink("#a58a71",.8),.55)
        hands(p,13,5)
    elif pose == "cool":
        p.setPen(ink("#4889ac",1.15))
        p.setBrush(QColor("#c3f1fc"))
        p.drawRoundedRect(QRectF(-19,-9,38,22),7,7)
        for a in range(3):
            dx,dy = 7*cos(a*pi/3),7*sin(a*pi/3)
            p.drawLine(QPointF(-dx,2-dy),QPointF(dx,2+dy))
        star(p,13,-5,4,"#ffffff")
        hands(p,18,4)
    elif pose == "mail":
        p.setPen(outline)
        p.setBrush(QColor("#fff6df"))
        p.drawRoundedRect(QRectF(-19,-10,38,25),3,3)
        p.drawPolyline(QPolygonF([QPointF(-18,-9),QPointF(0,5),QPointF(18,-9)]))
        from .rig import heart
        heart(p,0,4,5.5)
        hands(p,18,6)
    elif pose == "sock":
        p.rotate(8*sin(t*5))
        p.setPen(outline)
        p.setBrush(QColor("#fffafd"))
        p.drawRoundedRect(QRectF(-6,-14,17,30),5,5)
        p.drawRoundedRect(QRectF(-17,4,28,13),6,6)
        p.setBrush(QColor("#d6c1fa"))
        p.drawRoundedRect(QRectF(-8,-14,21,7),3,3)
        star(p,2,-1,4,"#b997e7")
        hands(p,13,6)
    else:
        p.rotate(6*sin(t*8))
        p.setPen(ink("#a65e62",1.15))
        p.setBrush(QColor("#ffb674"))
        p.drawPolygon(QPolygonF([QPointF(11,0),QPointF(24,-11),QPointF(21,0),QPointF(25,11)]))
        oval(p,0,0,17,10,"#ffd08a",ink("#ab6568",1.3))
        oval(p,-9,-1,2.3,2.8,"#594068")
        oval(p,-9,-2,.9,.9,"#ffffff")
        curve(p,ink("#d28265",1.3),5,-3,13,0,5,4)
        hands(p,15,6)
    p.restore()


def _heat(p, pose, age, t, q, front):
    rage = pose == "hot"
    if front:
        p.save()
        p.translate(0,116 + q.nod*.35)
        p.rotate(q.head*.7)
        p.scale(1,.50)
        for side in (-1, 1):
            shade = QRadialGradient(side*27,30,26 if rage else 20)
            shade.setColorAt(0,QColor(255,78,79,117 if rage else 73))
            shade.setColorAt(1,QColor(255,86,136,0))
            oval(p,side*27,30,28,28,shade)
        p.restore()
    if rage:
        for side in (-1,1):
            for i in range(3):
                f=(t*.9+i/3)%1
                r=3+8*f
                pos=QPointF(side*(69+13*f+3*sin(7*t+i)),77-50*f)
                oval(p,pos.x(),pos.y(),r,r*.86,QColor(255,253,249,int(220*(1-f))),
                     ink(QColor(204,151,185,int(148*(1-f))),1))
    p.save()
    p.translate(-72,73+3*sin(t*4.5))
    p.rotate(-12+6*sin(age*7))
    p.scale(1.2 if rage else .9,1.2 if rage else .9)
    for _ in range(4):
        for c,width in (("#fffafa",5.8),("#db4559" if rage else "#e57b61",2.75)):
            curve(p,ink(c,width),-9,-2,-2,-2,-2,-9)
        p.rotate(90)
    p.restore()


def paint(p, pose, t, age, q, front, hits):
    """Interactive hit regions and artwork use one transform and one playhead."""
    if pose not in EXTRA or pose in LEDGE:
        return
    def hit(x, y, radius, event):
        hits.append((p.worldTransform().inverted()[0],x,y,radius,event))
    p.save()
    if pose in ("sip","cool","catch","sock","mail") and front:
        _parcel(p,t,age,pose)
    elif pose in ("huff","hot"):
        _heat(p,pose,age,t,q,front)
    elif pose == "steps":
        for i in range(4):
            f=(t*.55+i/4)%1
            x=(1 if i%2 else -1)*(65+36*f)
            y=231-27*f
            p.save()
            p.setOpacity(sin(f*pi))
            p.translate(x,y)
            p.rotate(27 if x>0 else -27)
            oval(p,0,0,6,4.6,"#ffaec1",ink("#fffaf8",1.2))
            for j in (-1,0,1):
                oval(p,j*4.8,-7+abs(j)*1.7,2,2.5,"#ffc5cf",ink("#fffaf8",.8))
            p.restore()
    elif pose == "angling":
        x,y=float_point(age)
        _,grip=grips(pose,1,t,age)
        bend=5*sin(15*age) if bite(age) else 2*sin(age*2.8)
        for c,w in (("#5f496e",4.4),("#f7c579",2.4)):
            curve(p,ink(c,w),40,grip,86,94,109,106+bend)
        curve(p,ink("#8b82a9",1.3),109,106+bend,115,148,x,y-6)
        for i in range(2):
            f=(age*.83+.5*i)%1
            p.setPen(ink(QColor(148,208,254,int(235*(1-f))),2.1))
            p.setBrush(NoBrush)
            p.drawEllipse(QPointF(x,208),9+22*f,2+7*f)
        oval(p,x,y,6,8,"#ff9677",ink("#915866",1.2))
        oval(p,x,y+3,5.6,4.6,"#fff5df")
        if bite(age):
            star(p,x+8,y-16,7+1.5*sin(10*t),"#ffe993",stroke=ink("#c08a46",1.1))
            star(p,x-11,y-8,4,"#fffada")
        hit(x,y,21,"reel")
    elif pose == "airmail":
        x,y,angle=flight(age)
        hit(x,y,24,"retrieve")
        p.setPen(ink("#9585c2",1))
        for n in range(1,10):
            px,py,_=flight(max(0,age-.033*n))
            oval(p,px,py,1.9-.12*n,1.9-.12*n,QColor(166,143,205,255-23*n))
        p.translate(x,y)
        p.rotate(angle)
        p.setPen(ink("#66629a",1.3))
        p.setBrush(QColor("#f6faff"))
        p.drawPolygon(QPolygonF([QPointF(-16,-10),QPointF(21,-2),QPointF(-9,10),QPointF(-5,0)]))
        p.setBrush(QColor("#b3c6fb"))
        p.drawPolygon(QPolygonF([QPointF(-5,0),QPointF(20,-2),QPointF(-9,10)]))
        star(p,-5,-4,2.7,"#f6bb6a")
    elif pose == "soap":
        p.setBrush(NoBrush)
        p.setPen(ink("#bc85a8",3))
        p.drawLine(QPointF(41,168),QPointF(42,151))
        p.drawEllipse(QPointF(43,145),7,7)
        for x,y,r in bubbles(age):
            if r<1:
                continue
            g=QLinearGradient(x-r,y-r,x+r,y+r)
            for k,color in ((0,"#b1ddff"),(.38,"#8ffefdfd"),(.77,"#bae9ff"),(1,"#fdcce9")):
                g.setColorAt(k,QColor(color))
            oval(p,x,y,r,r,g,ink("#8db6dc",1.25))
            oval(p,x-r*.28,y-r*.4,r*.27,r*.17,"#ffffff")
            hit(x,y,max(12,r+3),"burst")
    elif pose in ("pop","sneeze"):
        f = ((age*.86)%1) if pose=="pop" else min(1,max(0,(age-1.18)/1.36))
        for i in range(11):
            a=2*pi*i/11
            x=69+41*f*cos(a)
            y=102+51*sin(a)*f+18*f
            if pose=="sneeze":
                x=(i%2*2-1)*(53+57*f)+8*cos(a)
                y=134-41*f+26*f*sin(a)
            star(p,x,y,(7+i%4)*sin(pi*f),("#fcc6d9","#fff0ad","#abdbff")[i%3],
                 4,a+t,ink("#fffdff",.9))
    p.restore()
