import sys
from dragon_companion.cubism import LiveModel
from PySide6.QtGui import QImage,QPainter,QColor,QFont,QFontDatabase
from PySide6.QtCore import QRectF,Qt
from PySide6.QtWidgets import QApplication

def proof(angles=(0,30,60,90,120,150,180), rows=(False,True), scale=.40, y0=142,y1=1332,
          name="proof",values=None,bg="#e0def2",x0=18,x1=984):
    QFontDatabase.addApplicationFont("src/dragon_companion/assets/fonts/NotoSansSC.ttf")
    w=round((x1-x0)*scale);h=round((y1-y0)*scale)
    image=QImage(w*len(angles),len(rows)*h,QImage.Format.Format_ARGB32_Premultiplied)
    image.fill(QColor(bg))
    p=QPainter(image)
    try:
        p.setRenderHints(QPainter.SmoothPixmapTransform|QPainter.Antialiasing)
        m=LiveModel('Longlong',mip=0)
        for j,dry in enumerate(rows):
            for i,a in enumerate(angles):
                settings={"ParamTurn":a,"ParamDepleted":float(dry)}
                if values:
                    settings.update(values(a) if callable(values) else values)
                im=m.render(settings,1280)
                p.setClipRect(QRectF(i*w,j*h,w,h))
                p.drawImage(QRectF(i*w,j*h,w,h),im,QRectF(x0+140,y0-64,x1-x0,y1-y0))
                p.setPen(QColor("#634c8a"))
                p.setFont(QFont("Noto Sans SC",10))
                p.drawText(i*w+9,j*h+22,str(a))
    finally:
        p.end()
    assert image.save("build/"+name+".png")

if __name__=="__main__":
    app=QApplication([])
    proof()
