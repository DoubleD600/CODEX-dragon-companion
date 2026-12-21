"""A scripted studio shoot. Only the pet rig, fixed lines and vector scenery."""
import argparse
import io
import wave
from contextlib import contextmanager
from math import cos, sin, pi
import os
from pathlib import Path
import subprocess
import sys

os.environ["QT_QPA_PLATFORM"]="offscreen"
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from PySide6.QtCore import Qt, QRectF, QPointF
from PySide6.QtGui import (QColor, QImage, QPainter, QFont, QFontDatabase, QFontMetricsF,
                           QLinearGradient, QRadialGradient, QPainterPath, QPen)
from PySide6.QtWidgets import QApplication

from dragon_companion import __version__, chime
from dragon_companion.face import star
from dragon_companion.rig import Rig, cloud
from dragon_companion.performance import smooth

MEDIA=ROOT/"docs"/"media"
DIST=ROOT/"dist"
BUILD=ROOT/"build"
FAMILY="Noto Sans SC"
INK="#332445"
PLUM="#7347a7"
MUTED="#746789"
FILM=(1440,810)
BANNER=(1120,450)
FPS=48
STORY=(
    (0.,   "turn",       "转一圈", "一圈！", "尾巴第二名。", "按住 Shift 左右拖，两个方向都能转满 360°。"),
    (5.6,  "angling",    "任务栏钓鱼", "小泡说这儿有鱼。", "嘘，浮漂动了！", "等星星闪起来再收线。要是早了一点……"),
    (8.5,  "sock",       "失物招领", "一只袜子。", "难怪有股脚本味。", "「陪我一会儿」里可以随时再钓一竿。"),
    (11.5, "wink",       "气泡接话", "另一只呢？", "它在隔壁显示器。", "开启 AI 后，点「接话」在气泡下打字。对白为演示。"),
    (14.4, "hot",        "本龙没生气", "别再戳啦！", "脸要熟了。", "连着逗她几次，看看耳朵和脸颊。"),
    (17.5, "cool",       "冰袋外交", "我还在生气。", "可以再摸一下。", "递上冰袋，或者轻轻摸摸头。"),
    (20.5, "drool",      "额度耗尽", "Token 用完了。", "口水还在流式输出。", "模拟用量达到 100%，龙龙开始放空。"),
    (23.6, "drool_reverse", "反着转", "倒带一下……", "口水收不回来！", "转到另一侧，连口水都只剩一滴。"),
    (29.1, "wipe",       "擦擦嘴", "缓存擦干净了。", "额度还是零。", "点脸颊，小泡会把纸巾送过来。"),
    (33.9, "sip",        "碰杯", "给你倒一杯。", "我喝小的。", "喝水和起身提醒可以分别调时间，忙时也能推迟。"),
    (37.2, "steps",      "起来走走", "从屏幕这头", "走到那头，算几步？", "长时间离开电脑，回来后重新计算久坐时间。"),
    (40.4, "airmail",    "小泡航空", "寄给屏幕外的你。", "接好啦！", "点一下纸飞机，拆开龙龙写的信。"),
)
DURATION=44.
PALETTES=(
    ("#fbf9ff","#e9e4fc","#d7cff5","#7457b3","#302043"),
    ("#fffaf4","#fbe9eb","#ebcedd","#a74670","#452737"),
    ("#f5fffc","#dff3ef","#bfe0ea","#347a7e","#1b3943"),
    ("#fcfaff","#ede9fb","#c9d1f5","#5767ba","#27264d"),
)


def configure():
    global FAMILY
    for d in (MEDIA,BUILD,DIST):
        d.mkdir(parents=True,exist_ok=True)
    index=QFontDatabase.addApplicationFont(str(ROOT/"src/dragon_companion/assets/fonts/NotoSansSC.ttf"))
    if index<0:
        raise RuntimeError("Missing the bundled font")
    FAMILY=QFontDatabase.applicationFontFamilies(index)[0]


def canvas(w,h):
    return QImage(w,h,QImage.Format.Format_ARGB32_Premultiplied)


@contextmanager
def painter(im):
    p=QPainter(im)
    p.setRenderHints(QPainter.Antialiasing|QPainter.TextAntialiasing|QPainter.SmoothPixmapTransform)
    try:
        yield p
    finally:
        p.end()


def font(size,weight=500,spacing=0,latin=False):
    f=QFont("Segoe UI" if latin else FAMILY)
    f.setPixelSize(int(size))
    f.setWeight(QFont.Weight(weight))
    f.setHintingPreference(QFont.HintingPreference.PreferNoHinting)
    if spacing:
        f.setLetterSpacing(QFont.AbsoluteSpacing,spacing)
    return f


def txt(p,x,y,w,h,label,size,clr=INK,weight=500,center=False,space=0,latin=False):
    f=font(size,weight,space,latin)
    while QFontMetricsF(f).horizontalAdvance(label)>w-2 and f.pixelSize()>9:
        f.setPixelSize(f.pixelSize()-1)
    p.setFont(f)
    p.setPen(QColor(clr))
    p.drawText(QRectF(x,y,w,h),Qt.AlignVCenter|(Qt.AlignHCenter if center else Qt.AlignLeft),label)


def line(p,x1,y1,x2,y2,color,width=1.5):
    p.setPen(QPen(QColor(color),width,Qt.SolidLine,Qt.RoundCap))
    p.drawLine(QPointF(x1,y1),QPointF(x2,y2))


def sky(p,w,h,colors,index=0):
    bright,pale,deep,accent,text=colors
    g=QLinearGradient(0,0,w,h)
    g.setColorAt(0,QColor(bright))
    g.setColorAt(.43,QColor(pale))
    g.setColorAt(1,QColor(deep))
    p.fillRect(QRectF(0,0,w,h),g)
    x=w*(.713 if w==FILM[0] else .736)
    y=h*.502
    # Three large radial washes form the stage. No desktop is captured.
    r=h*.43
    halo=QRadialGradient(x,y,r*1.33)
    halo.setColorAt(0,QColor(255,255,255,204))
    halo.setColorAt(.68,QColor(255,255,255,98))
    halo.setColorAt(1,QColor(255,255,255,0))
    p.fillRect(QRectF(0,0,w,h),halo)
    p.save()
    p.translate(x,y)
    p.setPen(QPen(QColor(255,255,255,180),1.45))
    p.setBrush(QColor(255,255,255,58))
    p.drawEllipse(QPointF(0,0),r,r)
    p.setBrush(Qt.NoBrush)
    p.rotate(-26)
    p.setPen(QPen(QColor(255,255,255,144),1.25))
    p.drawEllipse(QPointF(0,0),r*1.32,r*.57)
    p.rotate(26)
    for theta,sz,c in ((216,.034,"#fffaff"),(226,.014,accent),(29,.025,"#fffaff"),
                       (38,.015,"#fffaff"),(154,.024,"#fffaff"),(313,.038,"#fffaff")):
        a=theta*pi/180.
        star(p,r*cos(a),r*sin(a),h*sz*.53,c)
    p.restore()


def twinkle(p,x,y,t,h,accent):
    for i,(dx,dy) in enumerate(((-.42,.08),(-.34,-.24),(-.31,-.33),(.34,.23),(.43,-.17),(.31,.34))):
        k=t*1.5+i*1.7
        c=("#fffefc","#ffd78c",accent)[i%3]
        star(p,x+h*dx,y+h*dy+h*.005*sin(k),h*(.007+.004*sin(k)),c,4,.06*sin(k))


def paint_pet(p,actor,x,top,scale,pose,clock,age,*,snap=False,facing=None,speak=True,look=(0.,0.)):
    p.save()
    try:
        p.translate(x,top)
        p.scale(scale,scale)
        p.translate(-160,0)
        actor.manual=facing
        actor.paint(p,pose,clock,gaze=look,snap_age=age if snap else None,
                    speaking=age if speak and pose not in ("turn","drool_reverse","sleep") else -1.)
    finally:
        p.restore()


def actor():
    rig=Rig(12,"live2d")
    if not rig.live:
        raise RuntimeError("Compile the native renderer first")
    return rig


def film_frame(rig,t,snap=False):
    idx=max(i for i,scene in enumerate(STORY) if scene[0]<=t)
    start,pose,title,l1,l2,subtitle=STORY[idx]
    elapsed=t-start
    palette=PALETTES[(0,1,2,2,0,0,3,3,3,3,1,0)[idx]]
    accent,text=palette[-2:]
    w,h=FILM
    im=canvas(w,h)
    with painter(im) as p:
        sky(p,w,h,palette)
        twinkle(p,1027,405,t,810,accent)
        p.save()
        p.translate(110,87)
        cloud(p,0,0,t,False)
        p.restore()
        txt(p,149,65,100,42,"龙龙",26,text,800,space=2)
        line(p,231,77,231,98,"#b1a6c9",1.7)
        txt(p,253,66,355,43,"DRAGON COMPANION   "+__version__,15,accent,700,space=2.4,latin=True)
        p.save()
        a=1 if idx==0 else smooth(elapsed/.22)
        p.setOpacity(a)
        p.translate(0,13*(1-a))
        txt(p,93,224,470,48,title,24,accent,700,space=3)
        tw=2+QFontMetricsF(font(24,700,3)).horizontalAdvance(title)
        line(p,100+tw+12,250,100+tw+57,250,accent,1.6)
        star(p,100+tw+65,250,6.8,accent)
        txt(p,88,283,584,90,l1,65,text,800,space=-1.)
        txt(p,88,367,606,96,l2,65,text,800,space=-1.)
        txt(p,93,493,576,66,subtitle,24,text,400)
        p.restore()
        txt(p,93,690,76,40,f"{idx+1:02d}",23,accent,700,latin=True)
        line(p,142,713,457,713,"#c9c1db",2)
        line(p,142,713,142+315*min(1,t/DURATION),713,accent,3.4)
        txt(p,478,690,80,40,f"{len(STORY):02d}",19,MUTED,600,latin=True)
        look=(.44*sin(1.6*t),.2*sin(t*1.28)) if pose not in ("turn","drool_reverse") else (0,0)
        paint_pet(p,rig,1027,50,2.72,pose,t+32,elapsed,snap=snap,look=look)
    return im


def banner(rig,t):
    w,h=BANNER
    im=canvas(w,h)
    with painter(im) as p:
        sky(p,w,h,PALETTES[0])
        twinkle(p,824,228,t,470,PLUM)
        txt(p,74,61,514,34,"DRAGON COMPANION",16,PLUM,700,space=3.4,latin=True)
        txt(p,65,106,316,124,"龙龙",98,INK,800,space=1.4)
        txt(p,300,132,120,62,__version__,36,PLUM,700,latin=True)
        star(p,287,134,9.4,"#e5ae5c")
        txt(p,74,247,551,62,"「一圈！尾巴第二名。」",35,INK,700,space=-.7)
        txt(p,78,331,520,43,"按住 Shift 左右拖，陪她转个 360°。",22,MUTED,500)
        paint_pet(p,rig,825,12,1.64,"turn",31+t,t,speak=False)
    return im


def parcel():
    from dragon_companion.update_ui import gift
    r=actor()
    im=canvas(1120,385)
    with painter(im) as p:
        sky(p,1120,385,PALETTES[1])
        twinkle(p,825,192,1.2,396,"#b56688")
        txt(p,72,56,575,35,"SPECIAL DELIVERY    /    龙龙速递",16,"#944872",700,space=2)
        txt(p,66,108,560,74,"「请签收。爪印也行。」",46,INK,750)
        txt(p,74,210,544,42,"看到礼盒，点开看看这次寄来了什么。",24,INK,500)
        txt(p,74,264,530,42,"你点头，她才会下载、校验、重新出发。",21,MUTED,500)
        t=1.18
        paint_pet(p,r,825,4,1.47,"gift",t,t,snap=True,speak=False)
        p.translate(825+1.47*r.motion.q.sway,4+1.47*(181-r.motion.q.lift+1.4*sin(3.6*t)))
        p.scale(1.47,1.47)
        p.rotate(3*sin(2.6*t))
        gift(p,t)
    if not im.save(str(MEDIA/"parcel.png")):
        raise RuntimeError("Update illustration export failed")


def plates():
    parcel()
    r=actor()
    angles=range(0,360,45)
    im=canvas(1600,992)
    with painter(im) as p:
        g=QLinearGradient(0,0,1600,992)
        g.setColorAt(0,QColor("#f3efff"))
        g.setColorAt(.48,QColor("#e8e2f8"))
        g.setColorAt(1,QColor("#e1edff"))
        p.fillRect(im.rect(),g)
        for i,a in enumerate(angles):
            x=200+(i%4)*400
            y=(i//4)*496
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(255,255,255,73))
            p.drawEllipse(QPointF(x,y+220),177,177)
            paint_pet(p,r,x,y+10,1.67,"idle",0.,0.,snap=True,facing=a,speak=False)
            txt(p,x-130,y+431,260,43,str(a)+"°",24,PLUM,700,True,latin=True)
    assert im.save(str(MEDIA/"angles.png"))
    im=canvas(1680,425)
    with painter(im) as p:
        for i,(pose,age,title) in enumerate((("wave",.73,"打招呼"),("pat",.72,"摸摸头"),
                       ("snack",.76,"投喂"),("drool",.56,"额度见底"),("wipe",1.4,"擦擦嘴"),("bowl",1.5,"拿碗接住"))):
            left=i*280
            p.save()
            p.setClipRect(QRectF(left,0,280,425))
            g=QLinearGradient(left,0,left,425)
            g.setColorAt(0,QColor(("#f1edff","#ffebf2","#e0f6eb","#e5eafe","#ebf3ff","#eee8fa")[i]))
            g.setColorAt(1,QColor(("#e7ddf9","#f9dfef","#d0ebea","#e0e0ff","#dceefe","#e4d9f1")[i]))
            p.fillRect(QRectF(left,0,280,425),g)
            txt(p,left+5,15,270,47,title,22,INK,600,True)
            paint_pet(p,r,left+140,60,1.39,pose,18+age,age,snap=True,speak=False)
            p.restore()
    assert im.save(str(MEDIA/"expressions.png"))


def soundtrack(path,duration,cues):
    """Compose only generated phrases. No microphone or desktop recording."""
    frames=bytearray(round(duration*chime.RATE)*2)
    for at,key in cues:
        with wave.open(io.BytesIO(chime.tone(key))) as src:
            start=round(at*chime.RATE)*2
            data=src.readframes(src.getnframes())
            frames[start:start+len(data)]=data
    with wave.open(str(path),"wb") as dest:
        dest.setparams((1,2,chime.RATE,0,"NONE","NONE"))
        dest.writeframes(frames)


def encode(output,fps,count,size,make,flags,sound=None):
    import imageio_ffmpeg
    w,h=size
    rig=actor()
    args=[imageio_ffmpeg.get_ffmpeg_exe(),"-hide_banner","-loglevel","error","-y",
          "-f","rawvideo","-pix_fmt","bgra","-s",f"{w}x{h}","-r",str(fps),"-i","-",
          *(["-i",str(sound),"-c:a","aac","-b:a","96k"] if sound else ["-an"]),
          "-map_metadata","-1",*flags,str(output)]
    with subprocess.Popen(args,stdin=subprocess.PIPE,
            creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0)) as proc:
        for i in range(count):
            im=make(rig,i/fps)
            proc.stdin.write(im.constBits())
        proc.stdin.close()
        if proc.wait()!=0:
            raise RuntimeError("Encoder failed")
    print(output.name,output.stat().st_size,flush=True)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--video",action="store_true")
    parser.add_argument("--film-only",action="store_true",
                        help="Export the release film without rewriting tracked artwork")
    parser.add_argument("--loop",action="store_true")
    opts=parser.parse_args()
    app=QApplication([])
    configure()
    if opts.film_only:
        encode_film()
        return
    plates()
    soundtrack(MEDIA/"chimes.wav",4.55,[(i*.5+.05,name) for i,name in enumerate(
        ("pat","feed","cloud","turn","reverse","done","break","boop","oops"))])
    if not opts.video and not opts.loop:
        r=actor()
        banner(r,0).save(str(BUILD/"banner.png"))
        for idx in (0,3,7,8,9,11):
            frame=film_frame(r,STORY[idx][0]+.8,True)
            frame.scaledToWidth(880,Qt.SmoothTransformation).save(str(BUILD/f"study-{idx}.png"))
        return
    if opts.loop:
        encode(MEDIA/"live2d.webp",30,165,BANNER,banner,
               ["-codec:v","libwebp_anim","-pix_fmt","bgra","-quality","87","-compression_level","5","-loop","0"])
    if opts.video:
        encode_film()


def encode_film():
    soundtrack(BUILD/"cues.wav",DURATION,[(.24,"turn"),(5.7,"cloud"),(8.65,"oops"),(11.72,"pat"),(14.55,"boop"),(17.67,"feed"),
               (20.66,"oops"),(23.77,"reverse"),(29.24,"boop"),(34.18,"break"),(37.38,"done"),(40.64,"cloud")])
    encode(DIST/("Longlong-" + __version__.rsplit(".", 1)[0] + ".mp4"),FPS,round(FPS*DURATION),FILM,film_frame,
           ["-codec:v","libx264","-crf","16","-preset","medium","-pix_fmt","yuv420p","-movflags","+faststart"],BUILD/"cues.wav")


if __name__=="__main__":
    main()
