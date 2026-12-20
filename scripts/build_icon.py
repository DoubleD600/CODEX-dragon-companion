"""Render the app badge from the same front-view texture as the Qt stage."""
import struct
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from PySide6.QtCore import QBuffer, QIODevice, QRectF, Qt
from PySide6.QtGui import QColor, QImage, QLinearGradient, QPainter, QPainterPath

from dragon_companion.face import ink, star
from dragon_companion.surface import Surface, FORMAT, SHEET


def render():
    # The top is open so the horns and the cowlick retain their silhouette.
    surface = Surface()
    if not surface.lib:
        raise RuntimeError("Build the native renderer before rendering the app icon")
    canvas = QImage(1024, 1024, FORMAT)
    canvas.fill(Qt.GlobalColor.transparent)
    p = QPainter(canvas)
    try:
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        ellipse = QRectF(33, 67, 958, 929)
        fill = QLinearGradient(80,50,853,990)
        fill.setColorAt(0, QColor("#cdc0fa"))
        fill.setColorAt(.65, QColor("#8f7bcf"))
        fill.setColorAt(1, QColor("#67549d"))
        p.setBrush(fill)
        p.setPen(ink("#6e5a99", 17))
        p.drawEllipse(ellipse)
        bounds = QPainterPath()
        bounds.addEllipse(ellipse)
        top = QPainterPath()
        top.addRect(0, 0, 1024, 454)
        p.setClipPath(bounds.united(top))
        p.drawImage(QRectF(-95,-25,1214,1476), surface.textures[0])
        p.setClipping(False)
        for x, y, r, c in ((100, 609, 55, "#fff3bc"), (921, 515, 35, "#fffaff")):
            star(p,x,y,r,c,stroke=ink("#8a6ba8", 8))
    finally:
        p.end()
    return canvas


def generate():
    icon = render()
    # Multi-resolution PNG entries in a Windows icon container.
    sizes = (16, 20, 24, 32, 40, 48, 64, 96, 128, 256)
    index = bytearray(struct.pack("<HHH", 0, 1, len(sizes)))
    data = bytearray()
    for size in sizes:
        level = icon.scaledToWidth(size, Qt.TransformationMode.SmoothTransformation)
        buffer = QBuffer()
        buffer.open(QIODevice.OpenModeFlag.WriteOnly)
        if not level.save(buffer, "PNG"):
            raise RuntimeError("Qt PNG support is unavailable")
        raw = bytes(buffer.data())
        edge = size if size < 256 else 0
        index.extend(struct.pack("<4B2H2I", edge, edge, 0, 0, 1, 32, len(raw), 6 + 16 * len(sizes) + len(data)))
        data.extend(raw)
    target = SHEET.with_name("longlong.ico")
    target.write_bytes(index + data)
    print(target)


def generate_icns():
    """Package the existing app badge at Apple standard and Retina scales."""
    folder = ROOT / "build" / "Longlong.iconset"
    folder.mkdir(parents=True, exist_ok=True)
    icon = render()
    for size in (16, 32, 128, 256, 512):
        for multiplier, suffix in ((1, ""), (2, "@2x")):
            level = icon.scaledToWidth(size * multiplier, Qt.TransformationMode.SmoothTransformation)
            if not level.save(str(folder / f"icon_{size}x{size}{suffix}.png"), "PNG"):
                raise RuntimeError("Could not package the app icon")
    subprocess.run(["/usr/bin/iconutil", "--convert", "icns", str(folder),
                    "--output", str(folder.with_suffix(".icns"))], check=True)


if __name__ == "__main__":
    if sys.platform == "darwin":
        generate_icns()
    else:
        generate()
