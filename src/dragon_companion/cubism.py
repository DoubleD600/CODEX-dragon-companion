"""CPU stage for Longlong's combined .moc3 model. Does not require OpenGL."""
import ctypes as C
from functools import lru_cache
import json
from pathlib import Path

from PySide6.QtCore import Qt, QPointF, QRectF
from PySide6.QtGui import QImage

from .surface import LIBRARY, FORMAT, ROOT, buf

FOLDER = ROOT / "assets" / "models"
UNIT = 224/1136


@lru_cache(maxsize=1)
def backend():
    dll = C.CDLL(str(LIBRARY))
    p, i, f = C.c_void_p, C.c_int, C.POINTER(C.c_float)
    def entry(name, ret, *args):
        func = getattr(dll, "ll_" + name)
        func.argtypes, func.restype = list(args), ret
    entry("open", p, C.c_char_p, C.c_uint)
    entry("close", None, p)
    entry("count", i, p, i)
    entry("id", C.c_char_p, p, i, i)
    entry("sample", i, p, i, i, f)
    entry("eval", i, p, f, i)
    entry("render", i, p, p, i, i, p, p, i, i)
    return dll


class LiveModel:
    def __init__(self, name="Longlong", folder=None, mip=None):
        self.instance = None
        self.dll = backend()
        self.folder = Path(folder or FOLDER / name)
        spec = json.loads((self.folder / (name + ".model3.json")).read_text(encoding="utf8"))
        files = spec["FileReferences"]
        payload = (self.folder / files["Moc"]).read_bytes()
        self.instance = self.dll.ll_open(payload, len(payload))
        if not self.instance:
            raise ValueError("Cannot initialize " + name)
        self.parameters, self.ids = [
            [self.dll.ll_id(self.instance, t, j).decode("ascii")
             for j in range(self.dll.ll_count(self.instance, t))]
            for t in (0, 1)]
        self.numbers = C.c_float * len(self.parameters)
        self.paths = [self.folder / path for path in files["Textures"]]
        self.adaptive = mip is None
        self._textures(1 if self.adaptive else mip)
        self.frame = QImage()
        self.regions = None
        self.values = {}
        self.last_painted = None
        pins = self.folder / (name + ".pins.json")
        self.pins = json.loads(pins.read_text(encoding="utf8")) if pins.is_file() else {}
        self.defaults = {"ParamEyeLOpen": 1, "ParamEyeROpen": 1, "ParamBreath": .5}

    def _textures(self, mip):
        images = []
        for path in self.paths:
            image = QImage(str(path)).convertToFormat(FORMAT)
            if image.isNull() or image.width() != image.height():
                raise ValueError("Missing or invalid Live2D texture")
            if mip:
                image = image.scaledToWidth(image.width() >> mip, Qt.TransformationMode.SmoothTransformation)
            images.append(image)
        if not images or not all(a.width() == images[0].width() for a in images):
            raise ValueError("Texture page size mismatch")
        self.images, self.dim, self.mip = images, images[0].width(), mip
        self.pixels = (C.c_void_p * len(images))(*(buf(im) for im in images))

    def close(self):
        if self.instance:
            self.dll.ll_close(self.instance)
            self.instance = None

    def rect(self):
        return QRectF(-640*UNIT,17-104*UNIT,1280*UNIT,1360*UNIT)

    def pin(self, key):
        x, y, _, _ = self.sample(*self.pins[key])
        return QPointF(x*640*UNIT,17+(744-y*640-168)*UNIT)

    def point(self, side, x, y):
        # Props use the live projected vertices. Retain the same call shape as
        # the classic renderer so a tissue always meets the actual mouth.
        if y < 400:
            return self.pin("crown")
        if side == 1:
            angle=self.values.get("ParamTurn",0)%360
            blend=max(0.,min(1.,(min(angle,360-angle)-62)/11))
            near=self.pin("right" if angle<=180 else "left")
            return near*(1-blend)+self.pin("side")*blend
        return self.pin("left" if x<460 else "right")

    def __del__(self):
        self.close()

    def update(self, values):
        self.values = dict(values)
        self.last_painted = None
        if not 0 <= self.values.get("ParamTurn",0) <= 360:
            self.values["ParamTurn"] %= 360
        data = self.numbers(*(self.values.get(k, self.defaults.get(k, 0)) for k in self.parameters))
        if not self.dll.ll_eval(self.instance, data, len(data)):
            raise RuntimeError("Live2D parameter update failed")

    def sample(self, name, vertex=0):
        idx = self.ids.index(name) if isinstance(name, str) else name
        data = (C.c_float * 3)()
        count = self.dll.ll_sample(self.instance, idx, vertex, data)
        if not count:
            raise IndexError((name, vertex))
        return data[0], data[1], data[2], count

    def render(self, values, width=540):
        if not self.instance:
            raise RuntimeError("Closed Live2D model")
        if self.frame.width()==width and values==self.last_painted:
            return self.frame
        # Keep one level resident. Hysteresis prevents DPI/size transitions
        # near the threshold from repeatedly decoding the atlases.
        if self.adaptive:
            if self.mip and width>700:
                self._textures(0)
            elif not self.mip and width<596:
                self._textures(1)
        self.update(values)
        height = round(width*1360/1280)
        if self.frame.size().toTuple() != (width, height):
            self.frame = QImage(width, height, FORMAT)
            self.regions = (C.c_ubyte * (width * height))()
        if not self.dll.ll_render(self.instance, self.pixels, len(self.images), self.dim,
                                  buf(self.frame), self.regions, width, height):
            raise RuntimeError("Live2D frame failed")
        self.last_painted = values.copy()
        return self.frame

    def hit(self, u, v):
        if self.regions is None or not (0 <= u < 1 and 0 <= v < 1):
            return None
        w, h = self.frame.width(), self.frame.height()
        index = self.regions[int(v*h)*w+int(u*w)]
        if not index:
            return None
        name = self.ids[index-1].lower()
        if name == "artflowerbelt" or name.startswith("artboot"):
            return "body"
        for stem, result in (("ahoge","flick"),("horn","horn"),("wing","wing"),("tail","tail"),
                             ("face","boop"),("eye","boop"),("mouth","boop"),("blush","boop"),
                             ("hair","head"),("fringe","head"),("lock","head"),("flower","head"),
                             ("ribbon","head"),("ear","head")):
            if stem in name:
                return result
        return "body"
