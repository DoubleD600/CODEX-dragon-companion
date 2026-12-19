"""Fold the structured event envelope into a small, text-free per-turn record."""
import json
import re
from dataclasses import dataclass
from datetime import datetime
from math import isfinite

from .models import Task


def number(value, default=0):
    if type(value) is int:
        return value if value.bit_length() < 64 else default
    return value if isinstance(value, float) and isfinite(value) else default


def timestamp(iso):
    if not isinstance(iso, str):
        return 0
    try:
        return datetime.fromisoformat(iso.replace("Z", "+00:00")).timestamp()
    except (ValueError, OSError, OverflowError):
        return 0


def clean_rates(raw):
    """Keep only the values painted in the two gauges."""
    if not isinstance(raw, dict):
        return None
    result = {}
    for slot in ("primary", "secondary"):
        data = raw.get(slot)
        if isinstance(data, dict):
            part = {k: number(data[k]) for k in ("used_percent", "window_minutes", "resets_at")
                    if number(data.get(k), None) is not None}
            if "used_percent" in part:
                result[slot] = part
    return result or None


def classify(name, hint=""):
    # Names are enough for most hosts. Codex can also wrap all tools in 'exec'.
    name = (name or "").lower()
    if name in ("wait", "wait_agent", "sleep", "list_agents"):
        return ""
    if name in ("exec", "shell", "exec_command", "shell_command", "commandexecution",
                "exec_command_begin", "exec_command_end"):
        name += " " + str(hint)[:1600].lower()
    for tokens, scene in (
        (("request_user_input", "ask_user", "approval_request"), "ask"),
        (("image_gen", "imagegen", "image_generation", "generate_image"), "draw"),
        (("web_search", "web__run", "web.run", "search_query", "web_fetch", "exa__"), "search"),
        (("spawn_agent", "collabagent", "delegate", "subagent"), "delegate"),
        (("apply_patch", "filechange", "write_file", "edit_file", "set-content", "multi_edit"), "write"),
        (("pytest", "unittest", "npm test", "cargo test", "vitest", "pnpm test",
          "go test", "npm run build", "pyinstaller", "dotnet test"), "test"),
        (("read_file", "readfile", "fetch_file", "fetch_blob", "read_mcp", "list_files", "view_image",
          "get-content", "get-childitem", "search_file", "imageview", "readresource"), "read"),
        (("exec", "terminal", "command", "shell", "write_stdin"), "run"),
    ):
        if scene == "run" and re.search(r"(?:^|[\s\x22'])\b(?:cat|ls|rg|grep|head|tail|sed)\s", name):
            return "read"
        if any(token in name for token in tokens):
            return scene
    return "think"


@dataclass
class Turn:
    state: str = "idle"
    activity: str = ""
    turn: str = ""
    used: int | None = None
    window: int | None = None
    rate: dict | None = None
    rate_at: float = 0
    tools: int = 0
    hiccups: int = 0
    started: float = 0
    acted: float = 0
    completed: float = 0
    latest: float = 0
    calls: int = 0
    items: int = 0
    call_ids: tuple = ()
    item_ids: tuple = ()
    failure_ids: tuple = ()
    explicit_turn: bool = False

    def act(self, scene, stamp, tool="", key=""):
        if not scene:
            return
        if self.state == "idle":  # Tail begins in the middle of a long turn.
            self.state = "running"
        if self.state != "running":
            return
        self.latest = stamp or self.latest
        # Hosts can emit a call, one or more nested items, or only completed
        # items. Count the larger stream. Keep IDs bounded and immutable so
        # previewing a partial line cannot mutate the committed cursor.
        if tool == "call" and (not key or key not in self.call_ids):
            self.calls += 1
            self.call_ids = (*self.call_ids[-23:], key)
        elif tool == "item" and (not key or key not in self.item_ids):
            self.items += 1
            self.item_ids = (*self.item_ids[-23:], key)
        self.tools = max(self.calls, self.items)
        if scene == "oops" and (not key or key not in self.failure_ids):
            self.hiccups += 1
            self.failure_ids = (*self.failure_ids[-23:], key)
        self.activity, self.acted = scene, stamp

    def feed(self, raw):
        # Never interpret a piece of dialogue / command output as an event.
        head = raw[:512]
        if not any(k in head for k in (b'"event_msg"', b'"response_item"', b'"compacted"')):
            return
        if b'"response_item"' in head and not any(
                k in head for k in (b'"function_call"', b'"custom_tool_call"', b'"web_search_call"',
                                    b'"image_generation_call"', b'"request_user_input"')):
            return
        obj = json.loads(raw)
        category = obj.get("type")
        p = obj.get("payload") or {}
        kind = p.get("type")
        stamp = timestamp(obj.get("timestamp"))
        if category == "response_item":
            if kind in ("function_call", "custom_tool_call", "web_search_call", "image_generation_call"):
                name = p.get("name") or kind
                scene = classify(name, p.get("input") or p.get("arguments"))
                self.act(scene, stamp, tool="call", key=p.get("call_id") or "")
            return
        if category == "compacted":
            self.act("compact", stamp)
            return
        if category != "event_msg":
            return
        if (self.explicit_turn and p.get("turn_id") and str(p["turn_id"]) != self.turn
                and kind not in ("task_started", "turn_started", "token_count")):
            return  # e.g. a late completion for the previously interrupted turn
        if kind in ("task_started", "turn_started"):
            self.state, self.activity = "running", "think"
            self.explicit_turn = bool(p.get("turn_id"))
            self.turn = str(p.get("turn_id") or stamp or "")
            self.started = self.acted = self.latest = stamp
            self.completed = self.tools = self.hiccups = 0
            self.items = self.calls = 0
            self.call_ids = self.item_ids = self.failure_ids = ()
            self.window = number(p.get("model_context_window"), self.window)
        elif kind in ("task_complete", "turn_completed", "task_failed", "turn_aborted", "turn_failed"):
            if kind == "turn_aborted":
                self.state = "stopped"
            else:
                self.state = "blocked" if "failed" in kind else "ready"
            self.completed = self.latest = stamp
            self.turn = str(p.get("turn_id") or self.turn)
            self.activity = ""
        elif kind == "token_count":
            info = p.get("info") or {}
            self.used = number((info.get("last_token_usage") or {}).get("input_tokens"), self.used)
            self.window = number(info.get("model_context_window"), self.window)
            rate = clean_rates(p.get("rate_limits"))
            if rate and stamp >= self.rate_at:
                self.rate, self.rate_at = rate, stamp
            if self.state == "running":
                self.latest = stamp or self.latest
        elif kind in ("context_compacted", "context_compaction_started"):
            self.act("compact", stamp)
        elif kind in ("request_user_input", "approval_request", "exec_approval_request", "apply_patch_approval_request"):
            self.act("ask", stamp)
        elif kind in ("user_input_received", "approval_response", "user_message"):
            self.act("think", stamp)
        elif kind in ("item_completed", "item_started"):
            item = p.get("item") or {}
            item_type = (item.get("type") or "").replace("_", "").lower()
            if item_type in ("reasoning", "agentmessage", "usermessage"):
                if self.state == "idle":
                    self.act("think", stamp)
                if self.state == "running":
                    self.latest = stamp or self.latest
                    if item_type == "usermessage" and self.activity == "ask":
                        self.act("think", stamp)
                return
            if item_type in ("commandexecution", "mcptoolcall", "filechange", "websearch",
                             "imageview", "imagegeneration", "collabagenttoolcall", "contextcompaction",
                             "requestuserinput", "extension", "dynamictoolcall"):
                scene = {"contextcompaction": "compact", "websearch": "search",
                         "imagegeneration": "draw", "requestuserinput": "ask",
                         "extension": "draw" if "generationId" in item else ""}.get(item_type)
                if scene is None:
                    scene = classify(item.get("tool") or item_type, item.get("command", ""))
                if item.get("status") in ("declined", "failed") or number(item.get("exit_code", item.get("exitCode"))):
                    scene = "oops"
                key = item.get("id") or ""
                count = kind == "item_completed" or key
                self.act(scene, stamp, tool="item" if count else "", key=key)
        elif kind in ("exec_command_begin", "exec_command_end", "patch_apply_begin", "patch_apply_end",
                      "web_search_begin", "web_search_end", "mcp_tool_call_begin", "mcp_tool_call_end"):
            scene = "write" if kind.startswith("patch") else classify(
                (p.get("invocation") or {}).get("tool") or kind, p.get("command", ""))
            if number(p.get("exit_code")) or p.get("success") is False:
                scene = "oops"
            key = p.get("call_id", "")
            self.act(scene, stamp, tool="item" if key or kind.endswith("_end") else "", key=key)

    def task(self, task_id, title, updated, project, project_key):
        return Task(task_id, title, self.state, self.used, self.window, self.latest or updated,
                    self.activity, project, project_key, self.turn, self.tools, self.hiccups,
                    self.started, self.acted, self.completed)
