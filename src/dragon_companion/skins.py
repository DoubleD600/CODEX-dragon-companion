"""User selectable artwork. Each skin has a single consistent visual source."""
from functools import lru_cache
from pathlib import Path
from math import sin

from PySide6.QtGui import QImage
from PySide6.QtCore import Qt

ART = Path(__file__).parent / "assets"
SKINS = {"live2d": "龙龙 · Live2D", "longlong": "龙龙 · 原画",
         "crosspet": "CrossPet · 白龙动作集", "classic": "初版 · 白发龙娘"}
POSES = {
    "huff":"annoyed", "hot":"redhot", "cool":"coaxed", "sneeze":"surprised", "catch":"happy",
    "angling":"listening", "soap":"puffed", "steps":"stretch", "sip":"greet_afternoon",
    "ledge_sleep":"sleeping", "ledge_up":"idle-2", "airmail":"roll_call",
    "idle": "idle", "read": "reading", "write": "writing", "run": "running", "test": "running",
    "think": "thinking", "ask": "asking", "search": "searching", "delegate": "delegating",
    "draw": "drawing", "compact": "compact", "oops": "oops", "done": "happy", "proud": "proud",
    "wink": "greet_morning", "wave": "roll_call", "boop": "surprised", "tail": "surprised",
    "combo": "puffed", "cloud": "listening", "rain": "surprised", "hum": "hum", "tea": "greet_afternoon",
    "lift": "annoyed", "drop": "surprised", "pat": "pat", "pet": "coaxed", "hug": "coaxed-2",
    "sleep": "sleeping", "yawn": "yawn", "stretch": "stretch", "wake": "surprised",
    "wing": "happy", "horn": "annoyed", "flick": "puffed", "dizzy": "dizzy", "sulk": "sulk",
    "forgive": "forgiven", "snack": "greet_noon", "share": "happy", "full": "puffed",
    "peek": "listening", "look": "idle-3", "turn": "sulk", "back": "sulk", "bye": "bye"
}
COSTUMES = {"spring": "春节", "lantern": "元宵", "dragonboat": "端午", "midautumn": "中秋",
            "national": "国庆", "halloween": "万圣节", "christmas": "圣诞", "newyear": "元旦"}


def crosspet_frame(pose, age, blink, kind, costume, hour, edge):
    if edge:
        return "edge_left" if edge < 0 else "edge_right"
    if pose == "edge_peek":
        return "edge_left_peek" if kind == "left" else "edge_right_peek"
    if kind == "refill":
        return "reset"
    if kind == "low":
        return "tired"
    if pose == "wave" and kind in ("morning", "noon", "afternoon", "evening", "night"):
        return "greet_dawn" if hour < 6 else "greet_" + kind
    if pose == "sulk" and age < 1.45:
        return "redhot"
    if pose == "turn":
        return "idle-3" if age < 1.2 else "sulk" if age < 3.45 else "listening"
    if pose in ("multi", "swamped"):
        return ("busy" if pose == "multi" else "swamped") + ("_left" if int(age * 1.75) % 2 else "_right")
    if (pose == "idle" or kind == "outfit") and costume in COSTUMES:
        return "fest_" + costume
    if pose == "idle":
        if 7.5 < age % 18 < 10.5:
            return "idle-2"
        if 14 < age % 18 < 16:
            return "idle-3"
        if blink > .48:
            return "idle-blink"
    return POSES.get(pose, "idle")


def classic_frame(pose, age):
    key = "idle"
    if pose in ("read", "write", "test", "run", "think", "delegate", "draw", "compact", "search"):
        key = "running"
    elif pose in ("sleep", "sulk", "oops"):
        key = "failed"
    elif pose in ("peek", "look", "ask", "lift"):
        key = "review"
    elif pose != "idle":
        key = "waiting"
    return f"{key}/{int(age * 6) % (8 if key == 'failed' else 6):02}.png"


@lru_cache(maxsize=14)
def image_at(key):
    path = ART / key if key.endswith(".png") else ART / "crosspet" / (key + ".webp")
    im = QImage(str(path)).convertToFormat(QImage.Format.Format_ARGB32_Premultiplied)
    if im.isNull():
        raise RuntimeError(f"Cannot load {path.name}")
    return im


@lru_cache(maxsize=20)
def resized(key, height):
    im = image_at(key)
    return im.scaledToHeight(min(im.height(), height), Qt.TransformationMode.SmoothTransformation)


def direction(pose, age, gaze):
    """Use actual side and rear views instead of mirroring the hair ornament."""
    if pose in ("turn", "sulk", "back"):
        if age < .36:
            return 0
        if age < 1.06:
            return 1
        if pose != "turn" or age < 3.25:
            return 2
        return 1 if age < 4.05 else 0
    if pose == "look" or (pose == "cloud" and age > .58):
        return 1
    if pose in ("drop", "wake") and age < .4:
        return 1
    return 0
