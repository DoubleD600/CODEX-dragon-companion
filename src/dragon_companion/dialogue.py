"""One local thread. Imports are plain messages, never prompts or account data."""
from pathlib import Path
from . import private

FORMAT = "dragon-companion/chat-1"
MAX_MESSAGES, MAX_CHARS = 600, 180000
USER_LIMIT, ANSWER_LIMIT = 4000, 8000


def clean_message(role, value):
    if role not in ("user", "assistant") or not isinstance(value, str) or not value.strip():
        raise ValueError("无效的对话内容。")
    if len(value) > (USER_LIMIT if role == "user" else ANSWER_LIMIT):
        raise ValueError("单条消息太长。请缩短后再试。")
    if any((ord(c) < 32 and c not in "\r\n\t") or 0xd800 <= ord(c) <= 0xdfff for c in value):
        raise ValueError("消息中有不能显示的字符。")
    return {"role": role, "content": value.strip()}


def validated(data):
    if (not isinstance(data, dict) or set(data) != {"format", "messages"} or data["format"] != FORMAT
            or not isinstance(data["messages"], list) or len(data["messages"]) > MAX_MESSAGES):
        raise ValueError("请选择桌宠导出的对话 JSON。")
    result = []
    for item in data["messages"]:
        if not isinstance(item, dict) or set(item) != {"role", "content"}:
            raise ValueError("只允许纯文本对话。")
        result.append(clean_message(item["role"], item["content"]))
    if sum(len(x["content"]) for x in result) > MAX_CHARS:
        raise ValueError("对话太长，无法导入。")
    return result


class Dialogue:
    def __init__(self, folder: Path):
        self.path = folder / "conversation.dat"
        self.messages, self.owner = [], ""
        self._templates, self._names = [], []
        if self.path.is_file():
            record = private.read(self.path)
            if not isinstance(record, dict) or not isinstance(record.get("owner"), str):
                raise ValueError("无法读取本机对话。")
            self.owner = record.pop("owner")
            names = record.pop("names", None)
            self._templates = validated(record)
            self._names = [""] * len(self._templates) if names is None else names
            self.messages = self._display(self._templates, self._names)

    @staticmethod
    def _display(messages, names):
        # Keep a snapshot of the nickname only for locally rendered self references.
        # History sent to the model still uses {pet}, even across restarts or renames.
        if not isinstance(names, list) or len(names) != len(messages):
            raise ValueError("无法读取本机对话。")
        result = []
        for msg, name in zip(messages, names):
            if not isinstance(name, str) or (name and (msg["role"] != "assistant" or len(name) > 12)):
                raise ValueError("无法读取本机对话。")
            content = msg["content"].replace("{pet}", name) if name else msg["content"]
            result.append(clean_message(msg["role"], content))
        return result

    def replace(self, messages, owner="", *, names=None):
        cleaned = validated({"format": FORMAT, "messages": messages})
        names = [""] * len(cleaned) if names is None else names
        display = self._display(cleaned, names)
        validated({"format": FORMAT, "messages": display})
        private.write(self.path, {"format": FORMAT, "messages": cleaned, "names": names, "owner": owner})
        self._templates, self._names = cleaned, names
        self.messages, self.owner = display, owner

    def remember(self, question, answer, owner, name=""):
        messages, names = self._templates.copy(), self._names.copy()
        if self.owner and self.owner != owner:
            raise ValueError("请先重置上一账号的对话或导入本次要使用的记录。")
        if question:
            messages.append(clean_message("user", question))
            names.append("")
        messages.append(clean_message("assistant", answer))
        names.append(name if "{pet}" in answer else "")
        sizes = [max(len(m["content"]), len(m["content"].replace("{pet}", n)) if n else 0)
                 for m, n in zip(messages, names)]
        length = sum(sizes)
        skip = 0
        while len(messages) - skip > MAX_MESSAGES or length > MAX_CHARS:
            length -= sizes[skip]
            skip += 1
        self.replace(messages[skip:], owner, names=names[skip:])
        return self.messages[-1]["content"]

    def recent(self, owner):
        if self.owner and self.owner != owner:
            raise ValueError("先重置或导入对话，避免把另一账号的记录发给新账号。")
        used, result = 0, []
        for msg in reversed(self._templates[-24:]):
            used += len(msg["content"])
            if used > 12000:
                break
            result.append(msg.copy())
        return result[::-1]

    def export_to(self, path):
        if path.resolve().is_relative_to(self.path.parent.resolve()):
            raise ValueError("请选择本机对话目录以外的位置。")
        private.write(path, {"format": FORMAT, "messages": self.messages}, public=True)

    @staticmethod
    def imported(path):
        return validated(private.read(path, public=True, limit=2 * 1024 * 1024))
