"""Install only the two data files for the local Codex companion."""
from dataclasses import dataclass
import json
import os
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import zipfile

from . import updates as u

FILES = ("pet.json", "spritesheet.webp")
MAX_ZIP = 16*1024*1024
LEGACY_NAME = "Longlong-2.1-Codex.zip"
LEGACY_SUM = "748e47056aa67f96248d4af97f0a2c29ad83d270fce0685d87184f8b720ffcda"


def location():
    return Path(os.environ.get("CODEX_HOME") or Path.home()/".codex").expanduser() / "pets" / "longlong"


@dataclass(frozen=True)
class Pack:
    release: str
    version: str
    name: str
    size: int
    digest: str


def latest(fetch=u._json):
    try:
        info = fetch(u.API)
    except u.NETWORK:
        try:
            info = fetch(u.BACKUP_API)
        except u.NETWORK:
            raise u.UpdateError("暂时连不上 GitHub 和备用站点，请稍后再试。") from None
    if (not isinstance(info,dict) or info.get("prerelease") is not False or info.get("draft") is not False or
            not isinstance(info.get("tag_name"),str) or not info["tag_name"].startswith("v")):
        raise u.UpdateError("未找到可用的正式版智能伙伴。")
    version = info["tag_name"][1:]
    u.version_key(version)
    assets = info.get("assets")
    matches = [a for a in assets if isinstance(a,dict) and isinstance(a.get("name"),str)
               and u.PET_ARCHIVE.fullmatch(a["name"])] if isinstance(assets,list) else []
    if len(matches)!=1:
        raise u.UpdateError("本期正式版没有唯一的智能伙伴包，暂时保留原样。")
    asset = matches[0]
    name = asset["name"]
    size, digest = asset.get("size"), asset.get("digest") or ""
    if (asset.get("state") != "uploaded" or type(size) is not int or not 0 < size <= MAX_ZIP or
            asset.get("browser_download_url") != f"{u.RELEASES}/download/v{version}/{name}" or
            not isinstance(digest,str) or not re.fullmatch("sha256:[0-9a-f]{64}",digest)
            or (name == LEGACY_NAME and digest != "sha256:"+LEGACY_SUM)):
        raise u.UpdateError("智能伙伴的下载信息或校验值不匹配。")
    return Pack(version, u.PET_ARCHIVE.fullmatch(name).group(1), name, size, digest[7:])


def valid_meta(obj):
    return (isinstance(obj,dict) and obj.get("id")=="longlong" and obj.get("spriteVersionNumber")==2
            and obj.get("spritesheetPath")==FILES[1] and isinstance(obj.get("displayName"),str)
            and bool(obj["displayName"].strip()) and isinstance(obj.get("description"),str))


def parse_zip(path):
    from PySide6.QtCore import QBuffer, QIODevice, QSize
    from PySide6.QtGui import QImageReader
    try:
        with zipfile.ZipFile(path) as archive:
            files = [f for f in archive.infolist() if not f.is_dir()]
            if (len(files) != 2 or {f.filename for f in files}!={"longlong/"+n for n in FILES} or
                    any(f.file_size > (65536 if f.filename.endswith(".json") else MAX_ZIP) or
                        (f.external_attr >> 16) & 0o170000 == 0o120000 for f in files)):
                raise u.UpdateError("伙伴包的文件结构不符合预期。")
            record, sprite = (archive.read("longlong/"+n) for n in FILES)
        obj = json.loads(record.decode("utf-8-sig"))
        if not valid_meta(obj):
            raise u.UpdateError("未找到匹配的龙龙 V2 动画配置。")
        raw = QBuffer()
        raw.setData(sprite)
        raw.open(QIODevice.ReadOnly)
        image = QImageReader(raw,b"webp")
        if (sprite[:4]!=b"RIFF" or sprite[8:12]!=b"WEBP" or image.size()!=QSize(1536,2288)
                or image.read().isNull()):
            raise u.UpdateError("V2 动画表不完整，已停止部署。")
        return obj, record, sprite
    except (zipfile.BadZipFile,UnicodeError,ValueError,RuntimeError,KeyError) as err:
        raise u.UpdateError("无法读取伙伴压缩包，原文件未修改。") from err


def linked(path):
    return path.is_symlink() or getattr(path,"is_junction",lambda:False)()


def existing(folder):
    if linked(folder) or any(linked(folder/n) for n in FILES):
        raise u.UpdateError("伙伴位置是链接，请在实际安装目录确认后手动更新。")
    if not folder.exists():
        return None
    if not folder.is_dir():
        raise u.UpdateError("目标位置已被同名文件占用。")
    meta, sprite = (folder/n for n in FILES)
    if not meta.exists() and not sprite.exists():
        return None
    try:
        if meta.stat().st_size > 65536 or (sprite.exists() and sprite.stat().st_size > MAX_ZIP):
            raise ValueError
        data = json.loads(meta.read_text("utf-8-sig"))
        if not valid_meta(data):
            raise ValueError
        return data
    except (OSError, ValueError, RecursionError):
        raise u.UpdateError("同名目录中有无法识别的伙伴，已保留原文件。") from None


def status(folder):
    data = existing(folder)
    if not data:
        return "尚未安装"
    if not (folder/FILES[1]).is_file():
        return "缺少动画表，可重新部署"
    version = re.search(r"\d+\.\d+(?:\.\d+)?",data["description"])
    return "已安装" + ("   ·   "+version[0] if version else "")


def install(folder, progress, cancel, *, fetch=u._json, open_url=u._open):
    existing(folder)
    progress(0,"正在查找最新正式版的伙伴包…")
    package = latest(fetch)
    with TemporaryDirectory(prefix="dragon-pet-") as cache:
        path = u.verified_download(package.release,package.name,package.size,package.digest,
                                   Path(cache),progress,cancel,open_url)
        obj, record, image = parse_zip(path)
    old = existing(folder)
    if old and old["displayName"] != "龙龙":
        obj["displayName"] = old["displayName"]
        record = (json.dumps(obj,ensure_ascii=False,indent=2)+"\n").encode()
    if cancel.is_set():
        raise u.Cancelled("已取消部署。")
    folder.parent.mkdir(exist_ok=True,parents=True)
    with TemporaryDirectory(prefix=".pet-stage-",dir=folder.parent) as work:
        tmp = Path(work) / "longlong"
        tmp.mkdir()
        meta, sheet = FILES
        (tmp/meta).write_bytes(record)
        (tmp/sheet).write_bytes(image)
        if cancel.is_set():
            raise u.Cancelled("已取消部署。")
        if not folder.exists():
            tmp.replace(folder)
        else:
            # Retain unrelated files and a custom display name. If the second
            # replace fails, restore the former sheet before removing staging.
            existing(folder)
            dest = folder/sheet
            old_image = dest.read_bytes() if dest.is_file() else None
            if old_image == image and obj == old:
                return "已是最新伙伴 " + package.version + "，无需替换。"
            (tmp/sheet).replace(dest)
            try:
                (tmp/meta).replace(folder/meta)
            except OSError:
                if old_image is not None:
                    (tmp/sheet).write_bytes(old_image)
                    (tmp/sheet).replace(dest)
                else:
                    dest.unlink(missing_ok=True)
                raise
    return "已部署智能伙伴 " + package.version + "。到 Codex「设置 → 智能伙伴」刷新并选择。"
