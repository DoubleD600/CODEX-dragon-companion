"""Context menus keep less frequent commands off the desktop."""
import sys

from PySide6.QtCore import Qt
from PySide6.QtGui import QCursor
from PySide6.QtWidgets import QMenu

from .identity import menu_text

STYLE = """
QMenu {background:#fffdff; color:#423451; border:1px solid #ded5ef; border-radius:13px; padding:6px;}
QMenu::item {padding:7px 24px 7px 16px; border-radius:7px;}
QMenu::item:selected {background:#efe7fc; color:#583aa2;}
QMenu::item:disabled {color:#9587aa;}
QMenu::separator {height:1px; margin:5px 10px; background:#eae2f2;}
"""


def item(menu, label, fn, checked=None):
    a = menu.addAction(label)
    if checked is not None:
        a.setCheckable(True)
        a.setChecked(checked)
    a.triggered.connect(lambda _checked=False: fn())
    return a


def base_menu(window):
    menu = QMenu(window)
    menu.setFont(window.font(13))
    menu.setWindowFlag(Qt.WindowType.FramelessWindowHint)
    menu.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
    menu.setStyleSheet(STYLE)
    return menu


def fill_focus(w, menu, task):
    m = w.mind
    if task:
        item(menu, "只跟这条会话", lambda: w.set_focus("thread", task.id),
             m.scope == "thread" and m.key == task.id)
        if task.project_key:
            item(menu, "跟整个项目" + ("  ·  " + task.project[:16] if task.project else ""),
                 lambda: w.set_focus("project", task.project_key),
                 m.scope == "project" and m.key == task.project_key)
        menu.addSeparator()
    item(menu, "自动跟随进行中的会话", lambda: w.set_focus("auto", ""), m.scope == "auto")


def popup_focus(w, task, where=None):
    w.focus_menu.clear()
    fill_focus(w, w.focus_menu, task)
    w.focus_menu.popup(where or QCursor.pos())


def main_menu(w, tray=False):
    menu = base_menu(w)

    def build():
        menu.clear()
        m = w.mind
        name = menu_text(w.pet_name)
        if tray:
            item(menu, f"叫{name}出来", w.show_pet)
        if not w.preview:
            item(menu, f"和{name}聊天…" + ("  ·  AI" if w.chat_options["chat_ai"] else ""), w.open_chat)
        item(menu, "跟到哪儿了？", lambda: w.act("report"))
        item(menu, "会话与额度", lambda: w.open_panel(True))
        follow = menu.addMenu("跟进范围")
        fill_focus(w, follow, m.current)
        fun = menu.addMenu("陪我一会儿")
        if m.quota.empty:
            item(fun, f"给{name}擦擦嘴", lambda: w.act("wipe"))
            item(fun, "拿碗接住", lambda: w.act("bowl"))
            item(fun, "问问几点重置", lambda: w.act("quota"))
            fun.addSeparator()
        if w.rig.live:
            item(fun, "向左转一圈", lambda: w.act("turn"))
            item(fun, "向右转一圈", lambda: w.act("reverse"))
            item(fun, "背过去一下", lambda: w.act("back"))
        else:
            item(fun, "转个身", lambda: w.act("turn"))
        for code, label in (("praise", "夸夸龙龙"), ("feed", "投喂抹茶马卡龙"), ("hug", "抱一下"), ("tea", "一起喝茶"),
                            ("cloud", "戳戳小泡"), ("again", "说说悄悄话")):
            item(fun, label.replace("龙龙",name), lambda code=code: w.act(code))
        item(fun, "叫醒她" if m.manual_nap or m.asleep else "抱着星星睡一会儿",
             lambda: w.act("wake" if m.manual_nap or m.asleep else "nap"))
        fun.addSeparator()
        item(fun, "停止额度小剧场" if w.theater and w.program[0]=="drool" else "额度耗尽小剧场", w.quota_preview)
        item(fun, "停止动作预览" if w.theater and w.program[0]=="wave" else "动作预览  ·  轮播", w.toggle_showcase)
        flying = fun.addMenu("飞行与表演")
        for code, label in (("fly_left", "往左飞一段"), ("fly_right", "往右飞一段"),
                            ("flutter", "原地扑扑翅膀"), ("twirl", "回身偷看"), ("bow", "鞠个躬"), ("bounce", "蹦两下")):
            action = item(flying, label, lambda code=code: w.act(code))
            action.setEnabled(not m.quota.empty and not (code.startswith("fly_") and w.reduced))
        games = fun.addMenu("桌角小剧场")
        for code, label in (("angling", "在任务栏钓鱼"), ("airmail", "放飞纸飞机"), ("soap", "吹泡泡"),
                            ("sneeze", "呆毛沾到花粉了"), ("tease", "逗她生气")):
            item(games, label, lambda code=code: w.act(code))
        if m.focus_until:
            item(menu, "结束专注", lambda: w.start_focus(0))
        else:
            timer = menu.addMenu("陪我专注")
            for minutes in (15, 25, 45, 60):
                item(timer, f"{minutes} 分钟", lambda minutes=minutes: w.start_focus(minutes))
        menu.addSeparator()
        item(menu, "选项…", w.open_options)
        item(menu, "回到屏幕下方" if w.preview else "回到屏幕右下角", w.reset_position)
        if w.preview:
            item(menu, "重播棉花糖号试飞", w.replay)
        else:
            item(menu, "打开更新礼盒…" if w.updates.pending else "检查更新…", w.updates.open)
            item(menu, "打开 Codex", lambda: w.safe(w.desktop.focus))
            if sys.platform == "darwin":
                item(menu, "另开离线试飞", lambda: w.safe(w.desktop.open_preview))
        menu.addSeparator()
        item(menu, "收进菜单栏" if sys.platform == "darwin" else "藏到托盘", w.hide)
        item(menu, "退出桌宠", w.quit_app)
    menu.aboutToShow.connect(build)
    if tray and sys.platform == "darwin":
        # Give the native menu bar a non-empty menu before its first click.
        build()
    return menu
