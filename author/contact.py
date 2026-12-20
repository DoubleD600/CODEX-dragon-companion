"""Offscreen frame inspection using the same code path as the desktop."""
from pathlib import Path
from PySide6.QtCore import Qt,QRectF,QPointF
from PySide6.QtGui import QPainter,QImage,QColor
from PySide6.QtWidgets import QApplication
from dragon_companion.rig import Rig
from dragon_companion.surface import FORMAT
from dragon_companion.ui import SHOWCASE,QUOTA_SHOW

ROOT=Path(__file__).resolve().parents[1]


def panel(name,items,n=6,scale=1,mode="live2d",bg="#c7c1db",scrub=False):
    rig=Rig(12,mode)
    if mode=="live2d":
        assert rig.live
    width=round(236*scale)
    height=round(252*scale)
    frame=QImage(width*n,height*((len(items)+n-1)//n),FORMAT)
    frame.fill(QColor(bg))
    p=QPainter(frame)
    try:
        for index,entry in enumerate(items):
            pose,age,*rest=entry
            p.save()
            p.translate(width*(index%n),height*(index//n))
            p.setClipRect(QRectF(0,0,width,height))
            p.scale(scale,scale)
            p.translate(-42,-5)
            if scrub:
                rig.manual=age
            rig.paint(p,pose,age+20,*(rest or [(0,0)]),snap_age=age)
            p.restore()
    finally:
        p.end()
    assert frame.save(str(ROOT/'build'/(name+'.png')))


if __name__=="__main__":
    app=QApplication([])
    panel("acting",[(k,1.16) for k in list(SHOWCASE)+list(QUOTA_SHOW)+["tail"]])
    panel("facing",[("idle",a) for a in range(0,181,12)],8,1,scrub=True)
