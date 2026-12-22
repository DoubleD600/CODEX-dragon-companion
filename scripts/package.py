"""Create verified Windows and source archives from the distribution manifest."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import zipfile

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
PET = DIST / "DragonCompanion"
SRC = ROOT / "src" / "dragon_companion"
MODEL = SRC / "assets" / "models" / "Longlong"
VERSION = runpy.run_path(str(SRC / "__init__.py"))["__version__"]
DOCS = ("LICENSE", "README.md", "ASSETS.md", "ARCHITECTURE.md", "CHANGELOG.md",
        "RELEASE_NOTES.md", "config.example.json", "VALIDATION.md",
        "docs/GUIDE.md", "docs/INTEGRATION.md", "docs/LIVE2D.md", "docs/MACOS.md",
        "docs/media/whisper.webp", "docs/media/playtime.webp", "docs/media/flight.webp", "docs/media/bubbles.wav",
        "docs/media/live2d.webp", "docs/media/angles.png", "docs/media/expressions.png",
        "docs/media/mission.png", "docs/media/quota.webp", "docs/media/nickname.png",
        "docs/media/codex-pet.webp", "docs/media/chimes.wav", "docs/media/parcel.png",
        "examples/demo.json", "examples/snapshot.json", "examples/snapshot.schema.json")
CODE = ("launcher.py", "dragon-companion.spec", "Preview-Longlong.cmd", ".gitignore", ".gitattributes",
        "longlong-preview.png", "docs/media/longlong.webp", "docs/media/wipe.png", "docs/media/bowl.png",
        "pyproject.toml", "requirements-build.txt", "preview.png", "ui-preview.png",
        ".github/workflows/ci.yml", ".github/workflows/macos.yml", ".github/workflows/mirror.yml",
        "ops/mirror/dragon-companion.conf", "ops/mirror/dragon-rate.conf", "ops/mirror/install.sh",
        "ops/mirror/dragon-mirror.socket", "ops/mirror/dragon-mirror.service", "ops/mirror/sync.py",
        "src/dragon_companion/assets/voice/dragon.bank",
        "scripts/crosspet-v1.3.10.json")


def tree(folder):
    return sorted(p for p in folder.rglob("*") if p.is_file() and not p.is_symlink()
                  and "__pycache__" not in p.parts and p.suffix.lower() != ".pyc")


def source_files():
    files = [ROOT / name for name in DOCS + CODE]
    files += sorted(SRC.glob("*.py")) + [SRC / name for name in ("puppet.c", "stage.c", "voice.c", "chatter.c")]
    files += [p for p in tree(SRC / "assets") if not p.is_relative_to(MODEL.parent) and p.suffix.lower() in
              (".png", ".ico", ".svg", ".webp", ".md", ".txt", ".ttf")]
    files += model_files()
    files += sorted((ROOT / "author").glob("*.py"))
    files += sorted((ROOT / "author/moc3").glob("*.py"))
    files += [ROOT / p for p in ("author/moc3/LICENSE", "vendor/purism/LICENSE",
                                "author/assets/angles.png", "author/assets/prompt.md")]
    files += [p for p in tree(ROOT / "vendor/purism") if p.suffix in (".h",".c")]
    for sub, suffixes in (("scripts", {".py", ".ps1"}), ("tests", {".py", ".c"}),
                          ("third_party", {".md", ".txt"})):
        files += [p for p in tree(ROOT / sub) if p.suffix in suffixes]
    return files


def model_files():
    manifest = MODEL / "Longlong.model3.json"
    links = json.loads(manifest.read_text(encoding="utf8"))["FileReferences"]
    refs = [links["Moc"], links["DisplayInfo"], links["Physics"], *links["Textures"]]
    refs += [exp["File"] for exp in links["Expressions"]]
    refs += [motion["File"] for family in links["Motions"].values() for motion in family]
    paths = [manifest, MODEL / "Longlong.pins.json"] + [MODEL / name for name in refs]
    if set(paths) != set(tree(MODEL)) or any(not p.resolve().is_relative_to(MODEL.resolve()) for p in paths):
        raise ValueError("Unexpected, unsafe or incomplete model files")
    return sorted(paths)


def standalone_model():
    bundle = ROOT / "build" / "portable-model"
    bundle.mkdir(parents=True, exist_ok=True)
    files = []
    for source in model_files()+[ROOT/"docs/LIVE2D.md", ROOT/"ASSETS.md", ROOT/"LICENSE"]:
        dest = bundle / (source.relative_to(MODEL) if source.is_relative_to(MODEL) else source.name)
        dest.parent.mkdir(exist_ok=True, parents=True)
        shutil.copy2(source, dest)
        files.append(dest)
    return archive(DIST / f"Longlong-v{VERSION}-Cubism.zip", files, bundle, "Longlong")


def check_public_path(path):
    name = path.name.lower()
    if (name in {"config.json", "companion.json", "companion-options.dat", ".env", "auth.json", "registrations.dat", "conversation.dat", "dragon-chat.json"} or
            name.endswith((".pet.json", ".sqlite", ".sqlite-wal", ".sqlite-shm",
                           ".db", ".jsonl", ".log", ".pem", ".lock")) or
            (name == "snapshot.json" and path.as_posix() != "examples/snapshot.json")):
        raise ValueError(f"Personal file rejected: {path}")


def archive(output, sources, relative_to, prefix):
    sources = list(sources)
    for path in sources:
        if not path.resolve().is_relative_to(relative_to.resolve()) or path.is_symlink():
            raise ValueError(f"Invalid archive path {path}")
        check_public_path(path.relative_to(relative_to))
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for path in sources:
            arcname = prefix + "/" + path.relative_to(relative_to).as_posix()
            z.write(path, arcname)
    with zipfile.ZipFile(output) as z:
        bad = z.testzip()
        if bad:
            raise ValueError("ZIP integrity error in " + bad)
    print(output.name, output.stat().st_size, flush=True)
    return checksum(output)


def checksum(output):
    h = hashlib.sha256()
    with output.open("rb") as f:
        for data in iter(lambda: f.read(1024 * 1024), b""):
            h.update(data)
    return h.hexdigest() + "  " + output.name


def chat_notices(folder):
    from importlib.metadata import distribution
    folder.mkdir(parents=True, exist_ok=True)
    for package in ("PyJWT", "cryptography", "cffi", "pycparser", "miniaudio"):
        dist = distribution(package)
        texts = [path.read_text(encoding="utf-8") for path in dist.files
                 if ".dist-info/" in path.as_posix() and path.name.startswith("LICENSE")]
        if not texts:
            raise ValueError("Missing license for " + package)
        source = f"https://pypi.org/project/{package}/{dist.version}/"
        notice = f"{package} {dist.version}\n{source}\n\n" + "\n".join(texts)
        (folder / (package + "-LICENSE.txt")).write_text(notice, encoding="utf-8")


def package(trial=False):
    baked_assets = PET / "_internal" / "dragon_companion" / "assets"
    if (baked_assets / "trial.flag").exists() != trial or not (baked_assets / "voice/dragon.bank").is_file():
        raise ValueError("This build does not match the requested channel")
    if (baked_assets / "dragon-girl/SKILL.md").read_bytes() != (SRC / "assets/dragon-girl/SKILL.md").read_bytes():
        raise ValueError("The persona file changed after the build")
    report = ROOT / "build" / "frozen-self-test.json"
    report.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([str(PET / "DragonCompanion.exe"), "--self-test", str(report)],
                   timeout=45, check=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    result = json.loads(report.read_text(encoding="utf-8"))
    if not result.get("ok") or result.get("version") != VERSION:
        raise ValueError("Frozen image check failed")
    for key in ("offline_preview", "rename", "suspend_resume", "chat_assets", "chat_bubble"):
        if not result.get(key):
            raise ValueError("Incomplete self-test: " + key)
    if result.get("sheet_sha256") != hashlib.sha256((SRC / "assets/longlong/turnaround.png").read_bytes()).hexdigest():
        raise ValueError("The build and the source use different artwork")
    if result.get("depleted_sha256") != hashlib.sha256((SRC / "assets/longlong/depleted.png").read_bytes()).hexdigest():
        raise ValueError("The build and the source use different quota artwork")
    if result.get("model_sha256") != hashlib.sha256((MODEL/"Longlong.moc3").read_bytes()).hexdigest():
        raise ValueError("The build and source use different rigs")
    for path in model_files():
        baked=PET/"_internal"/path.relative_to(SRC.parent)
        if not baked.is_file() or baked.read_bytes()!=path.read_bytes():
            raise ValueError("Incorrect model asset " + path.name)
    print("Verified", result, flush=True)
    if not result.get("voice_count") or not result.get("voice_options"):
        raise ValueError("Missing voice bank or voice settings")
    for name in DOCS:
        (PET / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / name, PET / name)
    shutil.copytree(ROOT / "third_party", PET / "THIRD_PARTY_LICENSES", dirs_exist_ok=True)
    chat_notices(PET / "THIRD_PARTY_LICENSES")
    shutil.copy2(ROOT / "Preview-Longlong.cmd", PET / "Preview-Longlong.cmd")
    for lib,src in (("PurismCore","vendor/purism"),("Moc3Builder","author/moc3")):
        shutil.copy2(ROOT / src / "LICENSE", PET / "THIRD_PARTY_LICENSES" / (lib + "-LICENSE.txt"))
    for name in ("LICENSE.md", "CREDITS.md"):
        shutil.copy2(SRC / "assets/crosspet" / name, PET / "THIRD_PARTY_LICENSES" / ("CROSSPET-" + name))
    index = PET / "installed-files.json"
    names = {p.relative_to(PET).as_posix() for p in tree(PET)}
    index.write_text(json.dumps({"product": "DragonCompanion", "version": VERSION,
                                 "files": sorted(names | {index.name})}, indent=2) + "\n", encoding="utf-8")
    if trial:
        result = archive(DIST / f"DragonCompanion-v{VERSION}-trial-windows-x64.zip", tree(PET), PET, PET.name)
        (DIST / "SHA256SUMS.txt").write_text(result + "\n", encoding="ascii")
        return
    sums = [
        archive(DIST / f"DragonCompanion-v{VERSION}-windows-x64.zip", tree(PET), PET, PET.name),
        archive(DIST / f"dragon-companion-v{VERSION}-source.zip", source_files(), ROOT,
                "dragon-companion-" + VERSION),
        standalone_model(),
    ]
    video = DIST / ("Longlong-" + VERSION.rsplit(".",1)[0] + ".mp4")
    if video.is_file():
        sums.append(checksum(video))
    (DIST / "SHA256SUMS.txt").write_text("\n".join(sums) + "\n", encoding="ascii")


if __name__ == "__main__":
    if os.name != "nt":
        raise SystemExit("The Windows release must be built on Windows.")
    parser = argparse.ArgumentParser()
    parser.add_argument("--trial", action="store_true", help="Only package a private local Windows trial")
    args = parser.parse_args()
    if args.trial:
        DIST = DIST / "win31"
        PET = DIST / "DragonCompanion"
    package(args.trial)
