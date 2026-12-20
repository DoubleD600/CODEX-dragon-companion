"""Render the actual rename dialog and the result with a fictional local account."""
import os
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"
from PySide6.QtCore import QPoint, QRectF, QThreadPool, Qt
from PySide6.QtGui import QImage, QPainter, QColor, QLinearGradient
from PySide6.QtWidgets import QApplication, QLineEdit, QPushButton

from dragon_companion.identity import ask_name
from dragon_companion.preview import FirstFlight, settings
from dragon_companion.ui import PetWindow

ROOT = Path(__file__).resolve().parents[1]


def main():
    app = QApplication([])
    app.setQuitOnLastWindowClosed(False)
    w = PetWindow(settings(), FirstFlight(), object())
    w.timer.stop()
    w.refresh_timer.stop()
    w.frame_time = 10.
    QThreadPool.globalInstance().waitForDone()
    app.processEvents()
    w.show_pet()
    ask_name(w)
    dialog = w.name_dialog
    edit = dialog.findChild(QLineEdit, "nickname")
    edit.setText("小梨")
    save = dialog.findChild(QPushButton, "save")
    save.setFocus()
    app.processEvents()
    im = QImage(1584,820,QImage.Format_ARGB32_Premultiplied)
    im.fill(Qt.GlobalColor.transparent)
    with QPainter(im) as p:
        p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        p.scale(2,2)
        bg = QLinearGradient(0,0,792,410)
        bg.setColorAt(0,QColor("#f6f2ff"))
        bg.setColorAt(1,QColor("#e9e5fb"))
        p.fillRect(QRectF(0,0,792,410),bg)
        p.setPen(QColor("#4a336d"))
        p.setFont(w.font(19,True))
        p.drawText(QPoint(44,74),"右键 → 改名字…")
        p.setPen(QColor("#71658c"))
        p.setFont(w.font(13))
        p.drawText(QPoint(44,334),"只改她的名字。跟进的项目、会话都保持原样。")
        p.save()
        p.translate(42,(410-dialog.height())//2)
        p.setPen(Qt.NoPen)
        for i,alpha in ((9,5),(6,8),(3,12),(1,17)):
            p.setBrush(QColor(64,35,122,alpha))
            p.drawRoundedRect(QRectF(-i,4-i,dialog.width()+2*i,dialog.height()+2*i),12+i,12+i)
        p.setBrush(QColor("#fcfaff"))
        p.drawRoundedRect(QRectF(dialog.rect()),12,12)
        from PySide6.QtGui import QPainterPath
        clip = QPainterPath()
        clip.addRoundedRect(QRectF(dialog.rect()),12,12)
        p.setClipPath(clip)
        dialog.render(p,QPoint())
        p.restore()
        save.click()
        assert w.pet_name=="小梨"
        w.mind.had_greeting=True
        w.rig.motion.advance(w.frame_time,"wave")
        w.frame_time+=1.85
        w.ensure_geometry()
        p.translate(602-w.box.origin.x()-160,130-w.box.origin.y())
        w.draw(p,w.frame_time)
    target=ROOT/"docs"/"media"/"nickname.png"
    target.parent.mkdir(parents=True,exist_ok=True)
    assert im.save(str(target))
    w.quitting=True
    w.tray.hide()
    w.close()
    app.processEvents()


if __name__=="__main__":
    main()
