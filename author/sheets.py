"""The landmarks used for the three supplied views and the two inbetweens."""
import ctypes as C
from functools import lru_cache
from studio import *
from dragon_companion.surface import buf

F,S,B,A,D,WF,WS=range(7)


@lru_cache(maxsize=1)
def panels():
    original=Surface()
    thirsty=Surface(True)
    if not original.lib:
        raise RuntimeError("Compile the native renderer first")
    result={**original.textures,WF:thirsty.textures[0],WS:thirsty.textures[1]}
    source=QImage(str(ROOT/'author/assets/angles.png'))
    if source.width()!=1672:
        raise ValueError("Missing the two illustrated angles")
    for k,cx in ((A,502),(D,1192)):
        # Set a separate station past the six hand annotated source views.
        # Unlike those views, these have no matching background-gap seeds.
        margin=2560
        draw=empty(margin+1000,1344)
        draw.fill(Qt.white)
        p=QPainter(draw)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        p.setClipRect(QRectF(margin,0,1000,1344))
        p.translate(margin+500,10)
        p.scale(1.51,1.51)
        p.translate(-cx,0)
        p.drawImage(0,0,source)
        p.end()
        tex=empty(1000,1216)
        grid=C.create_string_buffer(original.lib.grid_size())
        if not original.lib.build_view(buf(draw),draw.width(),buf(tex),0,
                                       margin,draw.width(),margin,128,grid):
            raise RuntimeError("Unable to register the intermediate views")
        result[k]=tex
    return result


def show_coordinates(views=(0,3,1,4,2),scale=.43,y0=128,y1=1330,filename="reference"):
    from PySide6.QtGui import QFontDatabase,QFont
    QFontDatabase.addApplicationFont(str(ROOT/'src/dragon_companion/assets/fonts/NotoSansSC.ttf'))
    im=empty(round(scale*1000*len(views)),round((y1-y0)*scale))
    im.fill(QColor("#e2dff3"))
    p=QPainter(im)
    p.setRenderHints(QPainter.SmoothPixmapTransform|QPainter.Antialiasing)
    p.scale(scale,scale)
    p.translate(0,-y0)
    font=QFont("Noto Sans SC")
    font.setPixelSize(round(11/scale))
    p.setFont(font)
    for i,k in enumerate(views):
        p.drawImage(0,90 if k>=5 else 128,panels()[k])
        for x in range(0,1000,50):
            p.setPen(pen("#306861aa",1))
            p.drawLine(x,y0,x,y1)
            if x%100==0:
                p.setPen(QColor("#635397"));p.drawText(x+2,y0+25,str(x))
        for y in range(100,1400,50):
            p.setPen(pen("#256861aa",1))
            p.drawLine(0,y,999,y)
            if y%100==0:
                p.setPen(QColor("#635397"));p.drawText(4,y-1,str(y))
        p.translate(1000,0)
    p.end()
    assert im.save(str(ROOT/'build'/(filename+'.png')))


if __name__=="__main__":
    from PySide6.QtWidgets import QApplication
    app=QApplication([])
    show_coordinates((3,4),.82)
