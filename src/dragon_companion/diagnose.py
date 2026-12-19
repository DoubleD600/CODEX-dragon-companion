"""Exercise the packaged renderer without logging in or touching the real pet."""
import hashlib
import json
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QImage, QPainter
from PySide6.QtWidgets import QApplication

from . import __version__
from .rig import Rig, STAGE_W, STAGE_H
from .skins import ART
from .surface import DEPLETED, SHEET, FORMAT


def verify(report: Path) -> int:
    app = QApplication.instance() or QApplication([])
    result = {"version": __version__, "ok": False}
    try:
        rig = Rig(seed=9)
        result["native"] = bool(rig.surface.lib)
        result["sheet_sha256"] = hashlib.sha256(SHEET.read_bytes()).hexdigest()
        result["depleted_sha256"] = hashlib.sha256(DEPLETED.read_bytes()).hexdigest()
        frames = []
        for skin, pose, age in (
            ("longlong", "turn", 0), ("longlong", "turn", .65), ("longlong", "turn", 2),
            ("longlong", "read", 2), ("longlong", "pat", .72), ("longlong", "wave", .9),
            ("longlong", "drool", .33), ("longlong", "drool_turn", .65), ("longlong", "drool_turn", 2),
            ("longlong", "wipe", 1.9), ("longlong", "bowl", 1.72), ("longlong", "dry_feed", 1.6),
            ("crosspet", "test", 1), ("classic", "idle", 1)
        ):
            rig.skin = skin
            image = QImage(STAGE_W, STAGE_H, FORMAT)
            image.fill(Qt.GlobalColor.transparent)
            p = QPainter(image)
            try:
                rig.paint(p, pose, 9 + age, snap_age=age)
            finally:
                p.end()
            if image.pixelColor(0, 0).alpha() or not image.pixelColor(160, 106).alpha():
                raise ValueError("Invalid transparent stage")
            frames.append(hashlib.sha256(image.constBits()).hexdigest()[:16])
        result["distinct_frames"] = len(set(frames))
        for suffix, pattern in (("webp", "crosspet/*.webp"), ("legacy", "*/*.png")):
            files = [v for v in ART.glob(pattern) if v not in (SHEET, DEPLETED)]
            result[suffix] = sum(not QImage(str(v)).isNull() for v in files)
        result["ok"] = bool(result["native"] and result["distinct_frames"] == len(frames)
                            and result["webp"] == 57 and result["legacy"] >= 32)
    except Exception as exc:
        result["error"] = type(exc).__name__
    report.write_text(json.dumps(result, indent=2), encoding="utf-8")
    app.processEvents()
    return 0 if result["ok"] else 1
