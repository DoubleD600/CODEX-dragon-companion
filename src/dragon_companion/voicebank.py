"""Offline recordings are addressed only by authored phrases, never by the dialogue."""
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile
from .lines import LINES
from .identity import DEFAULT_NAME

ARCHIVE = Path(__file__).parent / "assets" / "voice" / "dragon.bank"
EXTRA = {
    "demo": "按住 Shift 左右拖，让我转个身。",
    "rename": "新名字收到！小泡，帮我换个名牌。",
    "offline": "暂时没收到任务。我先守着。",
    "report": "主人，刚才的进展我记在气泡里啦。",
    "quota": "额度写在气泡里啦，一起看看吧。",
    "many_done": "刚刚有好几条会话交卷啦，先看最近这条？",
    "outfit": "换好啦，主人看看！",
}


def scripts():
    phrases = {s for rows in LINES.values() for s in rows if "{n}" not in s}
    return phrases | {s.replace(DEFAULT_NAME, "本龙") for s in phrases if DEFAULT_NAME in s} | set(EXTRA.values())


def filename(phrase):
    return sha256(phrase.encode("utf8")).hexdigest()[:24] + ".mp3"


def recording(beat, name):
    if beat.generated or not beat.text:
        return ""
    for template in LINES.get(beat.kind, LINES["idle"]):
        if template.replace(DEFAULT_NAME, name) == beat.text and "{n}" not in template:
            return template if name == DEFAULT_NAME else template.replace(DEFAULT_NAME, "本龙")
    if beat.text.startswith("刚刚有 ") and beat.text.endswith(" 条会话交卷啦，先看最近这条？"):
        return EXTRA["many_done"]
    return EXTRA.get(beat.kind, "")


def read(phrase):
    with ZipFile(ARCHIVE) as bank:
        return bank.read(filename(phrase))
