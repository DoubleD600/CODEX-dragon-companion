"""Create verified Windows and source archives from the distribution manifest."""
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
VERSION = runpy.run_path(str(SRC / "__init__.py"))["__version__"]
DOCS = ("LICENSE", "README.md", "ASSETS.md", "ARCHITECTURE.md", "CHANGELOG.md",
        "RELEASE_NOTES.md", "config.example.json", "longlong-preview.png", "VALIDATION.md",
        "docs/GUIDE.md", "docs/INTEGRATION.md", "docs/media/longlong.webp",
        "docs/media/wipe.png", "docs/media/bowl.png",
        "examples/demo.json", "examples/snapshot.json", "examples/snapshot.schema.json")
CODE = ("launcher.py", "dragon-companion.spec", ".gitignore", ".gitattributes",
        "pyproject.toml", "requirements-build.txt", "preview.png", "ui-preview.png",
        ".github/workflows/ci.yml", "scripts/crosspet-v1.3.10.json")


def tree(folder):
    return sorted(p for p in folder.rglob("*") if p.is_file() and not p.is_symlink()
                  and "__pycache__" not in p.parts and p.suffix.lower() != ".pyc")


def source_files():
    files = [ROOT / name for name in DOCS + CODE]
    files += sorted(SRC.glob("*.py")) + [SRC / "puppet.c"]
    files += [p for p in tree(SRC / "assets") if p.suffix.lower() in
              (".png", ".ico", ".webp", ".md", ".txt", ".ttf")]
    for sub, suffixes in (("scripts", {".py", ".ps1"}), ("tests", {".py"}),
                          ("third_party", {".md", ".txt"})):
        files += [p for p in tree(ROOT / sub) if p.suffix in suffixes]
    return files


def check_public_path(path):
    name = path.name.lower()
    if (name in {"config.json", "companion.json", ".env", "auth.json"} or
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
    h = hashlib.sha256()
    with output.open("rb") as f:
        for data in iter(lambda: f.read(1024 * 1024), b""):
            h.update(data)
    print(output.name, output.stat().st_size, flush=True)
    return h.hexdigest() + "  " + output.name


def package():
    report = ROOT / "build" / "frozen-self-test.json"
    report.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([str(PET / "DragonCompanion.exe"), "--self-test", str(report)],
                   timeout=45, check=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    result = json.loads(report.read_text(encoding="utf-8"))
    if not result.get("ok") or result.get("version") != VERSION:
        raise ValueError("Frozen image check failed")
    if result.get("sheet_sha256") != hashlib.sha256((SRC / "assets/longlong/turnaround.png").read_bytes()).hexdigest():
        raise ValueError("The build and the source use different artwork")
    if result.get("depleted_sha256") != hashlib.sha256((SRC / "assets/longlong/depleted.png").read_bytes()).hexdigest():
        raise ValueError("The build and the source use different quota artwork")
    print("Verified", result, flush=True)
    for name in DOCS:
        (PET / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / name, PET / name)
    shutil.copytree(ROOT / "third_party", PET / "THIRD_PARTY_LICENSES", dirs_exist_ok=True)
    for name in ("LICENSE.md", "CREDITS.md"):
        shutil.copy2(SRC / "assets/crosspet" / name, PET / "THIRD_PARTY_LICENSES" / ("CROSSPET-" + name))
    sums = [
        archive(DIST / f"DragonCompanion-v{VERSION}-windows-x64.zip", tree(PET), PET, PET.name),
        archive(DIST / f"dragon-companion-v{VERSION}-source.zip", source_files(), ROOT,
                "dragon-companion-" + VERSION),
    ]
    (DIST / "SHA256SUMS.txt").write_text("\n".join(sums) + "\n", encoding="ascii")


if __name__ == "__main__":
    if os.name != "nt":
        raise SystemExit("The Windows release must be built on Windows.")
    package()
