"""Anonymous, stable-only GitHub Releases discovery and verified downloads.

No local settings, machine information or credentials enter these requests.
This module is also used by the release builder and needs no Qt installation.
"""
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
import platform
import re
import ssl
import sys
import time
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import HTTPSHandler, HTTPRedirectHandler, Request, build_opener

from . import __version__

REPO = "DoubleD600/CODEX-dragon-companion"
RELEASES = f"https://github.com/{REPO}/releases"
LATEST = RELEASES + "/latest/download/update.json"
API = f"https://api.github.com/repos/{REPO}/releases/latest"
TARGETS = {"windows-x64": "windows-x64.zip", "macos-arm64": "macOS-arm64.dmg",
           "macos-x86_64": "macOS-x86_64.dmg"}
LABELS = {"windows-x64": "Windows · x64", "macos-arm64": "Mac · Apple 芯片",
          "macos-x86_64": "Mac · Intel"}
HOSTS = {"github.com", "api.github.com", "release-assets.githubusercontent.com",
         "objects.githubusercontent.com", "github-releases.githubusercontent.com"}
LIMIT = 512 * 1024 * 1024


class UpdateError(Exception):
    """A safe, user-facing update failure."""


class Cancelled(UpdateError):
    pass


def version_key(value):
    if not isinstance(value, str) or not re.fullmatch(r"(?:0|[1-9][0-9]{0,7})(?:\.(?:0|[1-9][0-9]{0,7})){2}", value):
        raise UpdateError("只接收正式版本，版本号需要是三段数字。")
    return tuple(map(int, value.split(".")))


def target():
    machine = platform.machine().lower()
    if sys.platform == "win32":
        import ctypes
        try:
            kernel = ctypes.WinDLL("kernel32")
            process, native = ctypes.c_ushort(), ctypes.c_ushort()
            if kernel.IsWow64Process2(ctypes.c_void_p(-1), ctypes.byref(process), ctypes.byref(native)):
                machine = {0x8664: "amd64", 0xAA64: "arm64"}.get(native.value, "other")
        except (AttributeError, OSError):
            pass
        if machine in ("x86_64", "amd64"):
            return "windows-x64"
    if sys.platform == "darwin":
        if machine == "x86_64":
            # Rosetta reports the process architecture. Select the native build.
            import subprocess
            info = subprocess.run(["/usr/sbin/sysctl", "-n", "hw.optional.arm64"],
                                  timeout=4, capture_output=True)
            if info.stdout.strip() == b"1":
                machine = "arm64"
        if machine in ("arm64", "x86_64"):
            return "macos-" + machine
    raise UpdateError("还没有适合这台设备的自动安装包。请在发布页查看支持的系统。")


def filename(version, device):
    version_key(version)
    if device not in TARGETS:
        raise UpdateError("没有匹配这台设备的安装包。")
    return f"DragonCompanion-v{version}-{TARGETS[device]}"


def download_url(version, device):
    return f"{RELEASES}/download/v{version}/" + filename(version, device)


@dataclass(frozen=True)
class Release:
    version: str
    notes: str
    device: str
    size: int
    digest: str

    @property
    def url(self):
        return download_url(self.version, self.device)

    @property
    def page(self):
        return f"{RELEASES}/tag/v{self.version}"


def parse_manifest(data, device, current=__version__):
    if (not isinstance(data, dict) or data.get("schema") != 1 or data.get("product") != "DragonCompanion"
            or data.get("channel") != "stable" or data.get("prerelease", False) is not False
            or data.get("draft", False) is not False):
        raise UpdateError("未找到可验证的正式版更新清单。")
    version = data.get("version")
    key = version_key(version)
    if data.get("tag") != "v" + version:
        raise UpdateError("清单版本和发布标签不一致。")
    if key <= version_key(current):
        return None
    packages = data.get("platforms")
    item = packages.get(device) if isinstance(packages, dict) else None
    if not isinstance(item, dict) or item.get("url") != download_url(version, device):
        raise UpdateError("更新包与这台设备或官方发布地址不匹配。")
    size, digest, notes = item.get("bytes"), item.get("sha256"), data.get("changelog")
    if (type(size) is not int or not 0 < size <= LIMIT or not isinstance(digest, str)
            or not re.fullmatch("[0-9a-f]{64}", digest) or not isinstance(notes, str) or not notes.strip()):
        raise UpdateError("这份清单缺少有效的大小、校验值或更新说明。")
    return Release(version, notes.strip()[:6000], device, size, digest)


def _secure(url):
    parsed = urlsplit(url)
    if parsed.scheme != "https" or parsed.netloc.lower() not in HOSTS:
        raise UpdateError("下载地址不属于 GitHub 官方发布服务。")
    return url


class Redirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return super().redirect_request(req, fp, code, msg, headers, _secure(newurl))


def _open(url):
    ctx = ssl.create_default_context()
    if sys.platform == "darwin":
        # Frozen macOS Python may have no system certificate paths.
        import certifi
        ctx.load_verify_locations(certifi.where())
    opener = build_opener(Redirect, HTTPSHandler(context=ctx))
    req = Request(_secure(url), headers={"User-Agent": "DragonCompanion-Updater",
                                       "Accept": "application/vnd.github+json" if url == API else "*/*"})
    return opener.open(req, timeout=18)


def _json(url):
    with _open(url) as response:
        data = response.read(1024 * 1024 + 1)
    if len(data) > 1024 * 1024:
        raise UpdateError("发布信息过大，请稍后重试。")
    return json.loads(data.decode("utf-8"))


def _official(data, device, current, manifest=None):
    if (not isinstance(data, dict) or data.get("draft") is not False or data.get("prerelease") is not False
            or not isinstance(data.get("tag_name"), str) or not data["tag_name"].startswith("v")):
        raise UpdateError("GitHub 暂时没有可确认的正式版。")
    version = data["tag_name"][1:]
    if version_key(version) <= version_key(current):
        return None
    if manifest and version != manifest.version:
        raise UpdateError("发布页和清单正在同步，等一会儿再试吧。")
    items = data.get("assets")
    assets = [a for a in items if isinstance(a, dict) and a.get("name") == filename(version, device)] if isinstance(items, list) else []
    if len(assets) != 1 or assets[0].get("state") != "uploaded":
        raise UpdateError("这个版本还没有准备好适合本机的安装包。")
    asset = assets[0]
    digest = asset.get("digest") or ""
    if not isinstance(digest, str) or (digest and not digest.startswith("sha256:")):
        raise UpdateError("安装包校验信息不完整。")
    entry = {"url": asset.get("browser_download_url"), "bytes": asset.get("size"),
             "sha256": digest[7:] or (manifest.digest if manifest else "")}
    found = parse_manifest({"version": version, "tag": "v" + version, "schema": 1,
                            "product": "DragonCompanion", "channel": "stable",
                            "changelog": manifest.notes if manifest else data.get("body") or "请查看发布页。",
                            "platforms": {device: entry}}, device, current)
    if manifest and manifest != found:
        raise UpdateError("发布页和清单的安装包校验信息不一致。")
    return found


def check(current=__version__, device=None, fetch=_json):
    device = device or target()
    try:
        data = fetch(LATEST)
    except HTTPError as error:
        error.close()
        if error.code != 404:
            raise
        # Only a missing manifest may use the legacy GitHub SHA-256 digest.
        return _official(fetch(API), device, current)
    update = parse_manifest(data, device, current)
    if update is None:
        return None
    # Even a numeric test tag cannot get through GitHub's stable-release gate.
    return _official(fetch(API), device, current, update)


def download(release, folder: Path, progress, cancelled, open_url=_open):
    if release.device != target():
        raise UpdateError("设备类型已变化，取消了这次下载。")
    dest = folder / filename(release.version, release.device)
    h = sha256()
    received, last = 0, -1
    started = time.monotonic()
    with open_url(release.url) as stream, dest.open("xb") as output:
        while True:
            if cancelled.is_set():
                raise Cancelled("已取消，当前版本照常使用。")
            if time.monotonic() - started > 900:
                raise UpdateError("下载超时，请检查网络后重试。")
            block = stream.read(256 * 1024)
            if not block:
                break
            received += len(block)
            if received > release.size:
                raise UpdateError("下载大小与清单不符，已停止。")
            output.write(block)
            h.update(block)
            pct = received * 100 // release.size
            if pct != last:
                progress(pct, "正在下载 · " + str(pct) + "%")
                last = pct
    if received != release.size or h.hexdigest() != release.digest:
        raise UpdateError("下载不完整或 SHA-256 不匹配，已丢弃安装包。")
    return dest
