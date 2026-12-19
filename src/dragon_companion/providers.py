"""Read-only Codex adapter. Incremental cursors live only in this process."""
import hashlib
import json
import os
import re
import sqlite3
from contextlib import closing
from dataclasses import dataclass, replace
from functools import lru_cache
from pathlib import Path

from .events import Turn, clean_rates, number
from .models import Snapshot, Task


class JsonProvider:
    def __init__(self, path):
        self.path = Path(path)

    def snapshot(self):
        try:
            data = json.loads(self.path.read_text(encoding="utf-8-sig"))
            tasks = []
            for row in data.get("tasks", []):
                obj = Task(**row)
                # Portable sources may use a display name as their only project key.
                if not all(isinstance(v, str) for v in (obj.id, obj.title, obj.state, obj.activity,
                                                       obj.project, obj.project_key, obj.turn)):
                    raise ValueError("会话字段需要文本")
                for field in ("updated_at", "started_at", "activity_at", "completed_at", "tools", "hiccups",
                              "context_used", "context_window"):
                    value = getattr(obj, field)
                    if value is None and field in ("context_used", "context_window"):
                        continue
                    if number(value, None) is None:
                        raise ValueError("时间和计数需要数字")
                tasks.append(replace(obj, project_key=obj.project_key or obj.project))
            error = data.get("error")
            if error and not isinstance(error, str):
                raise ValueError("错误说明需要文本")
            return Snapshot(tasks, clean_rates(data.get("rate_limits")), error or None, number(data.get("rate_at")))
        except (OSError, ValueError, TypeError, AttributeError) as exc:
            return Snapshot(error=f"数据源不可用：{exc}")


@dataclass
class Cursor:
    identity: tuple
    size: int
    changed: int
    checkpoint: bytes
    offset: int
    turn: Turn
    preview: Turn


def normalized(path):
    return (path or "").replace("\\", "/").rstrip("/").removeprefix("//?/")


@lru_cache(maxsize=80)
def mirror_name(path):
    # Only the fixed, generated project header. Do not read project sources,
    # arbitrary instructions or workspace files for the character's dialogue.
    try:
        with (path / "AGENTS.md").open("rb") as stream:
            header = stream.read(640).decode("utf-8-sig", "ignore").replace("\r", "")
        m = re.match(r'# ChatGPT project context\n\nThis directory is a local mirror of the '
                     r'ChatGPT project “([^\n”]{1,160})”\.', header)
        return " ".join(m.group(1).split()) if m else ""
    except OSError:
        return ""


def project_index(conn):
    """A thread can have a workspace path but no project_id (e.g. ChatGPT mirrors)."""
    try:
        names = {str(key): " ".join(name.split()) for key, name in conn.execute(
            "select id, name from projects where name is not null") if isinstance(name, str)}
    except sqlite3.OperationalError:
        return {}, {}
    roots = {}
    try:
        for key, path in conn.execute("select project_id, path from project_roots"):
            if not isinstance(path, str) or not path:
                continue
            key = str(key)
            folder = os.path.normcase(normalized(path))
            if folder in roots and roots[folder] != key:
                roots[folder] = None  # never merge two projects sharing a folder
            else:
                roots[folder] = key
    except sqlite3.OperationalError:
        pass
    return names, roots


def project_info(cwd, project, index=None):
    path = normalized(cwd)
    names, roots = index or ({}, {})
    folder = os.path.normcase(path)
    key = project or roots.get(folder) or folder
    if not key:
        return "", ""
    label = names.get(str(key)) or path.rsplit("/", 1)[-1]
    if label.startswith("g-p-") or not label:
        label = "ChatGPT 项目 · " + str(key)[-5:].upper()
    return label[:64], hashlib.sha256(str(key).encode()).hexdigest()[:24]


def fold(state, raw):
    try:
        state.feed(raw)
    except (ValueError, TypeError, AttributeError, KeyError, OverflowError, RecursionError):
        pass  # A malformed event must not hide later completions.


class CodexProvider:
    cold_bytes = 1024 * 1024
    max_line = 2 * 1024 * 1024

    def __init__(self, settings):
        self.root = settings.codex_home
        self.database = Path(settings.database).expanduser() if settings.database else None
        self.cache = {}
        self.focus = ("auto", "")

    def set_focus(self, scope, key):
        self.focus = (scope, key)  # One immutable pair shared with the polling worker.

    @staticmethod
    def checkpoint(stream, size):
        stream.seek(max(0, size - 96))
        return hashlib.blake2s(stream.read(min(96, size)), digest_size=12).digest()

    def read_turn(self, path):
        old = self.cache.get(path)
        try:
            stat = path.stat()
            size, changed = stat.st_size, stat.st_mtime_ns
            identity = (stat.st_dev, stat.st_ino)
            if old and (identity, size, changed) == (old.identity, old.size, old.changed):
                return old.preview
            with path.open("rb") as stream:
                if (old and old.identity == identity and old.size < size and
                        old.checkpoint == self.checkpoint(stream, old.size)):
                    turn, offset = replace(old.turn), old.offset
                else:
                    turn = Turn()
                    offset = max(0, size - self.cold_bytes)
                    if offset:
                        stream.seek(offset - 1)
                        stream.readline(size - offset + 1)
                        offset = stream.tell()
                stream.seek(offset)
                preview = turn
                # A final valid event without LF is previewed but not committed until
                # the next append. Both partial writes and retries are idempotent.
                while offset < size:
                    raw = stream.readline(min(self.max_line, size - offset))
                    if not raw:
                        break
                    if raw.endswith(b"\n"):
                        fold(turn, raw)
                        offset = stream.tell()
                    elif stream.tell() == size:
                        preview = replace(turn)
                        fold(preview, raw)
                        break
                    else:
                        # Large image/output records are irrelevant to the pet.
                        while raw and not raw.endswith(b"\n") and stream.tell() < size:
                            raw = stream.readline(min(65536, size - stream.tell()))
                        offset = stream.tell()
                self.cache[path] = Cursor(identity, size, changed, self.checkpoint(stream, size),
                                          offset, turn, preview)
                return preview
        except FileNotFoundError:
            return Turn(state="unavailable")
        except OSError:
            return Turn(state="unknown")

    def read_log(self, path):
        turn = self.read_turn(self.root / path)
        return turn.state, turn.used, turn.window, turn.rate, turn.rate_at

    def rows(self, conn, index=None):
        columns = {row[1] for row in conn.execute("PRAGMA table_info(threads)")}
        if not {"id", "title", "rollout_path", "updated_at"} <= columns:
            return None
        title = "coalesce(nullif(trim(name),''),title)" if "name" in columns else "title"
        filters = ["rollout_path is not null"]
        for col, expr in (("archived", "coalesce(archived,0)=0"), ("agent_role", "coalesce(agent_role,'')=''"),
                          ("thread_source", "coalesce(thread_source,'') not in ('subagent','guardian_review')")):
            if col in columns:
                filters.append(expr)
        fields = [col if col in columns else "null" for col in ("cwd", "project_id")]
        query = (f"select id,substr({title},1,160),rollout_path,updated_at,{','.join(fields)} "
                 f"from threads where {' and '.join(filters)}")
        order = " order by updated_at desc"
        recent = conn.execute(query + order + " limit 30").fetchall()
        mode, key = self.focus
        if mode == "thread" and key and not any(row[0] == key for row in recent):
            recent += conn.execute(query + " and id=? limit 1", (key,)).fetchall()
        elif mode == "project" and key:
            # Only metadata is scanned here. Include pinned projects even after
            # thirty other chats have been opened.
            seen = {r[0] for r in recent}
            target = conn.execute(query + order)
            extra = 0
            for row in target:
                if row[0] not in seen and project_info(row[4], row[5], index)[1] == key:
                    recent.append(row)
                    extra += 1
                    if extra >= 8:
                        break
        return recent

    def snapshot(self):
        def version(path):
            suffix = path.stem.split("_")[-1]
            return int(suffix) if suffix.isdigit() else -1

        try:
            database = self.database or max(self.root.glob("state_*.sqlite"), key=version, default=None)
            if not database or not database.exists():
                return Snapshot(error="未找到 Codex 数据源，可在 config.json 配置 data_root")
            with closing(sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True, timeout=1)) as conn:
                index = project_index(conn)
                rows = self.rows(conn, index)
            if rows is None:
                return Snapshot(error="当前 Codex 数据库结构不受支持")
            tasks, latest, latest_at, used_paths = [], None, 0, set()
            for task_id, title, raw_path, stamp, cwd, project in rows:
                if not raw_path:
                    continue
                path = self.root / raw_path
                used_paths.add(path)
                turn = self.read_turn(path)
                if turn.rate and turn.rate_at >= latest_at:
                    latest, latest_at = turn.rate, turn.rate_at
                label, key = project_info(cwd, project, index)
                folder = Path(normalized(cwd))
                if (label.startswith("ChatGPT 项目 · ") and folder.parent == self.root / ".chatgpt-projects"
                        and re.fullmatch(r"g-p-[a-zA-Z0-9-]+", folder.name)):
                    label = mirror_name(folder)[:64] or label
                tasks.append(turn.task(str(task_id), " ".join((title or "未命名对话").split()),
                                       number(stamp), label, key))
            self.cache = {k: v for k, v in self.cache.items() if k in used_paths}
            return Snapshot(tasks, latest, rate_at=latest_at)
        except (OSError, sqlite3.Error) as exc:
            return Snapshot(error=f"数据源暂不可用：{exc}")


def make_provider(settings):
    if settings.provider == "json":
        return JsonProvider(settings.snapshot_file)
    if settings.provider == "codex":
        return CodexProvider(settings)
    raise ValueError(f"Unsupported provider: {settings.provider}")
