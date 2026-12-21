"""Qt bridge for the white dragon's projected joint mesh; atlas input stays read-only."""
import ctypes as C
import logging
import os
from math import sin, cos
from pathlib import Path

from PySide6.QtCore import Qt, QRectF, QPointF
from PySide6.QtGui import QImage

from .motion import clamp

ROOT = Path(__file__).resolve().parent
LIBRARY = ROOT / ("longlong.dll" if os.name == "nt" else "liblonglong.so")
SHEET = ROOT / "assets/longlong/turnaround.png"
DEPLETED = SHEET.with_name("depleted.png")
FORMAT = QImage.Format.Format_ARGB32_Premultiplied
CHANNELS = ("roll yaw pitch nod body breath wing tail locks left right kick gx gy "
            "lidL lidR happy blush voice pout forelock tassel hold quill depleted drip dab").split()


def library():
    if not LIBRARY.is_file():
        return None
    try:
        lib = C.CDLL(str(LIBRARY))
    except OSError:
        logging.warning("Native animation unavailable, using the static views")
        return None
    if not hasattr(lib, "build_view"):
        logging.warning("Please rebuild the native renderer")
        return None
    lib.grid_size.argtypes = []
    lib.grid_size.restype = C.c_int
    lib.build_view.argtypes = [C.c_void_p, C.c_int, C.c_void_p] + [C.c_int]*5 + [C.c_void_p]
    lib.build_view.restype = C.c_int
    lib.draw_view.argtypes = [C.c_void_p, C.c_void_p, C.c_int, C.c_int, C.c_int, C.POINTER(C.c_float), C.c_void_p]
    lib.draw_view.restype = C.c_int
    lib.anchor_point.argtypes = [C.c_int, C.POINTER(C.c_float), C.c_float, C.c_float, C.POINTER(C.c_float)]
    lib.anchor_point.restype = None
    return lib


def buf(im):
    return C.addressof(C.c_char.from_buffer(im.bits()))


class Surface:
    def __init__(self, depleted=False):
        self.lib = library()
        self.depleted = depleted
        self.textures, self.grids = {}, {}
        self.values = None
        self.frame = QImage()
        source = QImage(str(DEPLETED if depleted else SHEET)).convertToFormat(FORMAT)
        if source.size().toTuple() != ((2480, 1396) if depleted else (2560, 1440)):
            raise RuntimeError("龙龙的三视图尺寸不正确")
        self.top = 90 if depleted else 128
        self.views = (((0,906,-50), (906,1634,760), (1634,2480,1557)) if depleted else
                      ((0,962,0), (962,1694,803), (1694,2560,1624)))
        for side, (start,end,dx) in enumerate(self.views):
            tex = QImage(1000, 1216, FORMAT)
            if self.lib:
                self.grids[side] = C.create_string_buffer(self.lib.grid_size())
                if not self.lib.build_view(buf(source), source.bytesPerLine() // 4, buf(tex), side,
                                           start, end, dx, self.top, self.grids[side]):
                    raise RuntimeError("Could not initialize the dragon texture")
            else:
                # Source checkouts without a local C toolchain still show the
                # supplied views. Compiled packages always bundle the renderer.
                tex.fill(Qt.GlobalColor.white)
                from PySide6.QtGui import QPainter
                p = QPainter(tex)
                p.drawImage(start - dx, 0, source, start, self.top, end-start, 1216)
                p.end()
                # A white exterior may contain slightly tinted pixels. Quantize
                # only the mask, never the character itself. MonoLSB uses black
                # for the foreground, whereas an alpha channel uses white.
                mask = tex.convertToFormat(QImage.Format.Format_Grayscale8)
                mask.reinterpretAsFormat(QImage.Format.Format_Indexed8)
                mask.setColorTable([0xff000000] * 222 + [0xffffffff] * 34)
                outside = mask.convertToFormat(QImage.Format.Format_RGB32).createHeuristicMask(True)
                outside.setColorTable([0xff000000, 0xffffffff])
                tex.setAlphaChannel(outside.convertToFormat(QImage.Format.Format_Grayscale8))
            self.textures[side] = tex

    def render(self, side, channels, resolution=512, texture=None):
        texture = self.textures[side] if texture is None else texture
        if not self.lib:
            return texture
        width = int(clamp(resolution, 256, 1280))
        height = round(width * 1360 / 1280)
        if self.frame.size().toTuple() != (width, height):
            self.frame = QImage(width, height, FORMAT)
        self.values = (C.c_float * len(CHANNELS))(*(channels.get(k, 0) for k in CHANNELS))
        if not self.lib.draw_view(buf(texture), buf(self.frame), width, height, side, self.values, self.grids[side]):
            raise RuntimeError("Mesh render failed")
        return self.frame

    def point(self, side, x, y):
        """Anchor a prop to an inked point in the selected source view."""
        u, v = x - self.views[side][2], y - self.top
        rect = self.rect()
        if self.lib and self.values is not None:
            point = (C.c_float * 2)()
            self.lib.anchor_point(side, self.values, u, v, point)
            return rect.topLeft() + QPointF(point[0], point[1]) * (rect.width()/1280)
        return rect.topLeft() + QPointF(u, v) * (rect.width()/1000)

    def rect(self):
        scale = 224 / (1110 if self.depleted else 1136)
        if self.lib:
            return QRectF(-640 * scale, 17 - 104 * scale, 1280 * scale, 1360 * scale)
        return QRectF(-500 * scale, 17 - 40 * scale, 1000 * scale, 1216 * scale)


def channels(q, pose, t, age, blink, voice, pressed=False):
    closed = pose in ("sleep", "hug", "pet", "pat", "done", "forgive", "tea", "stretch")
    wink = pose in ("wink", "wave", "share") and .26 < age % 2.6 < 1.32
    shut = 1 if closed or (pose == "yawn" and age < 3.5) else blink
    if pose in ("boop", "combo", "tail", "horn") and age < .68:
        shut = 1
    if pose == "snack" and age > 1.7:
        shut = 1
    happy = pose in ("pet", "forgive", "done", "proud", "hum", "share", "wink", "hug", "wave", "snack")
    warm = pose in ("pat", "pet", "snack", "hug", "combo", "forgive", "boop", "wing", "wink", "hold")
    if pose in ("huff","hot"):
        shut=max(shut,.27 if pose=="hot" else .38)
    if pose=="ledge_sleep" or pose=="sip" and 1.1<age<3.3 or pose=="sneeze" and .93<age<1.95:
        shut=1
    if pose in ("catch","mail","cool","pop","steps","gift"):
        happy=True
    if pose in ("huff","hot","cool","sip","catch","mail","sneeze"):
        warm=True
    active = pose in ("write", "run", "draw", "test")
    holding = active or pose in ("snack", "tea", "share", "read", "compact", "sleep", "think", "search")
    hold = (1 if holding else 0)
    if pose in ("tea", "snack"):
        hold = 1.55
    if pose in ("think", "search"):
        hold = .25
    return dict(roll=.0071 * q.head, yaw=.086 * q.gaze_x,
                pitch=.064 * q.gaze_y, nod=q.nod * 2.4,
                body=.0069 * q.body, breath=5.7 * sin(t * 2.32) + (9 if pressed else 0),
                wing=.011 * q.wing, tail=.0087 * q.tail,
                locks=1.48 * q.hair, left=.0039 * q.left, right=.0039 * q.right,
                kick=.56 * q.kick, gx=q.gaze_x, gy=q.gaze_y,
                lidL=shut, lidR=1 if wink else shut, happy=int(happy),
                blush=int(warm), voice=voice, pout=int(pose in ("sulk","hot","huff","sock")),
                forelock=10*sin(t*2.63-.5) - .86*q.head, tassel=sin(t*3.4)*5-q.head*.38,
                hold=hold, quill=6*sin(t*8) if active else 0)
