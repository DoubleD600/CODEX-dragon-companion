"""Render a repeatable public tour on an offscreen stage with invented data."""
import argparse
from dataclasses import replace
from datetime import datetime, timezone
from math import sin, pi
import os
from pathlib import Path
import subprocess
import sys

os.environ["QT_QPA_PLATFORM"] = "offscreen"
root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "src"))
from PySide6.QtCore import Qt, QThreadPool, QRectF, QPointF
from PySide6.QtGui import QImage, QPainter, QColor, QLinearGradient, QFontDatabase
from PySide6.QtWidgets import QApplication

from dragon_companion.config import Settings
from dragon_companion.face import star
from dragon_companion.mind import Mind
from dragon_companion.models import Task, Snapshot
from dragon_companion.panel import Panel
from dragon_companion.rig import Rig
from dragon_companion.ui import PetWindow

FPS = 30
W, H = 1280, 800
WALL = int(datetime(2030, 4, 1, 3, tzinfo=timezone.utc).timestamp())
SCENES = [
    (0.0, "wave", "主人，龙龙到岗。今天先守哪一页？", "again"),
    (3.2, "pat", "……手别走。再借我两秒。", "hug"),
    (6.3, "snack", "抹茶的！我就咬一小……嗯？小泡？", "share"),
    (9.6, "share", "说好一人一半。它连我手上那半也舔了。", "again"),
    (13.0, "turn", "左边。背面。再转回来……尾巴跟上没？", "pat"),
    (17.6, "read", "小泡当书签，不许飘。", "report"),
    (20.6, "write", "这段我来写，小泡负责吹干墨水。", "report"),
    (23.8, "test", "嘘。测试在走独木桥。", "report"),
    (26.6, "proud", "主人，这一轮交卷了。本龙的摸头奖励呢？", "open"),
    (30.4, "hum", "哒，哒哒。你敲键盘，我负责和声。", "again"),
    (33.9, "sleep", "呼……", "wake"),
]
END = 37.3
QUOTA_SCENES = [
    (0.0, "test", "小泡，把彩纸收好。等结果出来再撒。", "report"),
    (2.7, "drool", "Token 用完了。现在只有口水是流式输出。", "wipe"),
    (6.6, "drool_turn", "我去背面看看。……背面也没额度。", "wipe"),
    (11.5, "wipe", "谢谢主人。缓存擦干净了，额度还是零。", "bowl"),
    (16.1, "bowl", "接满这一碗，能不能换一个 Token？", "quota"),
    (20.7, "dry_feed", "胃到账一颗马卡龙。脑子到账零个 Token。", "wipe"),
    (24.6, "proud", "眼神回来了！刚才那两滴……是散热液。", "pat"),
]


class Demo:
    def snapshot(self):
        return Snapshot()


def scene_data(what):
    state = "ready" if what == "proud" else "running"
    tasks = [
        Task("one", "测试棉花糖飞船的着陆程序", state, 30720, 256000, WALL-2, what, "云朵港", "p"),
        Task("two", "给月亮面包画一张价签", "ready", 44000, 256000, WALL-824, "", "星屑烘焙坊", "q"),
        Task("three", "修好会打嗝的许愿喷泉", "ready", 69000, 256000, WALL-2740, "", "薄荷镇", "r"),
        Task("four", "寻找偷吃彩虹的那只鲸", "stopped", 21000, 256000, WALL-12534, "", "云朵港", "p"),
    ]
    return Snapshot(tasks, {"primary":{"used_percent":23,"window_minutes":300,"resets_at":WALL+9000},
                    "secondary":{"used_percent":59,"window_minutes":10080,"resets_at":WALL+360000}})


def setup(skin="longlong"):
    # Bypass the user's settings, saved focus, data providers and desktop adapter.
    settings = Settings(provider="json", desktop_processes=(), task_url="", new_chat_url="",skin=skin)
    w = PetWindow(settings, Demo(), None, prefs_path=None)
    w.timer.stop()
    w.refresh_timer.stop()
    QThreadPool.globalInstance().waitForDone()
    QApplication.processEvents()
    w.rig = Rig(7,skin)
    w.mind = Mind(settings, 0, 3)
    w.mind.had_greeting = True
    w.frame_time = 0
    w.scene = -1
    w.quota_film = False
    return w


def ease(t):
    t = max(0,min(1,t))
    return t*t*(3-2*t)


def frame(w,t):
    scenes = QUOTA_SCENES if w.quota_film else SCENES
    i = max(idx for idx,(start,*_) in enumerate(scenes) if start<=t)
    start, pose, line, reply = scenes[i]
    end = scenes[i+1][0] if i<len(scenes)-1 else (28.8 if w.quota_film else END)
    w.frame_time = t
    if i != w.scene:
        w.scene = i
        w.mind.wall = WALL
        info = scene_data(pose)
        if w.quota_film:
            used = 99.5 if pose=="test" else 0 if pose=="proud" else 100
            info.rate_limits["primary"].update(used_percent=used,resets_at=WALL+(26400 if not used else 9000))
            if used == 100:
                info.tasks[0] = replace(info.tasks[0], state="stopped", activity="")
            w.mind.quota.update(WALL,info)
        w.mind.snapshot = info
        w.mind.sort_tasks()
        w.mind.play(pose, start, text=line, reply=reply, seconds=end-start, target="one")
    opening = ease((t-16.86)/.8)*(1-ease((t-30.22)/.8))
    if w.quota_film:
        opening = 1-ease((t-5.4)/.87)+ease((t-23.8)/.8)
    scale = 1.78 - .14*opening
    im = QImage(W,H,QImage.Format.Format_RGB32)
    p = QPainter(im)
    try:
        p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.TextAntialiasing |
                         QPainter.RenderHint.SmoothPixmapTransform)
        gradient = QLinearGradient(0,0,W,H)
        gradient.setColorAt(0,QColor("#e8effe"))
        gradient.setColorAt(.53,QColor("#f5f1ff"))
        gradient.setColorAt(1,QColor("#e0dcf6"))
        p.fillRect(im.rect(),gradient)
        for j in range(18):
            x,y = 37+((j*433)%1200), 46+((j*97)%689)
            star(p,x,y,4+3*sin(t*.93+j),"#ffffff")
        p.translate(W/2,H/2)
        p.scale(scale,scale)
        p.translate(-160-186*opening,-208)
        panel = Panel(w,p,t,QPointF(-900,-900))
        panel.bubble(QRectF(13,4,294,86),True)
        p.save()
        p.translate(0,96)
        w.rig.paint(p,pose,100+t,(.54*sin(1.7*t),.32*sin(1.07*t)),speaking=t-start)
        p.restore()
        if pose != "sleep":
            panel.toolbar(QRectF(6,356,308,48))
        if opening>0:
            p.save()
            p.setOpacity(opening)
            panel.task_panel(QRectF(352+30*(1-opening),14,352,366))
            panel.txt(QRectF(354,385,348,19),"虚构任务  ·  模拟用量",11,"#766793",False,"center")
            p.restore()
    finally:
        p.end()
    return im


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--output",type=Path,default=root / "dist")
    parser.add_argument("--video",action="store_true")
    parser.add_argument("--quota",action="store_true")
    args=parser.parse_args()
    args.output.mkdir(exist_ok=True,parents=True)
    app=QApplication([])
    w=setup()
    w.quota_film=args.quota
    scenes = QUOTA_SCENES if args.quota else SCENES
    duration = 28.8 if args.quota else END
    prefix = "Longlong-quota" if args.quota else "Longlong"
    try:
        if args.video:
            import imageio_ffmpeg
            path=args.output/(prefix+".mp4")
            with subprocess.Popen([imageio_ffmpeg.get_ffmpeg_exe(),"-hide_banner","-loglevel","error","-y",
                    "-f","rawvideo","-pix_fmt","bgra","-s",f"{W}x{H}","-r",str(FPS),"-i","-",
                    "-an","-codec:v","libx264","-crf","16","-preset","medium","-pix_fmt","yuv420p",
                    "-movflags","+faststart",str(path)],stdin=subprocess.PIPE,
                    creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0)) as proc:
                for i in range(round(FPS*duration)):
                    im = frame(w,i/FPS)
                    proc.stdin.write(im.constBits())
                proc.stdin.close()
                if proc.wait() != 0:
                    raise RuntimeError("Encoder failed")
            print(path)
        shots = (((4.82,"Longlong-empty"), (13.25,"Longlong-wipe"), (17.85,"Longlong-bowl"))
                 if args.quota else ((1.75,"Longlong-greeting"),(19.37,"Longlong-panel"),(27.9,"Longlong-crown")))
        for t,name in shots:
            frame(w, scenes[max(i for i,(at,*_) in enumerate(scenes) if at<=t)][0])
            im=frame(w,t)
            if not im.save(str(args.output/(name+".png"))):
                raise RuntimeError("Preview save failed")
    finally:
        w.quitting = True
        w.tray.hide()
        w.close()
        app.processEvents()


if __name__=="__main__":
    main()
