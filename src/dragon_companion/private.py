"""Atomic per-user records outside the application and public package tree."""
import ctypes as C
import json
import os
from pathlib import Path
import sys
import tempfile


def _protect(data, encode):
    """Bind local Windows records to the signed-in OS user, without any prompts."""
    class Blob(C.Structure):
        _fields_ = [("size", C.c_uint32), ("data", C.c_void_p)]

    crypt = C.WinDLL("crypt32", use_last_error=True)
    free = C.WinDLL("kernel32").LocalFree
    free.argtypes, free.restype = [C.c_void_p], C.c_void_p
    func = crypt.CryptProtectData if encode else crypt.CryptUnprotectData
    func.argtypes = [C.POINTER(Blob), C.c_void_p, C.c_void_p, C.c_void_p, C.c_void_p, C.c_uint32, C.POINTER(Blob)]
    func.restype = C.c_int
    buf = C.create_string_buffer(data)
    src, out = Blob(len(data), C.addressof(buf)), Blob()
    if not func(C.byref(src), None, None, None, None, 1, C.byref(out)):
        raise OSError("Windows account protection unavailable")
    try:
        return C.string_at(out.data, out.size)
    finally:
        free(out.data)


def read(path: Path, *, public=False, limit=4 * 1024 * 1024):
    with path.open("rb") as f:
        data = f.read(limit + 1)
    if len(data) > limit:
        raise ValueError("Record too large")
    if not public and sys.platform == "win32":
        data = _protect(data, False)
    return json.loads(data.decode("utf-8-sig"))


def write(path: Path, value, *, public=False):
    data = json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode()
    if not public:
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        if sys.platform == "win32":
            data = _protect(data, True)
        else:
            path.parent.chmod(0o700)
    # mkstemp guarantees exclusive creation and mode 0600 on POSIX, also for exports.
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".writing-")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    finally:
        Path(tmp).unlink(missing_ok=True)
