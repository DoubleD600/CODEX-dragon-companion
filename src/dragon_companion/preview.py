"""A self-contained, fictional first flight. No desktop, logs or files."""
from time import time

from .config import Settings
from .models import Snapshot, Task


def settings():
    return Settings(provider="preview", desktop_processes=(), desktop_command=(),
                    task_url="", new_chat_url="", refresh_seconds=1.5)


class FirstFlight:
    def __init__(self):
        self.restart()

    def restart(self):
        self.started = time()

    def snapshot(self):
        now = time()
        start = self.started
        elapsed = max(0., now-start)
        # Leave the project complete after one run. Replay is explicit.
        activity, since = ("read",0) if elapsed<12 else ("write",12) if elapsed<23 else ("test",23)
        done = elapsed >= 33
        used = 28 if elapsed < 23 else 86 if elapsed < 44 else 100 if elapsed < 66 else 3
        primary = dict(used_percent=used,window_minutes=300,resets_at=start+66+(18000 if elapsed>=66 else 0))
        secondary = dict(used_percent=16,window_minutes=10080,resets_at=start+5*86400)
        task = Task(id="demo", title="测试棉花糖飞船的着陆程序", project="云朵港 · 演示",
                    project_key="cloudport", state="ready" if done else "running",
                    activity="" if done else activity, updated_at=start+min(elapsed,33),
                    activity_at=start+since, started_at=start, completed_at=start+33 if done else 0,
                    context_used=int(23000+min(elapsed,33)*550), context_window=200000,
                    turn=str(int(start)), tools=int(min(elapsed,33)//4))
        return Snapshot([task], dict(primary=primary,secondary=secondary),rate_at=now)
