"""Small Qt controls shared by the five settings pages."""
from PySide6.QtCore import Qt, QSize, Signal, QRectF, QPointF
from PySide6.QtGui import QColor, QIcon, QPainter, QPixmap, QPen
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (QWidget, QLabel, QPushButton, QHBoxLayout, QVBoxLayout, QSlider,
                               QCheckBox, QComboBox, QSizePolicy, QFrame, QScrollArea)

STYLE = """
QDialog, QWidget#canvas, QScrollArea, QStackedWidget {background:#faf9fe; border:0;}
QWidget {color:#332b48; font-size:14px; selection-background-color:#8468c5; selection-color:white;}
QLabel {background:transparent;}
QFrame#rail {background:#f0ecfa; border:0; border-right:1px solid #e5dff2;}
QFrame#bar {background:#ffffff; border-top:1px solid #e9e5f1;}
QLabel#brand {font-size:17px; font-weight:700; color:#433663;}
QLabel#small {font-size:12px; color:#796e8e;}
QLabel#heading {font-size:23px; font-weight:700; color:#322648;}
QLabel#title {font-size:15px; font-weight:600; color:#4a3a69;}
QLabel#note {font-size:13px; color:#706781;}
QLabel#error {font-size:13px; color:#aa3552;}
QLabel#counter {font-size:13px; color:#7253ae; font-weight:600;}
QFrame#card {background:#fff; border:1px solid #eae5f3; border-radius:14px;}
QFrame#info {background:#f1edfc; border:1px solid #e8e1f7; border-radius:12px;}
QPushButton {background:white; border:1px solid #ded7eb; border-radius:8px; padding:7px 14px; color:#514165;}
QPushButton:hover {background:#f6f2ff; border-color:#b9a0e6;}
QPushButton:pressed {background:#e8ddfd;}
QPushButton:focus {border-color:#8a66cb;}
QPushButton#primary {background:#7350b3; border-color:#7350b3; color:white; font-weight:600; padding:7px 24px;}
QPushButton#primary:hover {background:#64409e;}
QPushButton#nav {text-align:left; background:transparent; color:#594f71; padding:10px 12px; border:0; border-radius:9px;}
QPushButton#nav:hover {background:#e8e0f8;}
QPushButton#nav:checked {background:#fff; color:#62449e; font-weight:600;}
QPushButton#seg {padding:7px 4px; border-radius:8px; font-size:13px;}
QPushButton#seg:checked {background:#ede6ff; border-color:#9777d3; color:#5930a1; font-weight:600;}
QLineEdit, QPlainTextEdit, QSpinBox, QComboBox {background:#fcfbff; color:#392f4e; border:1px solid #ded7eb;
    border-radius:7px; selection-background-color:#8468c5; padding:6px 9px; min-height:19px;}
QComboBox, QSpinBox { padding-right:23px; }
QComboBox::drop-down {width:26px; border:0; background:transparent;}
QComboBox::down-arrow {image:none;}
QComboBox QAbstractItemView {background:white; color:#392f4e; selection-background-color:#e7ddf8; selection-color:#432868;}
QLineEdit:focus, QPlainTextEdit:focus, QSpinBox:focus, QComboBox:focus {border-color:#9273d0;}
QCheckBox {spacing:9px; padding:3px 0; background:transparent;}
QCheckBox:disabled, QPushButton:disabled, QSlider:disabled, QLineEdit:disabled {color:#a49bb7;}
QToolTip {background:#372d4d; color:white; border:0; padding:5px;}
QSlider {min-height:21px; background:transparent;}
QSlider::groove:horizontal {height:5px; background:#ece7f5; border-radius:2px;}
QSlider::sub-page:horizontal {background:#9b7bdd; border-radius:2px;}
QSlider::handle:horizontal {background:white; border:2px solid #8965cb; width:12px; margin:-6px 0; border-radius:8px;}
QScrollBar:vertical {background:transparent; width:6px;}
QScrollBar::handle:vertical {background:#cdc2e4; min-height:32px; border-radius:3px;}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {height:0;}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {background:transparent;}
"""

ICONS = (
    'M3 18c-3-11 0-14 3-14l3 3h6l3-3c3 0 6 3 3 14q-8 6-18 0z M8 12v2m8-2v2m-6 2q2 2 4 0',
    'M4 10v5m4-9v12m4-15v18m4-15v12m4-8v5',
    'M11 20C-5 12 4 0 11 8c2-2 3-2 4-2m5 5q0 5-9 9 M19 2v6m-3-3h6',
    'M4 17q3-3 3-8a5 5 0 0 1 10 0q0 5 3 8H4z M10 20q2 3 4 0M12 4V2',
    'M3 4h18v13H3z M9 21h6M12 17v4 M12 7v7m-3-3 3 3 3-3',
    'M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0 M12 16v-5m0-3v-.3',
)


def icon(index):
    svg = ('<svg viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg"><path fill="none" '
           'stroke="#7653b3" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" '
           f'd="{ICONS[index]}"/></svg>')
    pm = QPixmap(48, 48)
    pm.fill(Qt.transparent)
    painter = QPainter(pm)
    QSvgRenderer(svg.encode()).render(painter)
    painter.end()
    return QIcon(pm)


def label(text, style="", wrap=False):
    out = QLabel()
    out.setTextFormat(Qt.PlainText)
    out.setText(text)
    out.setWordWrap(wrap)
    out.setObjectName(style)
    if wrap:
        out.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Minimum)
    return out


def button(title, callback, style=""):
    btn = QPushButton(title)
    btn.setObjectName(style)
    btn.setAutoDefault(False)
    btn.setCursor(Qt.PointingHandCursor)
    btn.clicked.connect(lambda _=False: callback())
    return btn


def box(parent, title="", style="card", spacing=11):
    frame = QFrame()
    frame.setObjectName(style)
    layout = QVBoxLayout(frame)
    layout.setContentsMargins(18, 12, 18, 13)
    layout.setSpacing(spacing)
    if title:
        layout.addWidget(label(title, "title"))
    parent.addWidget(frame)
    return layout


def page(stack, title, note):
    shell = QScrollArea()
    shell.setWidgetResizable(True)
    shell.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
    inner = QWidget()
    inner.setObjectName("canvas")
    vertical = QVBoxLayout(inner)
    vertical.setContentsMargins(25, 19, 25, 12)
    vertical.setSpacing(10)
    vertical.setAlignment(Qt.AlignTop)
    vertical.addWidget(label(title, "heading"))
    if note:
        vertical.addWidget(label(note, "note", True))
    shell.setWidget(inner)
    stack.addWidget(shell)
    return vertical


def row(layout, title="", *widgets):
    owner = QWidget()
    line = QHBoxLayout(owner)
    line.setContentsMargins(0,0,0,0)
    line.setSpacing(9)
    if title:
        key = label(title)
        key.setMinimumWidth(80)
        line.addWidget(key)
        if widgets:
            key.setBuddy(widgets[0])
            widgets[0].setAccessibleName(title)
    for i, widget in enumerate(widgets):
        if widget is None:
            line.addStretch()
        else:
            line.addWidget(widget, 1 if i == 0 and title else 0)
    layout.addWidget(owner)
    return owner


class Toggle(QCheckBox):
    """Keep the native focus and keyboard semantics, draw both switch states."""
    def sizeHint(self):
        return QSize(self.fontMetrics().horizontalAdvance(self.text()) + 52, max(25,self.fontMetrics().height()+3))

    def hitButton(self, point):
        return self.rect().contains(point)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        on, enabled = self.isChecked(), self.isEnabled()
        y = self.height()/2.
        if not enabled:
            p.setOpacity(.5)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#7852bd" if on else "#c1b9d0"))
        p.drawRoundedRect(QRectF(1,y-9,32,18),9,9)
        p.setBrush(QColor("white"))
        p.drawEllipse(QPointF(24 if on else 10,y),6.6,6.6)
        p.setPen(QColor("#352c49"))
        p.drawText(self.rect().adjusted(44,0,0,0), Qt.AlignLeft | Qt.AlignVCenter, self.text())
        if self.hasFocus():
            p.setPen(QPen(QColor("#9f83da"),1,Qt.DotLine))
            p.setBrush(Qt.NoBrush)
            p.drawRoundedRect(QRectF(self.rect()).adjusted(.5,.5,-.5,-.5),5,5)
        p.end()


def check(layout, title, value):
    item = Toggle(title)
    item.setCursor(Qt.PointingHandCursor)
    item.setChecked(value)
    layout.addWidget(item)
    return item


class Combo(QComboBox):
    def __init__(self, entries, active):
        super().__init__()
        for key, text in entries.items():
            self.addItem(text, key)
        self.setCurrentIndex(max(0, self.findData(active)))
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

    def paintEvent(self, event):
        super().paintEvent(event)
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(QColor("#81689e"),1.65,Qt.SolidLine,Qt.RoundCap))
        x, y = self.width()-17,self.height()/2.
        p.drawLine(QPointF(x-4,y-1.7),QPointF(x,y+2))
        p.drawLine(QPointF(x,y+2),QPointF(x+4,y-1.7))
        p.end()

    def wheelEvent(self, event):
        if self.view().isVisible():
            return super().wheelEvent(event)
        event.ignore()


class Slider(QWidget):
    changed = Signal()

    def __init__(self, low, high, initial, suffix="%"):
        super().__init__()
        line = QHBoxLayout(self)
        line.setContentsMargins(0,0,0,0)
        line.setSpacing(12)
        self.bar = QSlider(Qt.Horizontal)
        self.bar.setRange(low, high)
        self.bar.setPageStep(5)
        self.bar.setValue(initial)
        self.counter = label("", "counter")
        self.counter.setMinimumWidth(62)
        self.counter.setAlignment(Qt.AlignRight|Qt.AlignVCenter)
        def updated(v):
            value = f"{v/10:+.1f}" if suffix == "起" else f"{v:+d} {suffix}" if low < 0 else f"{v}{suffix}"
            self.counter.setText(value)
            self.changed.emit()
        self.bar.valueChanged.connect(updated)
        updated(initial)
        line.addWidget(self.bar, 1)
        line.addWidget(self.counter)
        self.setFocusProxy(self.bar)

    def value(self):
        return self.bar.value()
