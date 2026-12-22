"""No live network or personal profiles are used by these checks."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import Mock, patch
from urllib.error import HTTPError
import zipfile

from dragon_companion import install as i, updates as u

VERSION = "8.12.3"
PAYLOAD = b"example verified download"
DEVICE = "windows-x64"


def manifest(version=VERSION):
    return dict(schema=1, product="DragonCompanion", channel="stable", tag="v" + version,
                version=version, changelog="新的动作",
                platforms={d: dict(url=u.download_url(version, d), bytes=len(PAYLOAD),
                                   sha256=sha256(PAYLOAD).hexdigest()) for d in u.TARGETS})


def api(version=VERSION):
    return dict(tag_name="v" + version, draft=False, prerelease=False, body="新的动作",
                assets=[dict(name=u.filename(version, d), browser_download_url=u.download_url(version, d),
                             state="uploaded", size=len(PAYLOAD), digest="sha256:" + sha256(PAYLOAD).hexdigest())
                        for d in u.TARGETS])


class Releases(unittest.TestCase):
    def test_version_and_channel(self):
        self.assertLess(u.version_key("2.9.13"), u.version_key("2.10.1"))
        for invalid in ("", "v2.2.0", "v", "2.3.0-beta", "1.2", "1.2.3+test", "3.02.1", "2.5.6.7", None):
            with self.assertRaises(u.UpdateError):
                u.version_key(invalid)
        for key, value in [("draft", True), ("channel", "beta"), ("prerelease", True),
                           ("tag", "v1.1.1"), ("product", "OtherApp"), ("schema", 2)]:
            with self.assertRaises(u.UpdateError):
                u.parse_manifest({**manifest(), key: value}, DEVICE)

    def test_json_first_devices_tag_and_digest_match(self):
        for d in u.TARGETS:
            fetch = Mock(side_effect=[manifest(), api()])
            found = u.check("2.1.2", d, fetch)
            self.assertEqual([x.args[0] for x in fetch.call_args_list], [u.LATEST, u.API])
            self.assertEqual(found.url, u.download_url(VERSION, d))
            self.assertEqual(found.version, VERSION)
        current = Mock(return_value=manifest())
        self.assertIsNone(u.check(VERSION, DEVICE, current))
        current.assert_called_once_with(u.LATEST)
        self.assertIsNone(u.check("9.0.0", DEVICE, current))
        for field in ("prerelease", "draft"):
            with self.assertRaises(u.UpdateError):
                u.check("1.0.0", DEVICE, Mock(side_effect=[manifest(), {**api(), field: True}]))
        broken = api()
        broken["assets"][0]["digest"] = "sha256:" + "0"*64
        with self.assertRaises(u.UpdateError):
            u.check("1.0.0", DEVICE, Mock(side_effect=[manifest(), broken]))

    def test_legacy_only_on_missing_json(self):
        def fallback(code):
            return Mock(side_effect=[HTTPError(u.LATEST, code, "missing", None, None), api()])
        self.assertEqual(u.check("1.2.3", DEVICE, fallback(404)).device, DEVICE)
        limited = Mock(side_effect=[HTTPError(u.LATEST, 403, "rate limited", None, None), manifest(), api()])
        self.assertEqual(u.check("1.2.3", DEVICE, limited).device, DEVICE)
        self.assertEqual([c.args[0] for c in limited.call_args_list],
                         [u.LATEST, u.BACKUP_LATEST, f"{u.MIRROR}/download/v{VERSION}/release.json"])
        incomplete = api()
        incomplete["assets"][0]["digest"] = ""
        with self.assertRaises(u.UpdateError):
            u._official(incomplete, DEVICE, "1.0.0")
        with self.assertRaises(u.UpdateError):
            u.check("1.0.0", DEVICE, Mock(side_effect=[{}, api()]))

    def test_no_platform_or_redirect_guess(self):
        for bad in ("http://github.com/a", "https://github.com:123/", "https://github.com@example.net/",
                    "https://github.com.evil.example/", "file:///x"):
            with self.assertRaises(u.UpdateError):
                u._secure(bad)
        for key, value in [("url", u.download_url(VERSION, "macos-arm64")), ("bytes", True),
                           ("sha256", "xyz"), ("bytes", 0), ("bytes", u.LIMIT + 1)]:
            data = manifest()
            data["platforms"][DEVICE][key] = value
            with self.assertRaises(u.UpdateError):
                u.parse_manifest(data, DEVICE)
        with patch("sys.platform", "darwin"), patch("platform.machine", return_value="x86_64"), \
                patch("subprocess.run") as sysctl:
            sysctl.return_value.stdout = b"1\n"
            self.assertEqual(u.target(), "macos-arm64")
            sysctl.return_value.stdout = b"0\n"
            self.assertEqual(u.target(), "macos-x86_64")
        with patch("sys.platform", "linux"), self.assertRaises(u.UpdateError):
            u.target()

    def test_hash_size_cancel_and_other_arch(self):
        r = u.parse_manifest(manifest(), DEVICE)
        token = threading.Event()
        with patch.object(u, "target", return_value=DEVICE):
            for value in (PAYLOAD[:-1], PAYLOAD+b"!", b"x"*len(PAYLOAD)):
                with tempfile.TemporaryDirectory() as tmp, self.assertRaises(u.UpdateError):
                    u.download(r, Path(tmp), Mock(), token, lambda url: BytesIO(value))
            with tempfile.TemporaryDirectory() as tmp:
                dest = u.download(r, Path(tmp), Mock(), token, lambda url: BytesIO(PAYLOAD))
                self.assertEqual(dest.read_bytes(), PAYLOAD)
            token.set()
            with tempfile.TemporaryDirectory() as tmp, self.assertRaises(u.Cancelled):
                u.download(r, Path(tmp), Mock(), token, lambda url: BytesIO(PAYLOAD))
        with patch.object(u, "target", return_value="macos-arm64"), self.assertRaises(u.UpdateError):
            u.download(r, None, Mock(), token, Mock(side_effect=AssertionError))


def make_tree(folder, version, component):
    folder.mkdir()
    files = {i.WIN_EXE: version, "_internal/runtime.dll": version, component: version}
    files[i.INVENTORY] = json.dumps(dict(product="DragonCompanion", version=version,
                                         files=list(files) + [i.INVENTORY]))
    for name, text in files.items():
        path = folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


class Replacement(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.current = Path(tmp.name) / "原来的 目录"
        self.stage = Path(tempfile.mkdtemp(prefix=i.PREFIX, dir=tmp.name))
        self.new = self.stage / "DragonCompanion"
        make_tree(self.current, "2.2.0", "obsolete/file.txt")
        make_tree(self.new, VERSION, "latest/file.txt")
        self.private = self.current / "config.json"
        self.private.write_bytes(b"user settings")

    @patch.object(i, "MAC", False)
    def test_replacement_and_owned_cleanup(self):
        with i.replace_files(self.current, self.new, self.stage):
            self.assertEqual(i.inventory(self.current, VERSION), i.inventory(self.new))
        self.assertFalse((self.current / "obsolete").exists())
        self.assertEqual(self.private.read_bytes(), b"user settings")
        i.clean(self.stage)
        self.assertFalse(self.stage.exists())

    @patch.object(i, "MAC", False)
    def test_failure_undo_and_collision(self):
        with self.assertRaises(RuntimeError), i.replace_files(self.current, self.new, self.stage):
            raise RuntimeError("launch failed")
        self.assertEqual((self.current / i.WIN_EXE).read_text(), "2.2.0")
        self.assertTrue((self.current / "obsolete/file.txt").is_file())
        self.assertEqual(self.private.read_bytes(), b"user settings")
        (self.current / "latest/file.txt").write_bytes(b"personal file")
        with self.assertRaises(u.UpdateError), i.replace_files(self.current, self.new, self.stage):
            self.fail()
        self.assertEqual((self.current / "latest/file.txt").read_bytes(), b"personal file")

    def test_zip_extraction_and_traversal(self):
        archive = self.stage / "update.zip"
        for name in ("../file", "a//b", "/root", "foo:bar", "test\\other", "nested/../file"):
            with self.assertRaises(u.UpdateError):
                i._relative(name)
            with zipfile.ZipFile(archive, "w") as z:
                z.writestr("DragonCompanion/" + name, "invalid")
            with self.assertRaises(u.UpdateError):
                i._unzip(archive, self.stage / "reject", VERSION)
        with zipfile.ZipFile(archive, "w") as z:
            for name in i.inventory(self.new):
                z.write(self.new / name, "DragonCompanion/" + name)
        extracted = i._unzip(archive, self.stage / "unpack", VERSION)
        self.assertEqual(i.inventory(extracted), i.inventory(self.new))

    def test_preserve_chosen_flat_skin_and_custom_config(self):
        from dragon_companion.__main__ import profile, preferences
        from dragon_companion.preferences import save_prefs, read_prefs
        with patch("dragon_companion.__main__.config_directory", return_value=self.current):
            for config in (None, self.private):
                original = config.with_suffix(".2.1.pet.json") if config else self.current / "2.1/companion.json"
                prefs = dict(pet_name="泡泡", skin="longlong", x=35, y=46, friend=True, tts=True)
                save_prefs(original, prefs)
                self.assertEqual(read_prefs(preferences(profile(), config)), prefs)
                save_prefs(original, dict(pet_name="旧的"))
                self.assertEqual(read_prefs(preferences(profile(), config)), prefs)
                self.assertEqual(profile().name, "stable")


class Gift(unittest.TestCase):
    def test_consent_and_offline_preview(self):
        from PySide6.QtWidgets import QApplication
        from PySide6.QtCore import QThreadPool
        from dragon_companion.preview import FirstFlight, settings
        from dragon_companion.desktop import DesktopAdapter
        from dragon_companion.ui import PetWindow
        app = QApplication.instance() or QApplication([])
        options = settings()
        window = PetWindow(options, FirstFlight(), DesktopAdapter(options))
        c = window.updates
        try:
            c.start()
            self.assertFalse(c.daily.isActive())
            c.open()
            self.assertIsNone(c.sheet)
            window.preview = False
            c.start()
            self.assertTrue(c.startup.isActive())
            self.assertEqual(c.daily.interval(), 86400000)
            window.show_pet()
            app.processEvents()
            with patch("dragon_companion.install.prepare", side_effect=AssertionError):
                c.done(u.parse_manifest(manifest(), DEVICE), "", False)
                window.grab()
                box = next(x[0] for x in window.actions if x[1] == "update")
                self.assertEqual(window.target(box.center()*window.scale)[1], "update")
                window.handle("update")
                self.assertIn(VERSION, c.sheet.title.text())
                self.assertEqual(c.sheet.log.toPlainText(), "新的动作")
                c.sheet.later.click()
                self.assertFalse(c.pending)
        finally:
            c.allow_exit()
            window.quitting = True
            window.tray.hide()
            window.close()
            QThreadPool.globalInstance().waitForDone()
            app.processEvents()
            window.deleteLater()
