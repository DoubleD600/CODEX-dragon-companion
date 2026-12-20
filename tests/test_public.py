"""Keep the release demo separate from private runtime data."""
import json
from pathlib import Path
import runpy
import unittest
from unittest.mock import patch

from dragon_companion.config import Settings
from dragon_companion.desktop import DesktopAdapter
from dragon_companion.providers import JsonProvider, make_provider

ROOT = Path(__file__).resolve().parents[1]
PACK = runpy.run_path(str(ROOT / "scripts/package.py"))


class PublicTests(unittest.TestCase):
    def test_demo_is_offline_and_uses_only_synthetic_data(self):
        options = Settings.load(ROOT / "examples/demo.json")
        with patch("dragon_companion.providers.CodexProvider", side_effect=AssertionError):
            provider = make_provider(options)
            self.assertIsInstance(provider, JsonProvider)
            self.assertEqual(provider.path, ROOT / "examples/snapshot.json")
            data = provider.snapshot()
            self.assertFalse(data.error)
            self.assertEqual([(t.id, t.title, t.project, t.project_key) for t in data.tasks],
                             [("demo", "测试棉花糖飞船的着陆程序", "云朵港", "demo-cloudport")])
            self.assertEqual(data.tasks[0].activity, "test")
            self.assertEqual(data.rate_limits["primary"]["used_percent"], 28)
        with patch.object(DesktopAdapter, "open_url", side_effect=AssertionError):
            desktop = DesktopAdapter(options)
            desktop.open_task("demo")
            desktop.new_chat()
            self.assertFalse(desktop.focus())

    def test_release_manifest(self):
        files = [p.relative_to(ROOT) for p in PACK["source_files"]()]
        self.assertEqual(len(files), len(set(files)))
        for path in files:
            PACK["check_public_path"](path)
            self.assertTrue((ROOT / path).is_file(), path)
        self.assertEqual({p.name for p in files if p.parts[0] == "examples"},
                         {"demo.json", "snapshot.json", "snapshot.schema.json"})
        for name in ("docs/media/longlong.webp", "docs/INTEGRATION.md", "docs/GUIDE.md",
                     "docs/LIVE2D.md", "docs/media/live2d.webp", "docs/media/angles.png",
                     "docs/media/expressions.png", "Preview-Longlong.cmd",
                     "vendor/purism/LICENSE", "author/moc3/LICENSE", "author/assets/prompt.md",
                     "src/dragon_companion/assets/models/Longlong/Longlong.moc3"):
            self.assertIn(Path(name), files)
        self.assertTrue(all(p.relative_to(ROOT) in files for p in PACK["model_files"]()))
        self.assertFalse(any(path.suffix.lower() in (".exe", ".dll", ".pyd", ".so") for path in files))
        demo = json.loads((ROOT / "examples/snapshot.json").read_text(encoding="utf-8"))
        self.assertEqual(set(demo), {"tasks", "rate_limits"})

    def test_private_file_gate(self):
        for name in ("auth.json", "state_5.sqlite", "snapshot.json", "config.json",
                     "companion.json", "examples/demo.pet.json", "logs/app.log",
                     "sessions/thread.jsonl", "_internal/.env", "archive/db.sqlite-wal"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                PACK["check_public_path"](Path(name))
