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
    lib = ROOT / "vendor" / "purism"
    group = [str(source), str(PKG / "stage.c"), str(PKG / "chatter.c"),
             *map(str, sorted((lib / "src").glob("*.c")))]
    if os.name == "nt":
        group.append(str(PKG / "voice.c"))
    artifact = PKG / ("longlong.dll" if os.name == "nt" else "liblonglong.so")
    compiler = os.environ.get("CC") or shutil.which("gcc") or shutil.which("clang")
    if compiler:
        flags = ["-std=c11", "-O3", "-Wall", "-Wextra", "-fno-math-errno", "-I", str(lib / "include")]
        if os.name == "nt":
            flags += ["-shared", "-static-libgcc", "-s", "-Wno-attributes"]
        else:
            flags += ["-dynamiclib" if sys.platform == "darwin" else "-shared", "-fPIC"]
            if sys.platform == "darwin":
                flags += ["-mmacosx-version-min=13.0", "-Wl,-install_name,@rpath/liblonglong.so"]
        libs = ["-lole32", "-luuid"] if os.name == "nt" else []
        subprocess.run([compiler, *flags, *group, "-o", str(artifact), "-lm", *libs], check=True)
    elif os.name == "nt" and shutil.which("cl"):
        tmp = ROOT / "build" / "native"
        tmp.mkdir(exist_ok=True, parents=True)
        subprocess.run(["cl", "/nologo", "/O2", "/LD", "/std:c11", "/MT", "/I" + str(lib / "include"), *group, "/link",
                        "ole32.lib", "uuid.lib", f"/OUT:{artifact}"], check=True, cwd=tmp)
    else:
        raise SystemExit("Use a C11 compiler (GCC, Clang or Developer PowerShell for VS).")
    print(artifact)


if __name__ == "__main__":
    build()
