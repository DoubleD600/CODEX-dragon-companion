"""Assemble an allowlisted release after Windows and both Mac jobs succeed."""
from hashlib import sha256
import json
from pathlib import Path
import re
import shutil
import sys
import zipfile

from package import ROOT, MODEL, VERSION
import release_notes
sys.path.insert(0, str(ROOT / "src"))
from dragon_companion.updates import (RELEASES, TARGETS, download_url, filename,
                                      parse_manifest, version_key)

COMPANION = "Longlong-2.1-Codex.zip"
COMPANION_HASH = "748e47056aa67f96248d4af97f0a2c29ad83d270fce0685d87184f8b720ffcda"


def digest(path):
    with path.open("rb") as f:
        h = sha256()
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
        return h.hexdigest()


def verify_mac(path, device, actual):
    data = json.loads(path.with_suffix(".json").read_text(encoding="utf-8"))
    if (data["architecture"] != device.removeprefix("macos-") or data["version"] != VERSION
            or data["image"] != path.name or data["sha256"] != actual):
        raise ValueError("Wrong macOS build report for " + path.name)
    expected = digest(MODEL / "Longlong.moc3")
    for backend in ("cocoa", "offscreen"):
        r = data["checks"][backend]
        if (r["version"] != VERSION or r["platform"] != backend or r["model_sha256"] != expected
                or not all(r.get(k) for k in ("ok", "native", "offline_preview", "suspend_resume", "rename", "chat_assets", "chat_bubble"))):
            raise ValueError("Unverified Mac launch")


def verify_win(path):
    with zipfile.ZipFile(path) as archive:
        data = json.loads(archive.read("DragonCompanion/installed-files.json"))
        files = {"DragonCompanion/" + name for name in data["files"]}
        if (data["version"] != VERSION or data["product"] != "DragonCompanion" or
                set(archive.namelist()) != files or len(files) != len(archive.namelist())
                or "DragonCompanion/DragonCompanion.exe" not in files):
            raise ValueError("Windows package does not match its installation manifest")
        model = "DragonCompanion/_internal/dragon_companion/assets/models/Longlong/Longlong.moc3"
        if archive.read(model) != (MODEL / "Longlong.moc3").read_bytes():
            raise ValueError("Wrong Windows model")


def notes():
    source = (ROOT / "RELEASE_NOTES.md").read_text(encoding="utf-8")
    text = source.partition("## 更新要点\n")[2].partition("\n## ")[0].strip()
    if not text or len(text) > 2000 or re.search(r"[<>]|\]\(", text):
        raise ValueError("Expected concise plain-text release highlights")
    return "\n".join("• " + line.removeprefix("- ") for line in text.splitlines() if line.strip())


def assemble(folder, out, tag):
    version_key(VERSION)
    if tag != "v" + VERSION:
        raise ValueError("Only the exact stable version tag may be published")
    out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()):
        raise ValueError("Use a new, empty publication directory")
    packages, mac = {}, []
    for device in TARGETS:
        name = filename(VERSION, device)
        path = folder / name
        actual = digest(path)
        if device.startswith("macos-"):
            verify_mac(path, device, actual)
            mac.append(actual + "  " + name)
        else:
            verify_win(path)
        packages[device] = {"url": download_url(VERSION, device),
                            "sha256": actual, "bytes": path.stat().st_size}
    meta = {"schema": 1, "product": "DragonCompanion", "version": VERSION, "tag": tag,
            "channel": "stable", "prerelease": False, "changelog": notes(),
            "release": f"{RELEASES}/tag/{tag}", "platforms": packages,
            "companion": {"name": COMPANION, "bytes": (folder / COMPANION).stat().st_size,
                          "url": f"{RELEASES}/download/{tag}/{COMPANION}", "sha256": COMPANION_HASH}}
    for device in TARGETS:
        if parse_manifest(meta, device, "0.0.0").version != VERSION:
            raise ValueError("Client did not accept the release")
    windows = [filename(VERSION, "windows-x64"), f"dragon-companion-v{VERSION}-source.zip",
               f"Longlong-v{VERSION}-Cubism.zip", "Longlong-" + VERSION.rsplit(".", 1)[0] + ".mp4"]
    sums = (folder / "SHA256SUMS.txt").read_text("ascii").splitlines()
    if sums != [digest(folder / name) + "  " + name for name in windows]:
        raise ValueError("Unexpected or missing Windows build output")
    if digest(folder / COMPANION) != COMPANION_HASH:
        raise ValueError("The separate Codex companion ZIP does not match its pinned release")
    for name in [*windows, "SHA256SUMS.txt", COMPANION, filename(VERSION, "macos-arm64"),
                 filename(VERSION, "macos-x86_64")]:
        if name.endswith(".zip"):
            with zipfile.ZipFile(folder / name) as z:
                if z.testzip():
                    raise ValueError("Damaged archive " + name)
        shutil.copyfile(folder / name, out / name)
    (out / "SHA256SUMS-macOS.txt").write_text("\n".join(mac) + "\n", encoding="ascii")
    (out / (COMPANION + ".sha256")).write_text(COMPANION_HASH + "  " + COMPANION + "\n", encoding="ascii")
    (out / "update.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    release_notes.main()
    print("Verified release", tag, sorted(p.name for p in out.iterdir()))


if __name__ == "__main__":
    assemble(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3])
