"""Compact, hand-painted overlay. All measurements use Qt logical pixels."""
from datetime import datetime
from math import ceil, sin

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFontMetricsF, QLinearGradient, QPainterPath, QPen, QPolygonF

from .face import ink, oval, star, NoBrush, NoPen
from .lines import ACTIVITY
from .mind import LABELS, slots, task_scene, running
from .motion import clamp

INK = "#38304f"
LILAC = "#7350be"
MUTED = "#746987"
LINE = "#e3dbf5"
WARM = "#b65076"
PANEL_W, PANEL_H = 352, 366
BAR_W, BAR_H = 308, 48
BUBBLE_W, BUBBLE_H = 294, 86
PAGE = 4


def wrap_line(value, metrics, width=260):
    """Prefer phrase boundaries. Never strand Chinese punctuation on its own."""
    if metrics.horizontalAdvance(value) <= width:
        return [value]
    breaks = []
    for i in range(1, len(value)):
        first, second = value[:i], value[i:]
        if second[0] in "。？！：，、…」？”）～" or first[-1] in "「（“":
            continue
        left, right = metrics.horizontalAdvance(first), metrics.horizontalAdvance(second)
        if max(left, right) > width:
            continue
        priority = 68 if first[-1] in "，。？！…：、」 " else 0
        breaks.append((abs(left - right) - priority, i))
    if breaks:
        cut = min(breaks)[1]
    else:
        cut = next((i for i in range(1, len(value)) if metrics.horizontalAdvance(value[:i+1]) > width), len(value))
    return [value[:cut], value[cut:]]


def window_label(minutes, default):
    if not minutes:
        return default
    if minutes % 1440 == 0:
        return f"{minutes / 1440:g} 天"
    if minutes >= 60:
        return f"{minutes / 60:g} 小时"
    return f"{minutes:g} 分钟"


def remaining(stamp):
    try:
        return datetime.fromtimestamp(stamp).strftime("%m/%d %H:%M") if stamp else ""
    except (ValueError, OSError, OverflowError):
        return ""


def age_label(wall, stamp):
    if not stamp:
        return ""
    dt = max(0, int(wall - stamp))
    if dt < 60:
        return "刚刚"
    if dt < 3600:
        return f"{dt // 60} 分前"
    if dt < 86400:
        return f"{dt // 3600} 小时前"
    return f"{dt // 86400} 天前"


def card(p, rect, radius=15, fill="#fffdff", stroke=LINE, shadow=False):
    p.setPen(NoPen)
    if shadow:
        for spread, opacity, dy in ((7, 5, 2), (5, 7, 2), (3, 10, 2), (1, 16, 1)):
            p.setBrush(QColor(59, 33, 100, opacity))
            p.drawRoundedRect(rect.adjusted(-spread, -spread + dy, spread, spread + dy), radius + spread, radius + spread)
    p.setPen(NoPen if not stroke else ink(stroke, 1))
    p.setBrush(QColor(fill) if isinstance(fill, str) else fill)
    p.drawRoundedRect(rect, radius, radius)


def gradient(rect, a, b):
    fill = QLinearGradient(rect.topLeft(), rect.bottomRight())
    fill.setColorAt(0, QColor(a))
    fill.setColorAt(1, QColor(b))
    return fill


def symbol(p, code, x, y, color=INK):
    p.save()
    p.translate(x, y)
    p.setPen(ink(color, 1.65))
    p.setBrush(NoBrush)
    def line(a, b, c, d):
        p.drawLine(QPointF(a, b), QPointF(c, d))
    if code in ("prev", "next", "up", "down"):
        p.rotate({"next": 0, "prev": 180, "up": -90, "down": 90}[code])
        p.drawPolyline(QPolygonF([QPointF(-2, -4), QPointF(2, 0), QPointF(-2, 4)]))
    elif code == "plus":
        line(-5, 0, 5, 0)
        line(0, -5, 0, 5)
    elif code == "x":
        line(-4, -4, 4, 4)
        line(4, -4, -4, 4)
    elif code == "pin":
        path = QPainterPath(QPointF(-4.7, -5))
        path.quadTo(-4.7, -6.6, -3, -6.6)
        path.lineTo(3, -6.6)
        path.quadTo(4.7, -6.6, 4.7, -5)
        path.lineTo(4.7, 6.2)
        path.lineTo(0, 3)
        path.lineTo(-4.7, 6.2)
        path.closeSubpath()
        if color == LILAC:
            p.setBrush(QColor("#e7dafe"))
        p.drawPath(path)
    elif code == "chat":
        p.drawRoundedRect(QRectF(-7, -6, 14, 10), 3, 3)
        line(-3, 4, -5, 7)
        for dx in (-3.4, 0, 3.4):
            oval(p, dx, -1, .95, .95, color)
    elif code == "book":
        p.drawRoundedRect(QRectF(-6.1, -6.5, 12.2, 13), 2.5, 2.5)
        line(-2.2, -6.5, -2.2, 6.5)
        line(.5, -2, 3, -2)
    elif code == "timer":
        p.drawEllipse(QPointF(), 6, 6)
        line(0, -3, 0, .3)
        line(0, .3, 2.7, 2.1)
    elif code == "menu":
        for dx in (-5, 0, 5):
            oval(p, dx, 0, 1.45, 1.45, color)
    elif code == "reload":
        p.drawArc(QRectF(-5, -5, 10, 10), 35 * 16, 295 * 16)
        line(4.6, -5.7, 4.4, -2.5)
        line(4.4, -2.5, 1.1, -2.5)
    elif code == "moon":
        moon = QPainterPath(QPointF(0, -6))
        moon.cubicTo(-9, -4, -7, 8, 2, 6)
        moon.quadTo(6, 5, 6, 1)
        moon.cubicTo(1, 4, -3, -2, 0, -6)
        p.drawPath(moon)
        star(p, 4, -4, 3.3, "#e8a73d")
    elif code == "heart":
        path = QPainterPath(QPointF(0, 6))
        path.cubicTo(-13, -2, -4, -10, 0, -4)
        path.cubicTo(4, -10, 13, -2, 0, 6)
        p.setBrush(QColor("#fee4ed"))
        p.drawPath(path)
    elif code == "cake":
        oval(p, 0, 1, 7, 4.6, "#e3f5d8", ink(color, 1.4))
        oval(p, 0, -1, 7, 4.6, "#ceeebd", ink(color, 1.4))
        line(-2, -2, 1, -3)
    elif code == "resize":
        for d in (0, 4, 8):
            line(-6 + d, 5, 5, -6 + d)
    p.restore()


class Panel:
    def __init__(self, window, painter, now, pointer):
        self.w = window
        self.p = painter
        self.now, self.cursor = now, pointer
        self.m = window.mind
        self.actions = []

    def txt(self, rect, value, size=13, color=INK, bold=False, alignment="left"):
        font = self.w.font(size, bold)
        self.p.setFont(font)
        self.p.setPen(QColor(color))
        align = {"left": Qt.AlignmentFlag.AlignLeft, "right": Qt.AlignmentFlag.AlignRight,
                 "center": Qt.AlignmentFlag.AlignHCenter}[alignment] | Qt.AlignmentFlag.AlignVCenter
        value = QFontMetricsF(font).elidedText(str(value), Qt.TextElideMode.ElideRight, rect.width())
        self.p.drawText(rect, align, value)

    def action(self, rect, code, data=None, tip=""):
        self.actions.append((rect, code, data, tip))
        return rect.contains(self.cursor)

    def icon_button(self, rect, glyph, cmd, data=None, tip="", active=True):
        if active and self.action(rect, cmd, data, tip):
            card(self.p, rect, 9, "#eee6ff", None)
        symbol(self.p, glyph, rect.center().x(), rect.center().y(), MUTED if active else "#c9c2d8")

    def bubble(self, rect, above):
        a, p = self.m.action, self.p
        if not a.text or a.until < self.now:
            return
        age = self.now - a.since
        fade = clamp(min(age * 7, (a.until - self.now) * 5), 0, 1)
        if self.w.reduced:
            fade = 1
        p.save()
        p.setOpacity(fade)
        p.translate(0, (1 - fade) * (5 if above else -5))
        origin = rect.topLeft()
        def box(x, y, w, h):
            return QRectF(origin.x() + x, origin.y() + y, w, h)
        card(p, rect, 20, gradient(rect, "#ffffff", "#faf6ff"), "#d8c9ec", True)
        tip = rect.bottom() if above else rect.top()
        mid = rect.center().x()
        dy = 1 if above else -1
        tail = QPainterPath(QPointF(mid - 10, tip - dy))
        tail.quadTo(mid - 1, tip + 13 * dy, mid + 3, tip + 10 * dy)
        tail.lineTo(mid + 10, tip - dy)
        p.setBrush(QColor("#fbf8ff"))
        p.setPen(ink("#d8c9ec", 1))
        p.drawPath(tail)
        star(p, origin.x() + 21, origin.y() + 18, 6.6, "#aa7de9")
        star(p, origin.x() + 27, origin.y() + 12, 3, "#ffc15d")
        who = ("额度演示" if self.w.program[0]=="drool" else "动作预览") if self.w.theater else self.w.pet_name
        reminder = a.reply == "snooze"
        follow = (not self.w.preview and not self.w.theater and not reminder
                  and a.kind not in ("report", "plan_limit", "quota", "gift", "chat_status"))
        room = 77 if reminder or follow else 139 if a.reply else 218
        name_size = next((s for s in (12,11,10) if
                          QFontMetricsF(self.w.font(s, True)).horizontalAdvance(who)<=room),10)
        self.txt(box(34, 6, room, 22), who, name_size, LILAC, True)
        self.icon_button(box(258, 5, 27, 25), "x", "dismiss", tip="收起这条消息")
        if follow:
            talk = box(112, 6, 62, 24)
            over = self.action(talk, "chat", tip="接着这句聊下去")
            card(p, talk, 12, "#d4f4e7" if over else "#e6f7f2", None)
            self.txt(talk, "接话", 11, "#437b70", True, "center")
        if a.reply:
            if reminder:
                done = box(112, 6, 63, 24)
                over = self.action(done, "reply", ("tended", a.target))
                card(p, done, 12, "#d4f4e7" if over else "#e6f7f2", None)
                self.txt(done, "喝过啦" if a.target == "water" else "起来了", 11, "#437b70", True, "center")
            btn = box(177, 6, 79, 24)
            over = self.action(btn, "reply", (a.reply, a.target))
            card(p, btn, 12, "#e2d4ff" if over else "#f0e9ff", None)
            self.txt(btn.adjusted(3, 0, -11, 0), LABELS.get(a.reply, "下一个"), 11, LILAC, True, "center")
            symbol(p, "next", btn.right() - 11, btn.center().y(), LILAC)
        value = a.text
        reveal = len(value) if self.w.reduced else max(1, int((age + .1) * 21))
        if getattr(self.w, "bubble_value", None) != value:
            for size in (14,13,12):
                metrics = QFontMetricsF(self.w.font(size))
                lines = wrap_line(value, metrics)
                if all(metrics.horizontalAdvance(line) <= 260 for line in lines):
                    break
            self.w.bubble_value, self.w.bubble_layout = value, (size,lines)
        size, lines = self.w.bubble_layout
        for i, line in enumerate(lines):
            yy = 31 + 21 * i if len(lines) == 2 else 40
            self.txt(box(17, yy, 261, 22), line[:max(0, reveal)], size)
            reveal -= len(line)
        self.action(rect, "chat" if follow else "dismiss")
        p.restore()

    def toolbar(self, rect):
        card(self.p, rect, 19, "#fffdff", "#ded3ee", True)
        x, y = rect.left(), rect.top()
        wake = self.m.asleep or self.m.manual_nap
        entries = (
            ("book", "跟进", "panel", LILAC, 73, "会话、额度和上下文"),
            ("cake", "投喂", "feed", "#508663", 62, "送一颗抹茶马卡龙"),
            ("heart", "抱抱", "hug", "#c75d85", 62, "抱抱"+self.w.pet_name),
            ("moon", "叫醒" if wake else "小睡", "wake" if wake else "nap", "#8066bb", 62, "叫醒她" if wake else "让她睡一会儿"),
            ("menu", "", "menu", MUTED, 34, "专注计时、大小、声音与更多互动"),
        )
        if not self.w.preview:
            entries = (entries[0], ("chat", "聊天", "chat", "#7456b8", 61, "和" + self.w.pet_name + "聊天 · 对话设置"),
                       *entries[1:3], ("moon", "", *entries[3][2:]), entries[4])
            entries = tuple((*item[:4], width, item[5]) for item, width in
                            zip(entries, (62, 61, 59, 59, 26, 24)))
        x += 7
        for glyph, title, cmd, hue, width, tip in entries:
            item = QRectF(x, y + 6, width, 36)
            over = self.action(item, cmd, None, tip)
            if title == "跟进" or over:
                card(self.p, item, 13, "#e5d8ff" if over else "#f0eaff", None)
            dx = (19 if title == "跟进" and self.w.preview else 15) if title else width / 2
            symbol(self.p, glyph, x + dx, y + 24, hue)
            if title:
                self.txt(item.adjusted(dx + 11, 0, -3, 0), title, 12, LILAC if title == "跟进" else INK, True)
            x += width

    def task_panel(self, rect):
        p, m = self.p, self.m
        def box(x, y, w, h):
            return QRectF(rect.left() + x, rect.top() + y, w, h)
        def icon(g, x, y, hue):
            symbol(p, g, rect.x() + x, rect.y() + y, hue)
        card(p, rect, 23, gradient(rect, "#f8f4ff", "#fffefe"), "#dbceef", True)
        icon("book", 25, 28, LILAC)
        self.txt(box(41, 13, 86, 29), "会话跟进", 16, INK, True)
        btn = box(135, 14, 92, 28)
        over = self.action(btn, "scope", tip="切换跟进范围")
        card(p, btn, 14, "#e7d9ff" if over else "#ede5ff", None)
        self.txt(btn.adjusted(8, 0, -17, 0), {"auto": "自动跟随", "thread": "单条会话", "project": "整个项目"}[m.scope],
                 12, LILAC, True, "center")
        icon("down", 213, 28, LILAC)
        self.icon_button(box(240, 13, 29, 29), "reload", "refresh", tip="刷新本地数据")
        self.icon_button(box(270, 13, 29, 29), "plus", "new", tip="新建对话")
        self.icon_button(box(308, 13, 29, 29), "x", "panel", tip="收起面板")
        rate = slots(m.quota.limits or m.snapshot.rate_limits)
        error = m.snapshot.error
        bar = box(15, 54, 322, 74)
        card(p, bar, 15, "#ffffff", "#eae2f6")
        if error or not rate:
            self.txt(box(26, 64, 300, 24), "暂时没连上会话" if error else "暂无本地额度记录", 13, WARM if error else MUTED, True)
            self.txt(box(26, 90, 300, 24), error or "有新用量记录后会自动更新。", 11, MUTED)
        else:
            for i, (slot, v) in enumerate(rate):
                y = 61 + 32 * i + (16 if len(rate) == 1 else 0)
                name = window_label(v.get("window_minutes"), "短周期" if slot == "primary" else "长周期")
                left = clamp(100 - v.get("used_percent", 0), 0, 100)
                reset = remaining(v.get("resets_at"))
                stale = slot in m.quota.expired
                color = MUTED if stale else WARM if left == 0 else "#c36b40" if left <= 15 else "#8765cc" if i == 0 else "#49a99c"
                amount = ("待更新" if stale else "已用完" if left == 0 else
                          "剩余 <1%" if left < 1 else f"剩余 {left:.0f}%")
                timing = "等待新记录" if stale else (reset + " 重置") if reset else ""
                self.txt(box(29, y, 70, 19), name, 12, INK, True)
                self.txt(box(105, y, 85, 19), amount, 12, color, True)
                self.txt(box(194, y, 128, 19), timing, 10, MUTED, False, "right")
                track = box(29, y + 22, 293, 4.5)
                card(p, track, 2.2, "#f0edf6", None)
                if left > 0 and not stale:
                    track.setWidth(track.width() * left / 100)
                    card(p, track, 2.2, color, None)
        n = len(m.tasks)
        pages = max(1, ceil(n / PAGE))
        page = clamp(self.w.page, 0, pages - 1)
        self.w.page = page
        title = f"进行中 {len(m.busy)}" if m.busy else "最近会话"
        self.txt(box(20, 134, 150, 25), title, 13, INK, True)
        self.icon_button(box(241, 134, 25, 24), "prev", "page", -1, "上一页", page > 0)
        self.txt(box(266, 134, 40, 24), f"{page + 1} / {pages}", 11, MUTED, False, "center")
        self.icon_button(box(306, 134, 25, 24), "next", "page", 1, "下一页", page + 1 < pages)
        for j, task in enumerate(m.tasks[page * PAGE:page * PAGE + PAGE]):
            y = 163 + 43 * j
            scene = task_scene(task, m.wall)
            row = box(14, y, 324, 41)
            pin = box(304, y + 5, 30, 30)
            pinned = m.scope != "auto"
            pin_hot = self.action(pin, "pin", task, "只跟这条会话，或跟进整个项目")
            over = self.action(row, "open", task.id, task.title)
            active = running(task, m.wall)
            if over or (active and task == m.current):
                card(p, row, 11, "#eee6fc" if over else "#f2edfc", None)
            c = ("#d07889" if scene in ("blocked", "oops") else "#db883d" if scene == "ask" else
                 "#4bad9d" if active else "#9885c5" if scene == "ready" else "#aba6b9")
            oval(p, rect.x() + 26, rect.y() + y + 14, 3.8, 3.8, c)
            self.txt(box(38, y + 2, 212, 20), task.title, 12, INK, True)
            meta = "  ·  ".join(v for v in (ACTIVITY[scene], age_label(m.wall, task.updated_at), task.project) if v)
            self.txt(box(38, y + 21, 252, 17), meta, 10, MUTED)
            if task.context_percent is not None:
                self.txt(box(249, y + 1, 48, 22), f"≈{task.context_percent}%", 11, MUTED, False, "right")
            icon("pin", 319, y + 19, LILAC if pinned or pin_hot else "#a79bbd")
        if not n:
            self.txt(box(25, 211, 302, 28), "还没有可跟进的会话" if m.scope == "auto" else "暂时找不到书签对应的记录", 13, MUTED, False, "center")
            btn = box(100, 251, 152, 32)
            over = self.action(btn, "new" if m.scope == "auto" else "auto")
            card(p, btn, 13, "#e7d9ff" if over else "#f1eaff", None)
            self.txt(btn, "新建对话" if m.scope == "auto" else "回到自动跟随", 12, LILAC, True, "center")
        if m.focus_until:
            duration = max(0, ceil(m.focus_until - self.now))
            hint = f"专注剩余 {duration // 60:02d}:{duration % 60:02d}   ·   点击结束"
        else:
            hint = "专注 25 分钟"
        btn = box(16, 337, 189 if m.focus_until else 110, 23)
        hot = self.action(btn, "timer")
        icon("timer", 26, 348, LILAC)
        self.txt(btn.adjusted(23, 0, -2, 0), hint, 11, INK if hot else LILAC, True)
        self.txt(box(199, 337, 115, 23), "上下文为估算值", 10, MUTED, False, "right")
        self.action(box(319, 336, 26, 25), "resize", tip="拖动缩放桌宠")
        icon("resize", 333, 349, "#aea0bf")
