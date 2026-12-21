"""Anchor the pet in screen coordinates even when controls open upwards or sideways."""
from dataclasses import dataclass
from math import ceil

from PySide6.QtCore import QPoint, QPointF, QRect, QRectF

from .motion import clamp
from .panel import PANEL_H, PANEL_W, BAR_H, BAR_W, BUBBLE_H, BUBBLE_W
from .rig import STAGE_H, STAGE_W


@dataclass
class Layout:
    bounds: QRect
    anchor: QPoint
    origin: QPointF
    stage: QRectF
    scale: float
    bar: QRectF
    panel: QRectF
    bubble: QRectF
    above: bool
    edge: int
    bottom: bool = False


def arrange(space, wanted, scale, show_bar, show_panel, speaking, chat_size=None):
    space = space.adjusted(4, 4, -4, -4)
    scale = min(scale, space.width() / (STAGE_W + 18), space.height() / (STAGE_H + 18))
    if chat_size:
        # The keyboard surface uses a legible font even at 70% pet zoom.
        show_bar = show_panel = False
        speaking = True
        scale = min(scale, max(.1, (space.height() - chat_size.height() - 36) / STAGE_H))
    elif show_bar or speaking or show_panel:
        scale = min(scale, space.height() / (STAGE_H + BAR_H + BUBBLE_H + 42))
    if show_panel:
        room = max(wanted.x() - space.left(), space.right() - wanted.x())
        scale = min(scale, space.width() / (PANEL_W + STAGE_W + 21),
                    max(.7, room / (STAGE_W / 2 + PANEL_W + 12)))
    hw, hh = round(scale * STAGE_W / 2), round(scale * STAGE_H / 2)
    x = int(clamp(wanted.x(), space.left() + hw, space.right() - hw))
    y = int(clamp(wanted.y(), space.top() + hh, space.bottom() - hh))
    edge = -1 if x - hw <= space.left() + 8 else 1 if x + hw >= space.right() - 8 else 0
    origin = QPointF(x - scale * STAGE_W / 2, y - scale * STAGE_H / 2)
    stage = QRectF(0, 0, STAGE_W, STAGE_H)
    bw = (min(chat_size.width(), space.width()-22)/scale if chat_size else BUBBLE_W)
    bh = chat_size.height()/scale if chat_size else BUBBLE_H
    bx = (STAGE_W - bw) / 2
    if chat_size:
        bx = clamp(bx, (space.left()-origin.x()) / scale + 8,
                   (space.right()-origin.x()) / scale - bw - 8)
    above = (origin.y() - space.top()) / scale
    # Evaluate all four stackings. Choose the one that moves the character
    # least, then fit the side panel into the very same available interval.
    capacity = (space.height() - 1) / scale
    best = None
    for on_top in (False, True):
        toolbar = QRectF((STAGE_W - BAR_W) / 2, -BAR_H - 1 if on_top else STAGE_H - 4, BAR_W, BAR_H)
        for over in (True, False):
            if over:
                by = (toolbar.top() - 13 if on_top and show_bar else 0) - bh
            else:
                by = toolbar.bottom() + 13 if not on_top and show_bar else STAGE_H
            speech = QRectF(bx, by, bw, bh)
            occupied = QRectF(stage)
            for rect, visible in ((toolbar, show_bar), (speech, speaking)):
                if visible:
                    occupied = occupied.united(rect.adjusted(-8, -11, 8, 12))
            viewport = clamp(-above, occupied.bottom() - capacity, occupied.top())
            cost = abs(viewport + above)
            if best is None or cost < best[0]:
                best = cost, viewport, toolbar, speech, over, occupied
    _, top_edge, bar, bubble, bubble_above, group = best
    panel_y = clamp((STAGE_H - PANEL_H) / 2, top_edge + 10, top_edge + capacity - PANEL_H - 11)
    panel_x = STAGE_W if x < space.center().x() else -PANEL_W
    panel = QRectF(panel_x, panel_y, PANEL_W, PANEL_H)
    if show_panel:
        group = group.united(panel.adjusted(-8, -10, 8, 11))
    shift = -group.topLeft()
    width, height = ceil(scale * group.width()), ceil(scale * group.height())
    pos = (origin - shift * scale).toPoint()
    left = int(clamp(pos.x(), space.left(), space.right() + 1 - width))
    top = int(clamp(pos.y(), space.top(), space.bottom() + 1 - height))
    return Layout(QRect(left, top, width, height), QPoint(x, y), shift, stage.translated(shift),
                  scale, bar.translated(shift), panel.translated(shift), bubble.translated(shift),
                  bubble_above, edge, y + hh >= space.bottom() - 8)
