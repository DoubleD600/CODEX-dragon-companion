"""Context menus keep less frequent commands off the desktop."""
import sys

from PySide6.QtCore import Qt
from PySide6.QtGui import QCursor
from PySide6.QtWidgets import QMenu

from .skins import SKINS, COSTUMES
from .identity import ask_name, menu_text
from .breaks import NAMES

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


def choose_interval(w, kind):
    from PySide6.QtWidgets import QInputDialog
    value, ok = QInputDialog.getInt(w, "提醒间隔", NAMES[kind] + "，每隔多少分钟提醒？",
                                    w.breaks.minutes[kind] or 45, 1, 240)
    if ok:
        w.set_break(kind, value)


def fill_breaks(w, menu):
    for kind, title in NAMES.items():
        current = w.breaks.minutes[kind]
        state = f"{current} 分钟" if current else "关闭"
        sub = menu.addMenu(title + "  ·  " + state)
        for n in sorted({0, 30, 45, 60, 90, 120, current}):
            item(sub, f"每 {n} 分钟" if n else "关闭",
                 lambda key=kind, n=n: w.set_break(key, n), n == current)
        item(sub, "自定义间隔…", lambda key=kind: choose_interval(w, key))
        sub.addSeparator()
        item(sub, "现在提醒一次", lambda key=kind: w.remind(key, sample=True))
        if current:
            item(sub, "刚喝过了" if kind == "water" else "刚活动过了",
                 lambda key=kind: w.break_answer(key, False))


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
        if not w.preview:
            break_menu = menu.addMenu("喝水与久坐提醒")
            fill_breaks(w, break_menu)
        games = fun.addMenu("桌角小剧场")
        for code, label in (("angling", "在任务栏钓鱼"), ("airmail", "放飞纸飞机"), ("soap", "吹泡泡"),
                            ("sneeze", "呆毛沾到花粉了"), ("tease", "逗她生气")):
            item(games, label, lambda code=code: w.act(code))
        item(menu, "改名字…", lambda: ask_name(w))
        art = menu.addMenu(f"{name}的外观")
        for skin, label in SKINS.items():
            item(art, label.replace("龙龙",name), lambda k=skin: w.set_skin(k), w.rig.skin == skin and not w.rig.costume)
        clothes = art.addMenu("CrossPet 节日装")
        for key, label in COSTUMES.items():
            item(clothes, label, lambda k=key: w.set_skin("crosspet",k), w.rig.costume == key)
        art.addSeparator()
        item(art, "让小泡一直陪在身边", w.toggle_friend, w.rig.friend)
        if m.focus_until:
            item(menu, "结束专注", lambda: w.start_focus(0))
        else:
            timer = menu.addMenu("陪我专注")
            for minutes in (15, 25, 45, 60):
                item(timer, f"{minutes} 分钟", lambda minutes=minutes: w.start_focus(minutes))
        menu.addSeparator()
        chatter = menu.addMenu("说话频率")
        for key, label in (("lively", "爱吐槽"), ("normal", "偶尔搭话"), ("quiet", "只在互动时说话")):
            item(chatter, label, lambda key=key: w.set_chatter(key), m.level == key)
        prefs = menu.addMenu("大小和偏好")
        for scale in (.7, .85, 1, 1.2, 1.5, 1.8):
            item(prefs, f"{round(scale * 100)}%", lambda s=scale: w.resize_pet(s), abs(w.zoom - scale) < .01)
        prefs.addSeparator()
        if sys.platform in ("win32", "darwin"):
            item(prefs, "轻提示音", lambda: w.toggle("sound"), w.sound)
            item(prefs, "本机朗读台词", lambda: w.toggle("tts"), w.tts)
        item(prefs, "减少动态效果", lambda: w.toggle("reduced"), w.reduced)
        item(prefs, "贴边探头  ·  左、右、下", lambda: w.toggle("dock"), w.dock)
        item(prefs, "回到屏幕下方" if w.preview else "回到屏幕右下角", w.reset_position)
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
