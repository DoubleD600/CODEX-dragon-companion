"""Prepare in a sibling folder, verify, hand off, and replace only managed files."""
from contextlib import contextmanager
import json
import os
from pathlib import Path, PurePosixPath
import plistlib
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import threading
import time
import zipfile

import psutil

from . import __version__
from .updates import Cancelled, RELEASES, UpdateError, download, target, version_key

INVENTORY = "installed-files.json"
WIN_EXE = "DragonCompanion.exe"
MAC_EXE = "Contents/MacOS/DragonCompanion"
MAC_ID = "io.github.doubled600.DragonCompanion"
PREFIX = ".longlong-update-"
MAC = sys.platform == "darwin"


def bundle(path):
    exe = Path(path).resolve()
    return exe.parents[2] if MAC else exe.parent


def executable(root):
    return root / (MAC_EXE if MAC else WIN_EXE)


def _environment():
    return dict(os.environ, PYINSTALLER_RESET_ENVIRONMENT="1")


def launch(root, *args):
    return subprocess.Popen([str(executable(root)), *args], cwd=root.parent,
                            env=_environment(), close_fds=True,
                            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


def _relative(name):
    if (not isinstance(name, str) or not name or "\\" in name or ":" in name or "\0" in name
            or any(part in ("", ".", "..") or part.endswith((" ", ".")) for part in name.split("/"))
            or PurePosixPath(name).is_absolute()):
        raise UpdateError("安装包内的文件名无效。")
    return name


def _file(root, name):
    path = root.resolve() / _relative(name)
    if path.resolve() != path.absolute() or path.is_symlink():
        raise UpdateError("安装目录中有重定向文件，请手动安装。")
    return path


def inventory(root, version=None):
    try:
        data = json.loads(_file(root, INVENTORY).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise UpdateError("安装文件清单缺失或已损坏，请从发布页重新下载。") from None
    if (not isinstance(data, dict) or data.get("product") != "DragonCompanion"
            or (version and data.get("version") != version) or not isinstance(data.get("files"), list)):
        raise UpdateError("当前目录不含匹配的安装清单，请从 GitHub 重新安装。")
    version_key(data.get("version"))
    names = {_relative(s) for s in data["files"]}
    if (WIN_EXE not in names or INVENTORY not in names or not any(s.startswith("_internal/") for s in names)
            or len({s.casefold() for s in names}) != len(data["files"])):
        raise UpdateError("文件清单不完整或包含重复项。")
    return names


def _unzip(archive, stage, version):
    root = stage / "DragonCompanion"
    names = set()
    with zipfile.ZipFile(archive) as z:
        if sum(info.file_size for info in z.infolist()) > 2 * 1024**3:
            raise UpdateError("安装包解压大小异常。")
        for info in z.infolist():
            prefix, _, path = info.filename.partition("/")
            if (prefix != "DragonCompanion" or info.is_dir() or stat.S_ISLNK(info.external_attr >> 16)
                    or path.casefold() in names):
                raise UpdateError("安装包目录或文件类型不符。")
            dest = _file(root, path)
            names.add(path.casefold())
            dest.parent.mkdir(parents=True, exist_ok=True)
            with z.open(info) as source, dest.open("xb") as output:
                shutil.copyfileobj(source, output)
    if {n.casefold() for n in inventory(root, version)} != names:
        raise UpdateError("解压内容与文件清单不一致。")
    return root


def _mac_info(root, version=None):
    with (root / "Contents/Info.plist").open("rb") as file:
        data = plistlib.load(file)
    actual = data.get("CFBundleShortVersionString")
    if (data.get("CFBundleIdentifier") != MAC_ID or data.get("CFBundleExecutable") != "DragonCompanion"
            or (version and actual != version)):
        raise UpdateError("这不是匹配的龙龙应用包。")
    version_key(actual)
    return actual


def _run(*args):
    subprocess.run(args, check=True, timeout=180, capture_output=True)


def _mac_unpack(archive, stage, release):
    mount, root = stage / "mount", stage / "龙龙.app"
    _run("/usr/bin/hdiutil", "verify", "-quiet", archive)
    _run("/usr/bin/hdiutil", "attach", "-readonly", "-nobrowse", "-noautoopen",
         "-mountpoint", mount, archive)
    try:
        _run("/usr/bin/ditto", mount / "龙龙.app", root)
    finally:
        _run("/usr/bin/hdiutil", "detach", mount)
    _mac_info(root, release.version)
    _run("/usr/bin/codesign", "--verify", "--deep", "--strict", root)
    # Inspect the thin Mach-O CPU field directly. lipo may require developer tools.
    with executable(root).open("rb") as stream:
        head = stream.read(8)
    cpu = {"macos-arm64": 0x100000C, "macos-x86_64": 0x1000007}[release.device]
    if head[:4] != b"\xcf\xfa\xed\xfe" or int.from_bytes(head[4:], "little") != cpu:
        raise UpdateError("Mac 应用的处理器架构不匹配。")
    return root


def verify_application(root, stage, version):
    report = stage / "health.json"
    command = launch(root, "--self-test", str(report))
    try:
        code = command.wait(timeout=80)
    except subprocess.TimeoutExpired:
        command.kill()
        command.wait()
        raise
    data = json.loads(report.read_text(encoding="utf-8")) if report.exists() else {}
    if code or not data.get("ok") or data.get("version") != version or not data.get("native"):
        raise UpdateError("新版没通过离线启动检查，当前版本保持不变。")


def _stage_name(stage):
    return re.fullmatch(r"\.longlong-update-[a-z0-9_]{8,32}", stage.name) is not None


def clean(stage):
    if not _stage_name(stage) or stage.is_symlink() or (stage / "mount").is_mount():
        return
    for delay in (0, .2, .6, 1, 2):
        time.sleep(delay)
        try:
            shutil.rmtree(stage)
            return
        except FileNotFoundError:
            return
        except OSError:
            continue


def validate_current(root):
    if MAC:
        if not root.name.endswith(".app") or str(root).startswith("/Volumes/") or "/AppTranslocation/" in str(root):
            raise UpdateError("请先把龙龙拖入可写的「应用程序」目录，打开安装后的应用再更新。")
        _mac_info(root, __version__)
    else:
        if not (root / INVENTORY).is_file():
            raise UpdateError("当前安装缺少文件清单，请从 GitHub 手动安装。")
        inventory(root, __version__)


def _other_processes(root, owner):
    # The optional watcher has no user state. Never terminate another pet.
    watchers = []
    for proc in psutil.process_iter(["name"]):
        if proc.pid == owner or (proc.info["name"] or "").lower() != executable(root).name.lower():
            continue
        try:
            if Path(proc.exe()).resolve() != executable(root):
                continue
            if "--watch-codex" not in proc.cmdline()[1:]:
                raise UpdateError("还有一个同目录的龙龙在运行，请先关掉离线试飞或其他窗口。")
            watchers.append(proc)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    return watchers


def prepare(release, progress, cancel, config=None):
    current = bundle(sys.executable)
    if (not getattr(sys, "frozen", False) or release.device != target()
            or version_key(release.version) <= version_key(__version__)):
        raise UpdateError("当前版本不支持自动替换，请使用发布页安装包。")
    validate_current(current)
    _other_processes(current, os.getpid())
    try:
        stage = Path(tempfile.mkdtemp(prefix=PREFIX, dir=current.parent))
    except PermissionError:
        raise UpdateError("安装位置不可写，请移到有写入权限的目录或从发布页手动安装。") from None
    worker = None
    try:
        archive = download(release, stage, progress, cancel)
        if cancel.is_set():
            raise Cancelled("已取消更新。")
        progress(100, "SHA-256 一致，正在检查应用…")
        root = _mac_unpack(archive, stage, release) if MAC else _unzip(archive, stage, release.version)
        archive.unlink()
        verify_application(root, stage, release.version)
        if cancel.is_set():
            raise Cancelled("已取消更新。")
        progress(100, "即将重新打开龙龙…")
        args = ["--apply-update", str(os.getpid())]
        if config:
            args.extend(["--config", str(config.resolve())])
        worker = launch(root, *args)
        until = time.monotonic() + 55
        while worker.poll() is None and time.monotonic() < until:
            if (stage / "ready").is_file():
                if cancel.is_set():
                    raise Cancelled("已取消更新。")
                return worker
            time.sleep(.12)
        raise UpdateError("更新助手没有就绪，当前版本保持不变。")
    except BaseException:
        if worker and worker.poll() is None:
            worker.terminate()
            worker.wait(timeout=8)
        clean(stage)
        raise


@contextmanager
def replace_files(root, fresh, stage):
    """Move managed files only. Undo an interrupted swap until the new UI starts."""
    old, incoming = stage / "removed", stage / "incoming"
    if MAC:
        _run("/usr/bin/ditto", fresh, incoming)
        os.replace(root, old)
        try:
            os.replace(incoming, root)
            yield
        except BaseException:
            if root.exists():
                os.replace(root, incoming)
            os.replace(old, root)
            raise
        return
    before, after = inventory(root), inventory(fresh)
    for name in before | after:
        path = _file(root, name)
        if path.exists() and (name not in before or not path.is_file()):
            raise UpdateError("有同名的个人文件，请移开后再重试。")
    shutil.copytree(fresh, incoming)
    moved, placed = [], []
    try:
        for name in sorted(before):
            src, dest = root / name, old / name
            if src.exists():
                dest.parent.mkdir(parents=True, exist_ok=True)
                os.replace(src, dest)
                moved.append(name)
        for name in sorted(after):
            dest = root / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            os.replace(incoming / name, dest)
            placed.append(name)
        yield
    except BaseException:
        for name in reversed(placed):
            (root / name).unlink(missing_ok=True)
        for name in reversed(moved):
            os.replace(old / name, root / name)
        raise
    obsolete = {parent for name in before - after for parent in PurePosixPath(name).parents if parent.parts}
    for folder in sorted(obsolete, key=lambda item: -len(item.parts)):
        try:
            (root / folder).rmdir()  # Empty managed folders only.
        except OSError:
            pass


def _parent():
    if not getattr(sys, "frozen", False):
        raise UpdateError("仅安装版可以应用更新。")
    parent = psutil.Process().parent()
    if not parent:
        raise UpdateError("未找到正在升级的桌宠。")
    root = bundle(parent.exe())
    if executable(root) != Path(parent.exe()).resolve():
        raise UpdateError("安装路径异常。")
    return parent, root


def _notify_failure():
    from PySide6.QtWidgets import QApplication, QMessageBox
    from PySide6.QtGui import QDesktopServices
    from PySide6.QtCore import QUrl
    app = QApplication.instance() or QApplication([])
    box = QMessageBox(QMessageBox.Icon.Warning, "更新没能完成",
                      "请关闭同目录的其他窗口，检查空间与写入权限后重试。\n需要重装或回退时，请在 GitHub Releases 选择对应设备的旧版本。")
    page = box.addButton("打开发布页", QMessageBox.ButtonRole.ActionRole)
    box.addButton("知道了", QMessageBox.ButtonRole.RejectRole)
    box.exec()
    if box.clickedButton() is page:
        QDesktopServices.openUrl(QUrl(RELEASES))


def apply_update(pid, config):
    """Run from the verified new bundle. Never accept a destination from argv."""
    owner, root = _parent()
    fresh = bundle(sys.executable)
    stage = fresh.parent
    if (owner.pid != pid or not _stage_name(stage) or root.parent != stage.parent
            or fresh.name != ("龙龙.app" if MAC else "DragonCompanion")
            or executable(fresh) != Path(sys.executable).resolve()):
        return 2
    previous = _mac_info(root) if MAC else json.loads((root / INVENTORY).read_text("utf-8"))["version"]
    if version_key(previous) >= version_key(__version__):
        return 2
    watchers = _other_processes(root, owner.pid)
    args = ["--config", str(config.resolve())] if config else []
    (stage / "ready").touch()
    owner.wait(timeout=65)
    restart_watch = False
    try:
        for proc in watchers:
            if proc.is_running():
                proc.terminate()
                restart_watch = True
                proc.wait(timeout=10)
        with replace_files(root, fresh, stage):
            child = launch(root, "--after-update", stage.name, *args)
            until = time.monotonic() + 55
            while child.poll() is None and time.monotonic() < until:
                if (stage / "started").is_file():
                    break
                time.sleep(.15)
            else:
                if child.poll() is None:
                    child.terminate()
                    child.wait(timeout=10)
                raise UpdateError("新版启动失败。")
    except Exception:
        # Any in-progress replacement has been undone. The original app
        # owns cleanup too, so Windows can release the helper executable.
        try:
            launch(root, "--after-update", stage.name, *args)
            until = time.monotonic() + 15
            while not (stage / "started").is_file() and time.monotonic() < until:
                time.sleep(.15)
        finally:
            _notify_failure()
        return 1
    finally:
        if restart_watch:
            launch(root, "--watch-codex", *args)
    return 0


def acknowledge(stage_name):
    """Only the matching helper's direct child may remove its staging folder."""
    parent, helper = _parent()
    stage = helper.parent
    root = bundle(sys.executable)
    if (not _stage_name(stage) or stage.name != stage_name or root.parent != stage.parent
            or not (stage / "ready").is_file() or helper.name != ("龙龙.app" if MAC else "DragonCompanion")):
        return
    (stage / "started").touch()

    def finish():
        try:
            parent.wait(timeout=180)
        except psutil.TimeoutExpired:
            return
        clean(stage)
    threading.Thread(target=finish, name="update-cleanup", daemon=False).start()
