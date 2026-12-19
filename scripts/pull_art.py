"""One-time opt-in retrieval of the unmodified, attributed CrossPet white dragon stills."""
import concurrent.futures
import hashlib
import json
import time
import urllib.request
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
DEST = BASE / "src" / "dragon_companion" / "assets" / "crosspet"
ORIGIN = "https://raw.githubusercontent.com/lokicorvus/crosspet/v1.3.10/characters/gpt/"
MANIFEST = json.loads((BASE / "scripts/crosspet-v1.3.10.json").read_text("utf-8"))


def valid(data, entry):
    return (len(data) == entry["bytes"] and
            hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest() == entry["sha"])


def fetch(entry):
    name = entry["name"]
    if Path(name).name != name or not name.endswith(".webp"):
        raise ValueError(name)
    dest = DEST / name
    if dest.exists() and valid(dest.read_bytes(), entry):
        return
    for n in range(3):
        try:
            request = urllib.request.Request(ORIGIN + name, headers={"User-Agent": "DragonCompanion/2.0"})
            with urllib.request.urlopen(request, timeout=25) as stream:
                data = stream.read(entry["bytes"] + 1)
            if not valid(data, entry):
                raise ValueError("Git blob mismatch: " + name)
            dest.write_bytes(data)
            return
        except OSError:
            if n == 2:
                raise
            time.sleep(1 + n)


if __name__ == "__main__":
    DEST.mkdir(exist_ok=True, parents=True)
    with concurrent.futures.ThreadPoolExecutor(6) as pool:
        list(pool.map(fetch, MANIFEST))
    print(f"Verified {len(MANIFEST)} CrossPet v1.3.10 assets.")
