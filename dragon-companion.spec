from pathlib import Path
import platform
import os
import runpy
import sys
root = Path(SPECPATH)
mac = sys.platform == "darwin"
rig = root / 'src' / 'dragon_companion' / ('longlong.dll' if sys.platform == 'win32' else 'liblonglong.so')
if not rig.exists():
    raise FileNotFoundError('Run scripts/build_renderer.py before packaging')
assets = root / "src/dragon_companion/assets"
data = [(str(file), str(Path('dragon_companion/assets') / file.parent.relative_to(assets)))
        for file in assets.rglob('*') if file.is_file() and not file.is_symlink() and
        ((file.is_relative_to(assets / 'models' / 'Longlong') and file.suffix in ('.png','.moc3','.json')) or
         (not file.is_relative_to(assets / 'models') and
          file.suffix in ('.png','.ico','.svg','.md','.txt','.ttf','.webp')))]
bank = assets / 'voice' / 'dragon.bank'
if bank.is_symlink() or not bank.is_file():
    raise FileNotFoundError("Missing offline recording bank")
data.append((str(bank), 'dragon_companion/assets/voice'))
if mac:
    data.append((str(root / 'docs/media/codex-pet.webp'), 'docs/media'))
if sys.platform == 'win32' and os.getenv('DRAGON_WINDOWS_TRIAL') == '1':
    flag = root / 'build' / 'win31' / 'trial.flag'
    flag.parent.mkdir(parents=True, exist_ok=True)
    flag.write_text('trial-3.1\n', encoding='utf8')
    data.append((str(flag), 'dragon_companion/assets'))
a = Analysis([str(root / 'launcher.py')], pathex=[str(root / 'src')],
    binaries=[(str(rig), 'dragon_companion')], datas=data,
    hiddenimports=['_miniaudio', '_cffi_backend'], hookspath=[], hooksconfig={}, runtime_hooks=[],
    excludes=['tkinter', 'PySide6.QtQml', 'PySide6.QtQuick', 'PySide6.QtOpenGL',
              'numpy', 'live2d', 'OpenGL', 'PIL', 'imageio_ffmpeg'], noarchive=False)
if sys.platform == 'win32':
    # This CPU QWidget application uses QtNetwork only for a local socket.
    # Exclude Mesa and TLS plugins, including unrelated OpenSSL builds
    # discovered through PATH. Keep Python's own _hashlib / _ssl dependencies.
    def needed(entry):
        file = Path(entry[0])
        name = file.name.lower()
        if name in ('icuuc.dll', 'icudt78.dll', 'ucrtbase.dll', 'opengl32sw.dll'):
            return False
        if name in ('libcrypto-3-x64.dll', 'libssl-3-x64.dll'):
            return Path(entry[1]).resolve().is_relative_to(Path(sys.base_prefix).resolve())
        if file.parent.name.lower() in ('networkinformation', 'tls'):
            return False
        return not name.startswith('api-ms-win-')
    a.binaries = [entry for entry in a.binaries if needed(entry)]
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name='DragonCompanion',
    debug=False, bootloader_ignore_signals=False, strip=False, upx=False,
    console=False, target_arch=platform.machine() if mac else None,
    icon=None if mac else str(root / 'src/dragon_companion/assets/longlong/longlong.ico'))
coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, name='DragonCompanion')
if mac:
    version = runpy.run_path(str(root / 'src/dragon_companion/__init__.py'))['__version__']
    app = BUNDLE(coll, name='龙龙.app', icon=str(root / 'build/Longlong.icns'),
                 bundle_identifier='io.github.doubled600.DragonCompanion',
                 version=version, info_plist={
                     'CFBundleName': '龙龙', 'CFBundleDisplayName': '龙龙',
                     'CFBundleShortVersionString': version,
                     'CFBundleDevelopmentRegion': 'zh_CN',
                     'LSMinimumSystemVersion': '13.0',
                     'LSUIElement': True, 'NSHighResolutionCapable': True,
                 })
