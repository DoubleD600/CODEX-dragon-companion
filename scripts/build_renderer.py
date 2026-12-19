"""Build the optional local CPU renderer. No downloads and no system installs."""
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
PKG = ROOT / "src" / "dragon_companion"


def build():
    source = PKG / "puppet.c"
    artifact = PKG / ("longlong.dll" if os.name == "nt" else "liblonglong.so")
    compiler = os.environ.get("CC") or shutil.which("gcc") or shutil.which("clang")
    if compiler:
        flags = ["-std=c11", "-O3", "-Wall", "-Wextra", "-ffast-math"]
        if os.name == "nt":
            flags += ["-shared", "-static-libgcc", "-s"]
        else:
            flags += ["-dynamiclib" if sys.platform == "darwin" else "-shared", "-fPIC"]
        subprocess.run([compiler, *flags, str(source), "-o", str(artifact), "-lm"], check=True)
    elif os.name == "nt" and shutil.which("cl"):
        tmp = ROOT / "build" / "native"
        tmp.mkdir(exist_ok=True, parents=True)
        subprocess.run(["cl", "/nologo", "/O2", "/LD", "/std:c11", "/MT", str(source), "/link",
                        f"/OUT:{artifact}"], check=True, cwd=tmp)
    else:
        raise SystemExit("Use a C11 compiler (GCC, Clang or Developer PowerShell for VS).")
    print(artifact)


if __name__ == "__main__":
    build()
