"""Build a native macOS disk image and test a copy installed from that image."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import plistlib
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import time

from package import ROOT, DIST, SRC, MODEL, VERSION, check_public_path, chat_notices


APP = "龙龙.app"
BUNDLE_ID = "io.github.doubled600.DragonCompanion"
ARCH = platform.machine()
NAME = f"DragonCompanion-v{VERSION}-macOS-{ARCH}"


def run(*args, **options):
    subprocess.run(list(map(str, args)), cwd=ROOT, check=True, **options)


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def verify_bundle(app, ca_digest=None):
    contents = app / "Contents"
    info = plistlib.loads((contents / "Info.plist").read_bytes())
    if (info["CFBundleIdentifier"] != BUNDLE_ID or info["CFBundleShortVersionString"] != VERSION
            or not info.get("LSUIElement") or info.get("LSMinimumSystemVersion") != "13.0"):
        raise ValueError("Incorrect Finder application metadata")
    exe = contents / "MacOS" / "DragonCompanion"
    frameworks = contents / "Frameworks"
    renderer = frameworks / "dragon_companion" / "liblonglong.so"
    cocoa, = frameworks.rglob("libqcocoa.dylib")
    for path in (exe, renderer, cocoa):
        run("lipo", path, "-verify_arch", ARCH)
        meta = subprocess.check_output(["xcrun", "vtool", "-show-build", str(path)], text=True)
        for value in re.findall(r"\bminos\s+(\d+)\.(\d+)", meta):
            if tuple(map(int, value)) > (13, 0):
                raise ValueError("Deployment target exceeds macOS 13.0: " + path.name)
    for f in app.rglob("*"):
        if f.is_symlink() and (not f.exists() or not f.resolve().is_relative_to(app.resolve())):
            raise ValueError("External or broken bundle link: " + f.name)
        relative = f.relative_to(app)
        if relative.as_posix() in {"Contents/Resources/certifi/cacert.pem",
                                   "Contents/Frameworks/certifi/cacert.pem"}:
            # Native builds must contain certifi's exact public root bundle.
            # The download check already pins the complete disk image.
            data = f.read_bytes()
            if ((ca_digest and digest(f) != ca_digest) or b"PRIVATE KEY" in data
                    or b"-----BEGIN CERTIFICATE-----" not in data):
                raise ValueError("Unexpected TLS roots")
            continue
        check_public_path(relative)
    if not (contents / "Resources/certifi/cacert.pem").is_file():
        raise ValueError("No certificate store for the updater")
    run("/usr/bin/codesign", "--verify", "--deep", "--strict", "--verbose", app)
    return exe


def smoke(exe, work, backend):
    """Do not use the builder's configuration, home or Codex activity."""
    report = work / (backend + ".json")
    home = work / "empty-home"
    home.mkdir(exist_ok=True)
    env = dict(os.environ, HOME=str(home), CFFIXED_USER_HOME=str(home),
               CODEX_HOME=str(home / "empty-codex"), QT_QPA_PLATFORM=backend)
    env.pop("PYTHONPATH", None)
    result = subprocess.run([exe, "--self-test", report], env=env, cwd=work, timeout=90)
    if not report.is_file():
        raise RuntimeError(f"No {backend} self-test result, exit code {result.returncode}")
    data = json.loads(report.read_text(encoding="utf8"))
    print(backend, json.dumps(data, sort_keys=True), flush=True)
    result.check_returncode()
    if not all(data.get(k) for k in ("ok", "native", "rename", "suspend_resume", "offline_preview", "chat_assets", "chat_bubble")):
        raise ValueError("Incomplete application checks")
    if data["platform"] != backend or data["version"] != VERSION or data["distinct_frames"] < 30 or data["meshes"] < 72:
        raise ValueError("Wrong platform, version or incomplete motion")
    for key, source in (("model", MODEL / "Longlong.moc3"), ("sheet", SRC / "assets/longlong/turnaround.png"),
                        ("depleted", SRC / "assets/longlong/depleted.png")):
        if digest(source) != data[key + "_sha256"]:
            raise ValueError("The packaged artwork differs from the source")
    return data


def stage_volume(folder):
    from importlib.metadata import version
    run("/usr/bin/ditto", DIST / APP, folder / APP)
    (folder / "Applications").symlink_to("/Applications", target_is_directory=True)
    shutil.copy2(ROOT / "docs/MACOS.md", folder / "安装与使用.txt")
    licenses = folder / "Licenses"
    licenses.mkdir()
    chat_notices(licenses)
    ca_version = version("certifi")
    (licenses / "certifi.txt").write_text(
        f"certifi {ca_version} / Mozilla CA roots (unmodified)\n"
        f"Source  https://pypi.org/project/certifi/{ca_version}/#files\n"
        "License  https://www.mozilla.org/MPL/2.0/\n", encoding="utf-8")
    for name in ("LICENSE", "ASSETS.md"):
        shutil.copy2(ROOT / name, licenses / name)
    for src in (ROOT / "third_party").iterdir():
        if src.is_file() and src.suffix in (".md", ".txt") and not src.is_symlink():
            check_public_path(src)
            shutil.copy2(src, licenses / src.name)
    for vendor, label in (("vendor/purism", "PurismCore"), ("author/moc3", "Moc3Builder")):
        shutil.copy2(ROOT / vendor / "LICENSE", licenses / (label + "-LICENSE.txt"))
    for name in ("CREDITS.md", "LICENSE.md"):
        shutil.copy2(SRC / "assets/crosspet" / name, licenses / ("CrossPet-" + name))


def check_launch(exe, work, preview):
    """Start the regular Cocoa event loop and exercise single-instance activation."""
    home = work / "launch-home"
    home.mkdir(exist_ok=True)
    env = dict(os.environ, HOME=str(home), CFFIXED_USER_HOME=str(home),
               CODEX_HOME=str(home / "empty-codex"), QT_QPA_PLATFORM="cocoa")
    env.pop("PYTHONPATH", None)
    profile = "preview-stable" if preview else "stable"
    lock = home / "Library/Application Support/DragonCompanion" / profile / "pet.lock"
    args = [exe, "--preview"] if preview else [exe]
    child = subprocess.Popen(args, env=env, cwd=work)
    try:
        until = time.monotonic() + 30
        while not lock.is_file() and child.poll() is None and time.monotonic() < until:
            time.sleep(.1)
        # Give the model and the local activation server time to come up.
        time.sleep(2)
        if child.poll() is not None or not lock.exists() or lock.read_bytes().splitlines()[0] != str(child.pid).encode():
            raise RuntimeError("No live, isolated profile for " + profile)
        subprocess.run(args, cwd=work, env=env, timeout=15, check=True)
        if child.poll() is not None:
            raise RuntimeError("First instance exited during reactivation")
        print("Cocoa launch and duplicate launch passed:", profile, flush=True)
    finally:
        if child.poll() is None:
            child.terminate()
            try:
                child.wait(timeout=10)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait()


def verify_dmg(dmg, work, ca_digest=None):
    run("hdiutil", "verify", "-quiet", dmg, timeout=180)
    mount = work / "mount"
    run("hdiutil", "attach", "-readonly", "-nobrowse", "-noautoopen", "-mountpoint", mount, dmg, timeout=90)
    try:
        if os.readlink(mount / "Applications") != "/Applications":
            raise ValueError("Invalid Applications shortcut")
        for document in ("安装与使用.txt", "Licenses/ASSETS.md", "Licenses/LICENSE"):
            if not (mount / document).is_file():
                raise ValueError("Missing documentation")
        installed = work / "Applications" / APP
        installed.parent.mkdir()
        run("/usr/bin/ditto", mount / APP, installed)
    finally:
        run("hdiutil", "detach", mount, timeout=90)
    exe = verify_bundle(installed, ca_digest)
    checks = {name: smoke(exe, work, name) for name in ("offscreen", "cocoa")}
    for preview in (False, True):
        check_launch(exe, work, preview)
    if ca_digest:
        # Exercise the exact updater on a disposable, isolated installation.
        from dragon_companion.install import _mac_unpack, replace_files, verify_application, PREFIX
        from dragon_companion.updates import Release, target
        release = Release(VERSION, "test", "macos-" + ARCH, dmg.stat().st_size, digest(dmg))
        if release.device != target():
            raise ValueError("Updater selected an incompatible installer")
        with TemporaryDirectory(prefix=PREFIX, dir=installed.parent) as temporary:
            stage = Path(temporary)
            fresh = _mac_unpack(dmg, stage, release)
            verify_application(fresh, stage, VERSION)
            with replace_files(installed, fresh, stage):
                verify_bundle(installed, ca_digest)
        print("Native update selection, extraction, self-test and bundle replacement passed", ARCH, flush=True)
    return {"version": VERSION, "architecture": ARCH, "tested_on": platform.mac_ver()[0],
            "image": dmg.name, "sha256": digest(dmg), "checks": checks}


def check_download():
    """Match the public disk image with both release checksum formats."""
    name = NAME + ".dmg"
    base = f"https://github.com/DoubleD600/CODEX-dragon-companion/releases/download/v{VERSION}/"
    with TemporaryDirectory(prefix="longlong-download-") as tmp:
        work = Path(tmp)
        for item in ("update.json", "SHA256SUMS-macOS.txt", name):
            run("/usr/bin/curl", "--fail", "--silent", "--show-error", "--location",
                "--proto", "=https", "--retry", "3", base + item, "-o", work / item, timeout=300)
        sums = (work / "SHA256SUMS-macOS.txt").read_text(encoding="ascii")
        expected, = [row.split()[0] for row in sums.splitlines() if row.endswith("  " + name)]
        meta = json.loads((work / "update.json").read_text("utf-8"))
        item = meta["platforms"]["macos-" + ARCH]
        if (meta["version"] != VERSION or meta["channel"] != "stable" or item["url"] != base + name
                or item["bytes"] != (work / name).stat().st_size
                or item["sha256"] != expected or digest(work / name) != expected):
            raise ValueError("Downloaded artifact differs from the verified build")
        summary = verify_dmg(work / name, work)
        print("Verified public download", ARCH, summary["tested_on"], expected, flush=True)


def main():
    if sys.platform != "darwin" or ARCH not in ("arm64", "x86_64"):
        raise SystemExit("Build this image on an Apple silicon or Intel Mac.")
    if os.getenv("EXPECTED_MAC_ARCH", ARCH) != ARCH:
        raise SystemExit("The native runner architecture does not match the requested download")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check-download", action="store_true", help="Verify the published installer instead of building")
    if parser.parse_args().check_download:
        return check_download()
    os.environ.update(QT_QPA_PLATFORM="offscreen", MACOSX_DEPLOYMENT_TARGET="13.0",
                      PYTHONDONTWRITEBYTECODE="1")
    run(sys.executable, ROOT / "scripts/build_renderer.py")
    run(sys.executable, "-m", "unittest", "discover", "-s", "tests")
    run(sys.executable, ROOT / "scripts/build_icon.py")
    run(sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean",
        "--log-level", "WARN", ROOT / "dragon-companion.spec")
    dmg = DIST / (NAME + ".dmg")
    with TemporaryDirectory(prefix="longlong-mac-") as tmp:
        work = Path(tmp)
        folder = work / "volume"
        folder.mkdir()
        stage_volume(folder)
        run("hdiutil", "create", "-quiet", "-ov", "-volname", "龙龙 " + VERSION,
            "-fs", "HFS+", "-format", "UDZO", "-srcfolder", folder, work / dmg.name, timeout=240)
        import certifi
        summary = verify_dmg(work / dmg.name, work, digest(Path(certifi.where())))
        shutil.copy2(work / dmg.name, dmg)
    (DIST / (NAME + ".json")).write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print("Verified", ARCH, summary["tested_on"], summary["sha256"], dmg.name, flush=True)


if __name__ == "__main__":
    main()
