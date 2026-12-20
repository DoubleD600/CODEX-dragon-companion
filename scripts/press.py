"""Produce the 2.1 public panel and action strip from fictional inputs only."""
import argparse
from math import pi, sin

from stage_show import (MEDIA, BUILD, QApplication, QColor, QLinearGradient,
                        QRectF, actor, canvas, configure, encode, paint_pet,
                        painter, txt, star)
from render_preview import setup, frame

SIZE = (1080, 426)
PANELS = (
    ("drool", "额度见底", "每秒两滴，暂不支持复制。", "#f0eaff", "#e1dbfc", "#6148a0"),
    ("wipe", "小泡救场", "缓存擦干净了，额度还是零。", "#e8f4ff", "#d8e8fc", "#405e95"),
    ("bowl", "开始攒流量", "接满这一碗，能换一个 Token 吗？", "#fff0f4", "#fae1ec", "#934065"),
)


def mission(app):
    w = setup(skin="live2d")
    try:
        if not w.rig.live:
            raise RuntimeError("Build the Live2D renderer first")
        # The same Qt controls as the app, without connecting a real provider.
        frame(w, 23.8)
        shot = frame(w, 25.35)
        if [task.id for task in w.mind.tasks] != ["one", "two", "three", "four"]:
            raise RuntimeError("Expected the four public demo tasks")
        if not shot.save(str(MEDIA/"mission.png")):
            raise RuntimeError("Cannot save the panel")
    finally:
        w.quitting = True
        w.tray.hide()
        w.close()
        app.processEvents()


def strip(actors, t):
    im = canvas(*SIZE)
    with painter(im) as p:
        for i,(pose,title,quip,top,bottom,ink) in enumerate(PANELS):
            p.save()
            p.translate(i*360, 0)
            rect = QRectF(0,0,360,SIZE[1])
            p.setClipRect(rect)
            bg = QLinearGradient(24,0,336,420)
            bg.setColorAt(0,QColor(top))
            bg.setColorAt(1,QColor(bottom))
            p.fillRect(rect,bg)
            txt(p, 0, 18, 360, 35, title, 24, ink, 700, True, 1)
            for x,y in ((45,99),(305,276),(66,318)):
                star(p, x, y, 5+2*sin(2*pi*t/4.8+i+x), "#ffffff")
            paint_pet(p,actors[i],180,52,1.275,pose,t+17+i*.5,t,speak=False)
            txt(p,10,374,340,32,quip,18,"#3b3351",500,True)
            p.restore()
    return im


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--loop",action="store_true")
    args = parser.parse_args()
    app = QApplication([])
    configure()
    mission(app)
    actors = [actor() for _ in PANELS]
    if args.loop:
        encode(MEDIA/"quota.webp",20,96,SIZE,lambda _,t:strip(actors,t),
               ["-codec:v","libwebp_anim","-pix_fmt","bgra","-quality","88",
                "-compression_level","5","-loop","0"])
    else:
        for i in range(96):
            image = strip(actors,i/20)
            if i in (0,29,50,82):
                assert image.save(str(BUILD/f"strip-{i}.png"))


if __name__ == "__main__":
    main()
