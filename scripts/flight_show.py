"""Render the flight demo with the shipping model, synthetic scenery and no desktop data."""
from math import sin, cos, pi
from pathlib import Path
import wave

from stage_show import (QApplication, QLinearGradient, QRadialGradient, QColor, QPointF, QPen,
                        QRectF, Qt, MEDIA, INK, PLUM, MUTED, actor, canvas, configure, encode,
                        painter, txt, star, paint_pet)
from dragon_companion.choreography import plan, smooth
from dragon_companion import babble, speech

SIZE, FPS, DURATION = (1080, 418), 30, 10
LEGS = [plan([{"pose":"flight", "direction":side, "distance":310}])[0] for side in ("left","right")]


def frame(rig, t):
    width,height = SIZE
    leg = int(t//5)%2
    age = t%5
    cue = LEGS[leg]
    rig.cue = cue if age < cue.seconds else None
    u = smooth((age-.65)/(cue.seconds-1.48))
    arc = sin(pi*smooth((age-.32)/(cue.seconds-.75)))
    x = 877-310*u if not leg else 567+310*u
    y = 70-62*arc
    out = canvas(*SIZE)
    with painter(out) as p:
        g = QLinearGradient(0,0,width,height)
        for at,c in ((0,"#fffbf4"),(.28,"#f8f3ff"),(.6,"#dfd9fa"),(1.,"#c5d4f9")):
            g.setColorAt(at,QColor(c))
        p.fillRect(QRectF(0,0,width,height),g)
        halo = QRadialGradient(x,y+160,235)
        halo.setColorAt(0,QColor(255,255,255,210))
        halo.setColorAt(1,QColor(255,255,255,0))
        p.fillRect(QRectF(0,0,width,height),halo)
        p.setPen(Qt.NoPen)
        for i,(cx,cy,r) in enumerate(((408,481,89),(551,493,137),(681,485,96),(792,498,128),
                                      (942,468,120),(1067,449,142),(1137,72,98))):
            p.setBrush(QColor(255,255,255,92))
            p.drawEllipse(QPointF(cx+7*sin(t*pi*.4+i),cy),r,r)
        for i in range(15):
            f = i/14
            p.setBrush(QColor(255,255,255,207))
            p.drawEllipse(QPointF(491+443*f,286-93*sin(pi*f)),3,3)
        for i,(sx,sy,r) in enumerate(((356,80,9),(390,61,4),(550,59,8),(981,66,11),
                                      (463,133,5),(764,334,7),(1023,254,7),(441,325,9))):
            c = ("#f1b66a","#aa8bd9","#ffffff")[i%3]
            star(p,sx,sy,r*(.87+.18*sin(pi*.8*t+i)),c,twist=.14*sin(t*pi*.4+i))
        txt(p,57,67,310,32,"DRAGON COMPANION",16,PLUM,700,space=2.6,latin=True)
        txt(p,51,105,246,102,"龙龙",86,INK,800,space=1.2)
        txt(p,258,148,105,49,"3.1",33,PLUM,700,latin=True)
        txt(p,57,230,354,55,"借点风，去你那边。",34,INK,700)
        txt(p,59,309,343,34,"陪我一会儿   /   飞行与表演",19,MUTED,500)
        paint_pet(p,rig,x,y,1.35,"flight" if rig.cue else ("wink" if not leg else "wave"),
                  20+t,age if rig.cue else age-cue.seconds,speak=False)
    return out


def main():
    app=QApplication([])
    configure()
    encode(MEDIA/"flight.webp",FPS,FPS*DURATION,SIZE,frame,
           ["-codec:v","libwebp_anim","-pix_fmt","bgra","-quality","85","-compression_level","5","-loop","0"])
    # Only use the procedural voice; no real user's voice, account or messages.
    with wave.open(str(MEDIA/"bubbles.wav"),"wb") as file:
        file.setparams((1,2,babble.RATE,0,"NONE","NONE"))
        for voice in ("dragon","cloud"):
            file.writeframes(babble.render("翅膀准备好了。去哪边呀？", speech.options({"voice":voice})))
            file.writeframes(bytes(babble.RATE))


if __name__=="__main__":
    main()
