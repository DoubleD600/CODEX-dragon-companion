"""Personal preferences live outside the program. Never persist chat text or paths."""
import json
import logging
from math import isfinite
from pathlib import Path
from .skins import SKINS, COSTUMES
from .identity import nickname


def read_prefs(path):
    if not path or not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            return {}
        prefs = {k: data[k] for k in ("sound", "tts", "reduced_motion", "dock", "friend",
                                      "chat_ai", "dragon_mode", "scene_ai", "tab_complete", "fine", "allow_move")
                 if isinstance(data.get(k), bool)}
        for key in ("water_minutes", "move_minutes"):
            if type(data.get(key)) is int and 0 <= data[key] <= 240:
                prefs[key] = data[key]
        if data.get("dock_hint") in ("side", "bottom"):
            prefs["dock_hint"] = data["dock_hint"]
        if isinstance(data.get("audio"), dict):
            from .speech import options
            prefs["audio"] = options(data["audio"])
        if "pet_name" in data:
            try:
                prefs["pet_name"] = nickname(data["pet_name"])
            except ValueError:
                pass
        for k, allowed in (("skin", SKINS), ("costume", COSTUMES)):
            if isinstance(data.get(k), str) and data[k] in allowed:
                prefs[k] = data[k]
        if data.get("chatter") in ("normal", "lively", "quiet"):
            prefs["chatter"] = data["chatter"]
        if isinstance(data.get("scale"), (int, float)) and isfinite(data["scale"]):
            prefs["scale"] = data["scale"]
        if all(isinstance(data.get(k), int) and abs(data[k]) < 500000 for k in ("x", "y")):
            prefs.update(x=data["x"], y=data["y"])
        if data.get("scope") in ("thread", "project") and isinstance(data.get("key"), str) and data["key"]:
            prefs.update(scope=data["scope"], key=data["key"])
        return prefs
    except (OSError, ValueError):
        logging.warning("Preferences unavailable, using defaults")
        return {}


def save_prefs(path: Path | None, data):
    if not path:
        return
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        temp = path.with_suffix(".tmp")
        temp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        temp.replace(path)
    except OSError:
        logging.warning("Unable to save companion preferences")
