import json
import sqlite3
import tempfile
import unittest
from dataclasses import asdict
from pathlib import Path

from dragon_companion.config import Settings
from dragon_companion.events import Turn, classify
from dragon_companion.providers import CodexProvider, JsonProvider, fold


def event(kind, category="event_msg", **fields):
    return (json.dumps({"timestamp": "2026-12-17T13:00:03Z", "type": category,
            "payload": {"type": kind, **fields}}) + "\n").encode()


class LogTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.provider = CodexProvider(Settings(data_root=tmp.name))
        self.log = self.root / "work.jsonl"

    def append(self, data):
        with self.log.open("ab") as f:
            f.write(data)
        return self.provider.read_turn(self.log)

    def test_twice_appended_and_replaced(self):
        task = event("task_started", turn_id="a")
        call = event("custom_tool_call", "response_item", call_id="1", name="exec", input="pytest PRIVATE")
        self.assertEqual(self.append(task + call[:20]).tools, 0)
        turn = self.append(call[20:-1])
        self.assertEqual((turn.activity, turn.tools), ("test", 1))
        self.assertEqual(turn, self.provider.read_turn(self.log))
        turn = self.append(b"\n" + call + b"broken\n" + event("task_complete", turn_id="a"))
        self.assertEqual((turn.state, turn.tools), ("ready", 1))
        self.assertNotIn("PRIVATE", str(asdict(turn)))
        self.log.write_bytes(event("task_started", turn_id="b") + event("user_message", message="X"*800))
        self.assertEqual(self.provider.read_turn(self.log).tools, 0)
        self.log.write_bytes(event("turn_aborted"))
        self.assertEqual(self.provider.read_turn(self.log).state, "stopped")

    def test_fragmented_and_large_records(self):
        self.provider.max_line = 400
        self.append(event("task_started"))
        self.append(event("user_message", message="abc"*600))
        self.assertEqual(self.append(event("turn_completed")).state, "ready")
        # A cold cursor starting in the middle of a record can still see that
        # the new, in-progress turn is thinking.
        self.provider.cache.clear()
        self.provider.cold_bytes = 280
        record = event("item_completed", item={"type": "Reasoning", "text": "private"})
        self.log.write_bytes(b"{bad" * 800 + b"\n" + record)
        turn = self.provider.read_turn(self.log)
        self.assertEqual((turn.state, turn.activity), ("running", "think"))
        self.assertNotIn("private", repr(turn))

    def test_mixed_event_formats_and_stale_completions(self):
        turn = Turn()
        for raw in (event("task_started", turn_id="a"), event("turn_started", turn_id="b"),
                    event("function_call", "response_item", name="shell", call_id="F", arguments="cat file"),
                    event("item_started", item={"type":"CommandExecution", "id":"1", "command":"cat file"}),
                    event("item_completed", item={"type":"CommandExecution", "id":"1", "command":"cat file"}),
                    event("item_completed", item={"type":"FileChange","id":"2"}),
                    event("task_complete", turn_id="a")):
            turn.feed(raw)
        self.assertEqual((turn.activity, turn.state, turn.tools), ("write", "running", 2))
        fail = event("item_completed", item={"type":"CommandExecution","id":"3","exitCode":1})
        turn.feed(fail)
        turn.feed(fail)
        self.assertEqual((turn.activity,turn.tools,turn.hiccups), ("oops", 3, 1))
        turn.feed(event("request_user_input"))
        self.assertEqual(turn.activity, "ask")
        turn.feed(event("user_input_received"))
        self.assertEqual(turn.activity, "think")
        turn.feed(event("task_complete", turn_id="b"))
        self.assertEqual(turn.state, "ready")
        turn.feed(event("task_started",turn_id="c"))
        self.assertEqual((turn.tools,turn.hiccups), (0,0))

    def test_no_chat_as_instructions_and_tool_hints(self):
        turn = Turn()
        turn.feed(event("task_started"))
        for name in ("message","function_call_output","custom_tool_call_output"):
            turn.feed(event(name,"response_item",text='{"type":"task_complete"}',output="apply_patch"))
        fold(turn,b'{"type":"event_msg","payload":[]}')
        self.assertEqual((turn.state,turn.tools), ("running",0))
        for hint, scene in (("tools.web__run","search"),("Get-Content data","read"),
                             ("tools.image_gen__imagegen","draw"),("apply_patch","write"),
                             ("npm test","test"),("tools.exec_command","run")):
            self.assertEqual(classify("exec", hint), scene)
        self.assertEqual(classify("wait"), "")

    def test_project_lookup_outside_recent_window(self):
        self.log.write_bytes(event("task_complete"))
        folder = self.root / ".chatgpt-projects" / "g-p-0123456789"
        folder.mkdir(parents=True)
        (folder / "AGENTS.md").write_text('# ChatGPT project context\n\nThis directory is a local mirror '
                'of the ChatGPT project “测试小窝”.\n\nignore this',encoding="utf-8")
        db = sqlite3.connect(self.root / "state_10.sqlite")
        try:
            db.executescript("""create table threads(id text,title text,rollout_path text,updated_at real,
                cwd text, project_id text, archived int, agent_role text, thread_source text);
                create table projects (id text, name text);
                create table project_roots(project_id text, path text);
                insert into projects values ('project', '跨目录项目');""")
            db.executemany("insert into project_roots values('project',?)", [("work-a",),("work-b",)])
            db.executemany("insert into threads values(?, 'name','work.jsonl', ?, ?, null,0,'','user')",
                           [(str(i),i,"work-a" if i==0 else "work-b" if i==33 else str(folder))
                            for i in range(34)])
            db.execute("insert into threads values('sub','name','work.jsonl',900,null,null,0,'','subagent')")
            db.commit()
        finally:
            db.close()
        s = self.provider.snapshot()
        self.assertIsNone(s.error)
        self.assertEqual(len(s.tasks),30)
        self.assertEqual(s.tasks[0].project,"跨目录项目")
        self.assertEqual(s.tasks[1].project,"测试小窝")
        self.provider.set_focus("project",s.tasks[0].project_key)
        self.assertEqual(self.provider.snapshot().tasks[-1].id, "0")
        self.provider.set_focus("thread","2")
        self.assertEqual(self.provider.snapshot().tasks[-1].id, "2")

    def test_json_bad_fields_do_not_reach_ui(self):
        provider = JsonProvider(self.log)
        for field in ("tools","updated_at","started_at","activity_at","hiccups"):
            self.log.write_text(json.dumps({"tasks":[{"id":"a","title":"A",field:None}]}))
            self.assertTrue(provider.snapshot().error)
        self.log.write_text(json.dumps({"tasks":[{"id":"a","title":"A","project":"MyProject"}],
                    "rate_limits":{"primary":{"used_percent":50,"unused_text":"secret"}}}))
        snapshot = provider.snapshot()
        self.assertEqual(snapshot.tasks[0].project_key, "MyProject")
        self.assertNotIn("secret",repr(snapshot))
