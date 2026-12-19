"""Shared vector strokes for speech controls and effects."""
from math import cos, sin, pi

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor, QPainterPath, QPen, QPolygonF

NoPen = Qt.PenStyle.NoPen
NoBrush = Qt.BrushStyle.NoBrush


def ink(col, width):
    return QPen(QColor(col), width, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)


def oval(p, x, y, rx, ry, fill, border=NoPen):
    p.setPen(border)
    p.setBrush(QColor(fill) if isinstance(fill, str) else fill)
    p.drawEllipse(QPointF(x, y), rx, ry)


def star(p, x, y, radius, color, points=4, twist=0, stroke=NoPen, waist=0.39):
    vertices = []
    for i in range(points * 2):
        a = twist + pi * i / points
        r = radius * (waist if i % 2 else 1)
        vertices.append(QPointF(x + r * sin(a), y - r * cos(a)))
    p.setPen(stroke)
    p.setBrush(QColor(color))
    p.drawPolygon(QPolygonF(vertices))


def curve(p, pen, *coords):
    path = QPainterPath(QPointF(*coords[:2]))
    if len(coords) == 6:
        path.quadTo(*coords[2:])
    else:
        path.cubicTo(*coords[2:])
    p.setPen(pen)
    p.setBrush(NoBrush)
    p.drawPath(path)
