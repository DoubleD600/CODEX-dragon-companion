"""Pull only complete, public stable releases. Requires Python 3.8+ and no tokens."""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import socket
import tempfile
import time
from urllib.parse import urlsplit
from urllib.request import Request, HTTPRedirectHandler, build_opener

REPO = "DoubleD600/CODEX-dragon-companion"
API = "https://api.github.com/repos/" + REPO + "/releases/latest"
ORIGIN = "https://github.com/" + REPO + "/releases/download/"
CDNS = {"github.com", "api.github.com", "objects.githubusercontent.com",
        "release-assets.githubusercontent.com", "github-releases.githubusercontent.com"}
ROOT = Path("/var/www/dragon-companion")
STATE = Path("/var/lib/dragon-mirror")
DEVICES = {"windows-x64":"windows-x64.zip", "macos-arm64":"macOS-arm64.dmg",
           "macos-x86_64":"macOS-x86_64.dmg"}
TAG = re.compile(r"v(?:0|[1-9][0-9]{0,7})(?:\.(?:0|[1-9][0-9]{0,7})){2}")
PET = re.compile(r"Longlong-[0-9]{1,6}(?:\.[0-9]{1,6}){1,2}-Codex\.zip")
MB = 1024*1024


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


class Redirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        to = urlsplit(newurl)
        require(to.scheme == "https" and to.netloc in CDNS, "Unexpected download destination")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def get(url):
    return build_opener(Redirect()).open(Request(url, headers={"User-Agent":"DragonCompanion-Mirror"}),
                                         timeout=30)


def info():
    with get(API) as resp:
        payload = resp.read(MB+1)
    require(len(payload) <= MB, "Oversize release metadata")
    release = json.loads(payload)
    tag = release.get("tag_name")
    require(release.get("draft") is False and release.get("prerelease") is False
            and TAG.fullmatch(tag or ""), "Not a stable release")
    assets = {}
    for item in release["assets"]:
        name = item["name"]
        require(name not in assets, "Duplicate asset")
        assets[name] = item
    names = ["update.json"] + ["DragonCompanion-"+tag+"-"+suffix for suffix in DEVICES.values()]
    extras = [n for n in assets if PET.fullmatch(n)]
    require(len(extras) <= 1, "Ambiguous pet archive")
    if extras:
        names.extend(extras)
        if extras[0]+".sha256" in assets:
            names.append(extras[0]+".sha256")
    selected = {}
    for name in names:
        item = assets[name]
        size = item["size"]
        limit = MB if name == "update.json" or name.endswith(".sha256") else 16*MB if name in extras else 512*MB
        require(isinstance(size,int) and 0 < size <= limit and item.get("state") == "uploaded" and
                item["browser_download_url"] == ORIGIN+tag+"/"+name and
                re.fullmatch(r"sha256:[a-f0-9]{64}",item["digest"]), "Invalid GitHub asset")
        selected[name] = {k:item[k] for k in ("name","browser_download_url","size","state","digest")}
    return tag, selected


def verified(path, item):
    if path.is_symlink() or not path.is_file() or path.stat().st_size != item["size"]:
        return False
    digest = hashlib.sha256()
    with path.open("rb") as src:
        for b in iter(lambda:src.read(MB),b""):
            digest.update(b)
    return "sha256:"+digest.hexdigest()==item["digest"]


def fetch(folder, item):
    path = folder / item["name"]
    if verified(path, item):
        return path
    print("Fetching", path.name, item["size"],flush=True)
    temp = path.with_suffix(path.suffix+".partial")
    offset = temp.stat().st_size if temp.is_file() else 0
    for retry in range(3):
        try:
            offset = temp.stat().st_size if temp.is_file() else 0
            if offset >= item["size"]:
                offset = 0
            req = Request(item["browser_download_url"], headers={"User-Agent":"DragonCompanion-Mirror"})
            if offset:
                req.add_header("Range","bytes=%s-"%offset)
            with build_opener(Redirect()).open(req,timeout=40) as response:
                if response.status != 206:
                    offset = 0
                with temp.open("ab" if offset else "wb") as dest:
                    for chunk in iter(lambda:response.read(256*1024), b""):
                        offset += len(chunk)
                        require(offset <= item["size"], "Oversize package")
                        dest.write(chunk)
            require(verified(temp,item), "Download size or SHA-256 mismatch")
            temp.chmod(0o644)
            temp.replace(path)
            return path
        except (OSError, ValueError) as error:
            if retry == 2:
                raise
            print("Retry",path.name,type(error).__name__,flush=True)
            time.sleep(2+retry*4)


def publish():
    tag, items = info()
    latest = ROOT / "latest"
    if (latest / "update.json").is_file():
        previous = json.loads((latest / "update.json").read_bytes())["tag"]
        require(TAG.fullmatch(previous) and tuple(map(int,previous[1:].split(".")))
                <=tuple(map(int,tag[1:].split("."))),"Refusing version downgrade")
    listing = dict(tag_name=tag, draft=False, prerelease=False, assets=list(items.values()))
    catalog = json.dumps(listing, separators=(",",":"), sort_keys=True).encode()
    key = tag+"-"+hashlib.sha256(catalog).hexdigest()[:16]
    objects, public = ROOT / ".objects", ROOT / "download"
    for directory in (objects, public):
        directory.mkdir(mode=0o755,exist_ok=True)
    folder = objects / key
    folder.mkdir(mode=0o755,exist_ok=True)
    if (latest.resolve() == folder and (folder / "release.json").is_file() and
            all((folder / n).is_file() and (folder / n).stat().st_size == a["size"] for n,a in items.items())):
        print("Up to date",tag,flush=True)
        return
    manifest = json.loads(fetch(folder, items["update.json"]).read_bytes())
    require(manifest.get("product") == "DragonCompanion" and manifest.get("schema") == 1
            and manifest.get("version") == tag[1:] and manifest.get("tag") == tag and
            manifest.get("channel")=="stable" and manifest.get("draft",False) is False and
            manifest.get("prerelease",False) is False and manifest.get("changelog","").strip(),
            "Invalid stable update manifest")
    for device, suffix in DEVICES.items():
        item = items["DragonCompanion-"+tag+"-"+suffix]
        row = manifest["platforms"][device]
        require(row["url"] == item["browser_download_url"] and row["bytes"] == item["size"]
                and "sha256:"+row["sha256"] == item["digest"], "Inconsistent package manifest")
    for name, asset in items.items():
        if name != "update.json":
            path = fetch(folder,asset)
            if name.endswith(".sha256"):
                require(path.read_text("ascii").split()==[items[name[:-7]]["digest"][7:],name[:-7]],
                        "Companion digest mismatch")
    # Readers see a whole generation. Nothing partially downloaded is routable.
    current = folder/"release.json"
    current.write_bytes(catalog)
    current.chmod(0o644)
    for dest,link in ((public/tag, "../.objects/"+key), (latest, "download/"+tag)):
        pending = dest.with_name(".next-"+dest.name)
        pending.unlink(missing_ok=True)
        pending.symlink_to(link)
        pending.replace(dest)
    print("Published",tag,flush=True)
    # Keep the preceding version for downloads that started before a release.
    versions = sorted((d for d in public.iterdir() if d.is_symlink() and TAG.fullmatch(d.name)),
                      key=lambda d:tuple(map(int,d.name[1:].split("."))),reverse=True)
    for stale in versions[2:]:
        stale.unlink()
    used = {d.resolve() for d in versions[:2]}
    for old in objects.iterdir():
        if (old not in used and old != folder and not old.is_symlink() and old.is_dir()
                and re.fullmatch(r"v[0-9]+\.[0-9]+\.[0-9]+-[0-9a-f]{16}",old.name)
                and time.time()-old.stat().st_mtime > 3600):
            shutil.rmtree(old)


def refresh(interval=0):
    with (STATE/"sync.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return
        stamp = STATE/"checked"
        if interval and stamp.exists() and 0 <= time.time()-stamp.stat().st_mtime < interval:
            return
        stamp.touch()
        publish()


def wake():
    # systemd passes one Unix stream socket. nginx strips the body, URL,
    # query, credentials and all other inputs. There is no upload handler.
    with socket.socket(fileno=3) as listener:
        listener.settimeout(3)
        conn, _ = listener.accept()
        with conn:
            conn.settimeout(2)
            header = conn.recv(8192)
            post = header.startswith(b"POST ")
            conn.sendall(b"HTTP/1.0 200 OK\r\nContent-Length: 2\r\nConnection: close\r\n\r\nOK")
    refresh(90 if post else 900)


if __name__ == "__main__":
    os.umask(0o022)
    parser = argparse.ArgumentParser()
    parser.add_argument("--socket",action="store_true")
    args=parser.parse_args()
    try:
        wake() if args.socket else refresh()
    except Exception as e:
        # Do not put expiring GitHub CDN query strings in logs.
        print("Sync failed",type(e).__name__,getattr(e,"code",""),str(e) if type(e) is ValueError else "",flush=True)
        raise SystemExit(1)
