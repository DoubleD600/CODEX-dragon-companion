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
NOTES = runpy.run_path(str(ROOT / "scripts/release_notes.py"))


class PublicTests(unittest.TestCase):
    def test_public_downloads_and_media(self):
        version = PACK["VERSION"]
        for file in ("README.md", "RELEASE_NOTES.md"):
            source = (ROOT / file).read_text(encoding="utf-8")
            companion = "Longlong-" + version.rsplit(".", 1)[0] + "-Codex.zip"
            for name in (f"DragonCompanion-v{version}-windows-x64.zip",
                         f"Longlong-v{version}-Cubism.zip",
                         f"dragon-companion-v{version}-source.zip",
                         companion, companion + ".sha256",
                         "Longlong-" + version.rsplit(".", 1)[0] + ".mp4", "SHA256SUMS.txt"):
                self.assertIn(NOTES["DOWNLOAD"] + name + ")", source)
            output = NOTES["render"](source)
            for target in NOTES["LINK"].findall(output):
                self.assertTrue(target.startswith("https://"), target)
            self.assertIn(f"/v{version}/docs/media/quota.webp", output)
        with self.assertRaises(ValueError):
            NOTES["render"]("[broken](docs/private-file.md)")

    def test_companion_preview_is_animated(self):
        preview = "docs/media/codex-pet.webp"
        self.assertIn(f"]({preview})", (ROOT / "README.md").read_text(encoding="utf-8"))
        self.assertIn(preview, PACK["DOCS"])
        with (ROOT / preview).open("rb") as stream:
            header = stream.read(21)
        self.assertEqual(header[8:16], b"WEBPVP8X")
        self.assertTrue(header[20] & 0x02, "Expected the WebP animation flag")

    def test_mac_downloads_and_notices(self):
        manifest = "docs/SHA256SUMS-macOS.txt"
        self.assertIn(manifest, PACK["DOCS"])
        self.assertIn("docs/MACOS.md", PACK["DOCS"])
        entries = (ROOT / manifest).read_text(encoding="ascii").splitlines()
        version = PACK["VERSION"]
        images = [f"DragonCompanion-v{version}-macOS-{arch}.dmg" for arch in ("arm64", "x86_64")]
        import os
        if os.environ.get("GITHUB_REF") == f"refs/heads/macos/v{version}" and os.environ.get("EXPECTED_MAC_ARCH"):
            # The candidate builds both native images before their checksums exist.
            # The release must refuse the previous version's manifest.
            if [row.split()[1] for row in entries] != images:
                with self.assertRaises(ValueError):
                    NOTES["check_mac_manifest"]()
        else:
            self.assertEqual([row.split()[1] for row in entries], images)
            NOTES["check_mac_manifest"]()
        for row in entries:
            self.assertRegex(row, r"^[a-f0-9]{64}  DragonCompanion-")
        for page in ("README.md", "RELEASE_NOTES.md"):
            text = (ROOT / page).read_text(encoding="utf-8")
            for filename in [*images, Path(manifest).name]:
                self.assertIn(NOTES["DOWNLOAD"] + filename + ")", text)
            self.assertIn("未经 Apple Developer ID 签名或公证", text)

    def test_press_kit_has_only_fictional_inputs(self):
        import sys
        with patch.object(sys, "path", [str(ROOT / "scripts"), *sys.path]):
            from render_preview import scene_data
        snapshot = scene_data("test")
        self.assertEqual([(t.id,t.project) for t in snapshot.tasks],
                         [("one","云朵港"),("two","星屑烘焙坊"),("three","薄荷镇"),("four","云朵港")])
        self.assertEqual(snapshot.rate_limits["primary"]["used_percent"],23)
        for name in ("mission.png", "quota.webp", "nickname.png", "live2d.webp", "angles.png", "chimes.wav"):
            self.assertIn("docs/media/"+name, PACK["DOCS"])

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
