"""Render the README loop from the packaged character and synthetic actions."""
from math import sin, cos, pi
import subprocess
import sys

from render_preview import QApplication, QPainter, QImage, QLinearGradient, QColor, QPointF, QRectF, Qt
from render_preview import setup, Rig, star, root
from dragon_companion.panel import Panel

WIDTH, HEIGHT, FPS, FRAMES = 1152, 430, 18, 108
STORIES = (
    (("#ece6ff","#f1efff"), "#7654b1", "摸摸头", "……手别走。再借我两秒。", "wave", "pat"),
    (("#d5f2ef","#edf7f5"), "#347c78", "陪你开工", "小泡当书签，不许飘。", "read", "write"),
    (("#ffe7eb","#fff1ee"), "#ac5868", "额度见底", "接满这一碗，能不能换一个 Token？", "bowl", "wipe"),
)


def draw(w, actors, t):
    im=QImage(WIDTH,HEIGHT,QImage.Format.Format_ARGB32)
    im.fill(Qt.GlobalColor.transparent)
    p=QPainter(im)
    try:
        p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.TextAntialiasing |
                         QPainter.RenderHint.SmoothPixmapTransform)
        for i,(fills,accent,label,quote,a,b) in enumerate(STORIES):
            p.save()
            p.translate(i*390,0)
            outer=QRectF(0,0,372,HEIGHT)
            g=QLinearGradient(0,0,344,HEIGHT)
            g.setColorAt(0,QColor(fills[0]))
            g.setColorAt(1,QColor(fills[1]))
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(g)
            p.drawRoundedRect(outer,34,34)
            panel=Panel(w,p,t,QPointF(-1,-1))
            for j in range(7):
                x=(45 if j%2 else 320)+16*sin(j*2+i)
                y=132+j*40+7*sin(t*pi/3+j)
                star(p,x,y,5+1.9*cos(t*pi/3+j),"#ffffff")
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(255,255,255,210))
            p.drawRoundedRect(QRectF(126,22,120,36),18,18)
            panel.txt(QRectF(126,22,120,36),label,18,accent,True,"center")
            panel.txt(QRectF(6,65,360,33),quote,18,"#453655",True,"center")
            p.translate(186,99)
            p.scale(1.25,1.25)
            p.translate(-160,0)
            switch=(2.35,3.25,3.45)[i]
            pose=a if t<switch or t>5.42 else b
            actors[i].paint(p,pose,74+t+i*.31,(.35*sin(t*1.3),.21*cos(t*2)),
                            speaking=t if i!=2 else -1)
            p.restore()
    finally:
        p.end()
    return im


def main():
    tmp = root / "build"
    tmp.mkdir(exist_ok=True)
    app = QApplication([])
    w=setup()
    actors=[w.rig, Rig(3), Rig(15)]
    try:
        for i, actor in enumerate(actors):
            actor.motion.advance(73.44+i*.31, STORIES[i][4])
        if "--proof" in sys.argv:
            for i in (0,1,3.8,5.1):
                draw(w,actors,i).save(str(tmp / f"readme-{i}.png"))
            return
        import imageio_ffmpeg
        target=root / "docs" / "media" / "longlong.webp"
        target.parent.mkdir(parents=True,exist_ok=True)
        with subprocess.Popen([imageio_ffmpeg.get_ffmpeg_exe(),"-hide_banner","-loglevel","error","-y",
                "-f","rawvideo","-pix_fmt","bgra","-s",f"{WIDTH}x{HEIGHT}","-r",str(FPS),"-i","-",
                "-an","-codec:v","libwebp_anim","-pix_fmt","bgra","-quality","86","-compression_level","5","-loop","0",
                str(target)],stdin=subprocess.PIPE,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0)) as proc:
            for j in range(FRAMES):
                im=draw(w,actors,j/FPS)
                proc.stdin.write(im.constBits())
            proc.stdin.close()
            if proc.wait() != 0:
                raise RuntimeError("WebP encoding failed")
        print(target.name, target.stat().st_size)
    finally:
        w.quitting=True
        w.tray.hide()
        w.close()
        app.processEvents()


if __name__=="__main__":
    main()
