"""Resolve local Markdown references for the standalone GitHub Release page."""
from pathlib import Path
import re
import runpy
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
VERSION = runpy.run_path(str(ROOT / "src/dragon_companion/__init__.py"))["__version__"]
PROJECT = "DoubleD600/CODEX-dragon-companion"
TAG = "v" + VERSION
REPOSITORY = f"https://github.com/{PROJECT}"
DOWNLOAD = f"{REPOSITORY}/releases/download/{TAG}/"
LINK = re.compile(r"\]\(([^)\s]+)\)")


def render(text):
    def absolute(match):
        target = match.group(1)
        if target.startswith(("https://", "#")):
            return match.group(0)
        path, separator, anchor = target.partition("#")
        local = (ROOT / path).resolve()
        if not local.is_relative_to(ROOT) or not local.is_file():
            raise ValueError(f"Missing public link {target}")
        kind = "raw" if local.suffix in (".webp", ".png", ".wav") else "document"
        prefix = (f"https://raw.githubusercontent.com/{PROJECT}/{TAG}/"
                  if kind == "raw" else f"{REPOSITORY}/blob/{TAG}/")
        return "](" + prefix + quote(path) + separator + quote(anchor) + ")"
    return LINK.sub(absolute, text)


def check_mac_manifest():
    # Signed image digests exist only after both native builds finish.
    entries = (ROOT/"docs/SHA256SUMS-macOS.txt").read_text(encoding="ascii").splitlines()
    expected = [f"DragonCompanion-v{VERSION}-macOS-{arch}.dmg" for arch in ("arm64","x86_64")]
    if ([row[66:] for row in entries] != expected or
            not all(re.fullmatch(r"[a-f0-9]{64}  .+",row) for row in entries)):
        raise ValueError("Attach checksums from both verified Mac images before releasing")


def main():
    check_mac_manifest()
    notes = render((ROOT / "RELEASE_NOTES.md").read_text(encoding="utf-8"))
    output = ROOT / "build" / "github-release.md"
    output.parent.mkdir(parents=True, exist_ok=True)
    # The release title is already displayed directly above the notes.
    output.write_text(notes.partition("\n")[2].lstrip(), encoding="utf-8")


if __name__ == "__main__":
    main()
