"""Render fictional bubble and playtime demos with no personal profiles or network."""
import argparse
from contextlib import contextmanager
from math import sin
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from stage_show import (MEDIA, BUILD, QApplication, QColor, QLinearGradient, QPointF, QRectF, Qt,
                        actor, canvas, configure, encode, line, paint_pet, painter, txt, sky, star,
                        PALETTES, twinkle, PLUM, MUTED, INK, __version__)
from PySide6.QtCore import QThreadPool
from PySide6.QtGui import QPixmap
from dragon_companion import openai_api as api
from dragon_companion.chat import Chat
from dragon_companion.desktop import DesktopAdapter
from dragon_companion.ledge import BOTTOM, Perch, draw_grip
from dragon_companion.preview import FirstFlight, settings
from dragon_companion.ui import PetWindow

WEBP = ["-codec:v", "libwebp_anim", "-pix_fmt", "bgra", "-quality", "89",
        "-compression_level", "5", "-loop", "0"]
WHISPER = (1120, 544)
GAMES = (1120, 404)
QUESTION = "那另一只袜子呢？"
LEAD = "报告！刚从任务栏底下钓上来一只袜子。"
ANSWER = "嘘，别收线。它正顺着毛线往上爬，说要成双成对地回家。"


@contextmanager
def studio():
    with TemporaryDirectory() as tmp, patch.object(api, "_fetch", side_effect=AssertionError):
        opts = settings()
        w = PetWindow(opts, FirstFlight(), DesktopAdapter(opts), Path(tmp)/"demo.json")
        w.show_pet()
        QThreadPool.globalInstance().waitForDone()
        QApplication.processEvents()
        w.timer.stop()
        w.refresh_timer.stop()
        w.break_timer.stop()
        w.preview = False
        w.chat = c = Chat(w, Path(tmp)/"demo")
        try:
            c.accounts.data.update(active="example", accounts={"example": dict(
                signed=True, subject="demo", client_id="example", access_token="example",
                scopes=[api.PLAN], expires_at=9999999999)})
            c.catalog = [("demo", "演示")]
            c.options.update(chat_ai=True, scene_ai=False)
            w.mind.dismiss(w.clock())
            c.open()
            b = c.bubble
            b.edit.setCursorWidth(0)
            shots = {}

            def snap(key):
                c.refresh()
                QApplication.processEvents()
                b.place(b.geometry(), True, b.x()+b.width()/2)
                pixmap = QPixmap(b.size()*2)
                pixmap.setDevicePixelRatio(2.)
                pixmap.fill(Qt.transparent)
                b.render(pixmap)
                shots[key] = pixmap

            b.reply(LEAD)
            snap("start")
            b.expand()
            b.edit.setFocus()
            snap(0)
            for i in range(1, 3):
                b.edit.insertPlainText(QUESTION[i-1])
                snap(i)
            from PySide6.QtTest import QTest
            assert b.edit.visible_hint()
            QTest.keyClick(b.edit, Qt.Key_Tab)
            assert b.edit.toPlainText() == QUESTION and not c.job_kind
            snap("complete")
            c.question = QUESTION
            c.job_kind = "ask"
            snap("waiting")
            c.job_kind = c.question = ""
            c.thread.messages = [dict(role="user", content=QUESTION),
                                 dict(role="assistant", content=ANSWER)]
            b.edit.clear()
            b.reply(ANSWER)
            snap("reply")
            assert b.plain == ANSWER and b.mode == "answer" and not c.accounts.path.exists()
            yield shots
        finally:
            w.quitting = True
            c.stop()
            w.tray.hide()
            w.close()
            QThreadPool.globalInstance().waitForDone()


def whisper(rig, t, shots, snap=False):
    w, h = WHISPER
    im = canvas(w, h)
    if t < 2.4:
        key, pose, age, stage = "start", "sock", .5+t, 0
    elif t < 5.5:
        key = "complete" if t >= 4.45 else min(2, max(0, int((t-2.76)*5)))
        pose, age, stage = "idle", t-2.4, 1
    elif t < 6.7:
        key, pose, age, stage = "waiting", "think", t-5.5, 2
    else:
        key, pose, age, stage = "reply", "wink", t-6.7, 3
    with painter(im) as p:
        sky(p, w, h, PALETTES[0])
        twinkle(p, 824, 274, t, h, PLUM)
        txt(p, 68, 52, 420, 38, "龙龙    /    DRAGON COMPANION    "+__version__, 16, PLUM, 700, space=1.9)
        txt(p, 62, 111, 517, 99, "桌角悄悄话", 70, INK, 800, space=-2)
        star(p, 451, 144, 11+sin(t*3), "#e5ac61")
        line(p, 69, 236, 126, 236, "#9975c8", 3)
        txt(p, 66, 266, 540, 61, ("「钓到什么了？」", "在气泡下打几个字。", "听，脑袋在转。", "龙龙在原地接上话。")[stage],
            34, INK, 700)
        txt(p, 68, 345, 532, 46, ("点「接话」，就能和她聊。", "按 Tab 补全浅色建议，回车发送。", "她会想一想，也会做小表情。", "还想接着聊？再点一次「接话」。")[stage],
            22, MUTED, 500)
        txt(p, 69, 462, 445, 38, "气泡演示   ·   虚构对白", 16, PLUM, 600, space=1.1)
        for i in range(4):
            p.setBrush(QColor(PLUM if i == stage else "#cec3e6"))
            p.setPen(Qt.NoPen)
            p.drawEllipse(QPointF(457+i*19, 483), 4, 4)
        paint_pet(p, rig, 824, 196, 1.28, pose, 31+t, age, snap=snap, speak=stage in (0,3), look=(.2*sin(2*t),-.39))
        shot = shots[key]
        factor = 1.21 / shot.devicePixelRatio()
        sw, sh = shot.width()*factor, shot.height()*factor
        p.drawPixmap(QRectF(824-sw*.5, 211-sh, sw, sh), shot, QRectF(shot.rect()))
    return im


def playtime(rigs, t, snap=False):
    w, h = GAMES
    im = canvas(w, h)
    first = t < 4.0
    with painter(im) as p:
        for i, (heading, caption, before, after) in enumerate((
                ("小半杯也算", "举杯喝水" if first else "站起来走两步", "sip", "steps"),
                ("桌角邮局", "纸飞机绕个弯" if first else "接住，拆信！", "airmail", "mail"),
                ("本龙没生气", "……只是脸有点热" if first else "冰袋借我一下", "hot", "cool"),
                ("趴在屏幕边", "让我偷瞄一眼" if first else "就睡五分钟", "", ""))):
            x = i*280
            p.save()
            p.setClipRect(QRectF(x, 0, 280, h))
            p.translate(x, 0)
            bright, pale, deep, accent, ink = PALETTES[(2, 0, 1, 3)[i]]
            g = QLinearGradient(0, 0, 185, h)
            g.setColorAt(0, QColor(bright))
            g.setColorAt(.36, QColor(pale))
            g.setColorAt(1, QColor(deep))
            p.fillRect(QRectF(0, 0, 280, h), g)
            txt(p, 4, 19, 272, 42, heading, 24, ink, 700, True)
            txt(p, 4, 62, 272, 32, caption, 17, accent, 500, True)
            for j in range(3):
                star(p, (37, 245, 232)[j], (137, 213, 125)[j], 5+2*sin(t*3+j), "#ffffff")
            if i == 3:
                perch = Perch()
                perch.advance(BOTTOM, 0, .5)
                perch.advance(BOTTOM, 4.+t if first else 11.+(t-4), .9)
                scale = 1.26
                y = h-263*scale
                paint_pet(p, rigs[i], 140, y+perch.y*scale, scale, perch.pose, 32+t, t, speak=False, snap=snap)
                p.translate(140-160*scale, y)
                p.scale(scale, scale)
                draw_grip(p, perch)
            else:
                paint_pet(p, rigs[i], 140, 108, 1.10, before if first else after,
                          32+t, t%4, speak=False, snap=snap, look=(.32*sin(t*2+i), .05))
            p.restore()
    return im


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--loop", action="store_true")
    opts = parser.parse_args()
    app = QApplication([])
    configure()
    with studio() as shots:
        def chat(rig, t):
            return whisper(rig, t, shots, not opts.loop)

        def games(_rig, t):
            return playtime(rigs, t, not opts.loop)

        if opts.loop:
            encode(MEDIA/"whisper.webp", 20, 216, WHISPER, chat, WEBP)
            rigs = [actor() for _ in range(4)]
            encode(MEDIA/"playtime.webp", 20, 160, GAMES, games, WEBP)
        else:
            rig = actor()
            rigs = [actor() for _ in range(4)]
            for t in (1., 4., 5., 6., 8.):
                chat(rig, t).save(str(BUILD/f"bubble-{int(t)}.png"))
            for t in (2., 6.):
                games(None, t).save(str(BUILD/f"games-{int(t)}.png"))


if __name__ == "__main__":
    main()
