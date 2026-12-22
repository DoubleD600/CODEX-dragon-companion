import argparse
import json
import logging
import os
import sys
from dataclasses import asdict
from pathlib import Path

from .config import Settings, config_directory
from .desktop import DesktopAdapter
from .providers import make_provider
from . import __version__, trial_build


def profile(preview=False):
    if trial_build():
        return config_directory() / ("preview-trial-3.1" if preview else "trial-3.1")
    # The installed desktop keeps one profile across all stable upgrades.
    return config_directory() / ("preview-stable" if preview else "stable")


def preferences(directory, config=None, preview=False):
    from .preferences import read_prefs, save_prefs
    prefs = directory / "companion.json"
    if preview:
        return prefs
    if trial_build() and not config:
        if not prefs.exists():
            prefs_data = read_prefs(config_directory() / "stable" / "companion.json")
            # Trial copies preferences once. Never duplicate logins or conversations.
            prefs_data["chat_ai"] = False
            for key in ("x", "y", "key", "scope"):
                prefs_data.pop(key, None)
            save_prefs(prefs, prefs_data)
        return prefs
    legacy = config_directory() / "companion.json"
    if config:
        legacy = config.with_suffix(".pet.json")
        prefs = config.with_suffix("." + directory.name + ".pet.json")
    previous = (config.with_suffix(".2.1.pet.json") if config else
                config_directory() / "2.1" / "companion.json")
    if not prefs.exists() and previous.is_file():
        old = read_prefs(previous)
        if old:
            save_prefs(prefs, old)
    elif not prefs.exists() and legacy.is_file():
        old = read_prefs(legacy)
        # The 2.0 default should not hide a newly installed Live2D model.
        if old.get("skin") == "longlong":
            old.pop("skin")
        if old:
            save_prefs(prefs, old)
    return prefs


def main():
    parser = argparse.ArgumentParser(description="Dragon Companion desktop pet")
    parser.add_argument("--config", type=Path)
    parser.add_argument("--apply-update", type=int, help=argparse.SUPPRESS)
    parser.add_argument("--after-update", help=argparse.SUPPRESS)
    parser.add_argument("--preview", action="store_true",
                        help="Run a fictional 66-second offline story in an independent profile")
    parser.add_argument("--watch-codex", action="store_true")
    parser.add_argument("--snapshot", action="store_true")
    parser.add_argument("--snapshot-output", type=Path)
    parser.add_argument("--self-test", metavar="REPORT.json", type=Path,
                        help="Verify artwork and the renderer without showing a pet or reading conversations")
    parser.add_argument("--install-startup", action="store_true")
    parser.add_argument("--install-shortcut", action="store_true")
    parser.add_argument("--remove-startup", action="store_true")
    args = parser.parse_args()
    if args.apply_update is not None:
        from .install import apply_update
        return apply_update(args.apply_update, args.config)
    if args.self_test:
        # The Mac packaging job also exercises real Cocoa panels, using only
        # the fictional story. A regular self-test stays offscreen.
        if sys.platform != "darwin" or os.environ.get("QT_QPA_PLATFORM") != "cocoa":
            os.environ["QT_QPA_PLATFORM"] = "offscreen"
        from .diagnose import verify
        return verify(args.self_test)
    if args.preview and (args.config or args.watch_codex or args.install_startup or
                         args.install_shortcut or args.remove_startup):
        parser.error("--preview uses isolated settings. Start it on its own.")
    directory = profile(args.preview)
    directory.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(filename=directory / "app.log", level=logging.WARNING,
                        format="%(asctime)s %(levelname)s %(message)s")
    if args.preview:
        from .preview import settings as preview_settings, FirstFlight
        settings = preview_settings()
    else:
        settings = Settings.load(args.config)
    desktop = DesktopAdapter(settings)
    if args.install_startup or args.remove_startup:
        desktop.install_shortcut("startup", remove=args.remove_startup)
        return
    if args.install_shortcut:
        desktop.install_shortcut("desktop")
        return
    provider = FirstFlight() if args.preview else make_provider(settings)
    if args.snapshot or args.snapshot_output:
        content = json.dumps(asdict(provider.snapshot()), ensure_ascii=False, indent=2)
        if args.snapshot_output:
            args.snapshot_output.write_text(content, encoding="utf-8")
        elif sys.stdout is not None:
            print(content)
        else:
            (directory / "snapshot.json").write_text(content, encoding="utf-8")
        return
    from PySide6.QtCore import QLockFile, QTimer
    from PySide6.QtNetwork import QLocalServer, QLocalSocket
    from PySide6.QtWidgets import QApplication
    app = QApplication(sys.argv[:1])
    app.setApplicationDisplayName(settings.pet_name + " · 桌面伙伴")
    app.setQuitOnLastWindowClosed(False)
    if args.watch_codex:
        import subprocess
        lock = QLockFile(str(directory / "watcher.lock"))
        if not lock.tryLock(0):
            return
        previous = False
        def check():
            nonlocal previous
            running = desktop.running()
            if running and not previous:
                command = desktop.launch_command()
                if args.config:
                    command += ["--config", str(args.config.resolve())]
                subprocess.Popen(command, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            previous = running
        timer = QTimer()
        timer.timeout.connect(check)
        timer.start(2500)
        check()
        return app.exec()
    lock = QLockFile(str(directory / "pet.lock"))
    socket_name = "dragon-companion-" + __import__("hashlib").sha256(str(directory).encode()).hexdigest()[:16]
    if not lock.tryLock(0):
        socket = QLocalSocket()
        socket.connectToServer(socket_name)
        if socket.waitForConnected(1000):
            socket.write(b"show")
            socket.waitForBytesWritten(1000)
        return
    from .ui import PetWindow
    prefs = preferences(directory, args.config, args.preview)
    window = PetWindow(settings, provider, desktop, prefs)
    QLocalServer.removeServer(socket_name)
    server = QLocalServer()
    server.listen(socket_name)
    def show_existing():
        connection = server.nextPendingConnection()
        window.show_pet()
        connection.disconnectFromServer()
        connection.deleteLater()
    server.newConnection.connect(show_existing)
    window.show_pet()
    if args.preview:
        window.welcome()
    elif trial_build():
        from .preferences import read_prefs
        if "x" not in read_prefs(prefs):
            window.anchor = QApplication.primaryScreen().availableGeometry().center()
            window.ensure_geometry()
            window.save()
            window.mind.play("wave", window.clock(), "trial", text="试飞报到！右键点「选项」，来挑个声音吧。", seconds=7)
    else:
        if args.after_update:
            from .install import acknowledge
            acknowledge(args.after_update)
        window.updates.start(args.config)
    result = app.exec()
    from PySide6.QtCore import QThreadPool
    QThreadPool.globalInstance().waitForDone()
    server.close()
    return result


if __name__ == "__main__":
    sys.exit(main() or 0)
