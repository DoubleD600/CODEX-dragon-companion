"""Mac integrations must not touch a real desktop, player or conversation."""
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from PySide6.QtCore import QPoint, Qt

from dragon_companion import audio, chime, desktop, ui
from dragon_companion.config import Settings
from dragon_companion.preview import settings as offline_settings


class MacTests(unittest.TestCase):
    def test_finder_activation_and_isolated_preview(self):
        options = Settings(desktop_processes=("Codex", "ChatGPT"))
        if sys.platform == "darwin":
            self.assertEqual(options.desktop_processes, Settings().desktop_processes)
        with patch.object(desktop.sys, "platform", "darwin"), patch.object(desktop.subprocess, "run") as run:
            self.assertFalse(desktop.DesktopAdapter(offline_settings()).focus())
            run.assert_not_called()
            run.side_effect = [Mock(returncode=1), Mock(returncode=0)]
            self.assertTrue(desktop.DesktopAdapter(options).focus())
            self.assertEqual([c.args[0] for c in run.call_args_list],
                             [["/usr/bin/open", "-a", "Codex"], ["/usr/bin/open", "-a", "ChatGPT"]])

    def test_frozen_preview_starts_without_user_parameters(self):
        adapter = desktop.DesktopAdapter(Settings(data_root="unused"))
        with patch.object(desktop.sys, "frozen", True, create=True), patch.object(desktop.subprocess, "Popen") as spawn:
            adapter.open_preview()
            self.assertEqual(spawn.call_args.args[0], [sys.executable, "--preview"])
            self.assertEqual(spawn.call_args.kwargs["env"]["PYINSTALLER_RESET_ENVIRONMENT"], "1")

    def test_local_voice_uses_a_pipe_and_stops_on_replacement(self):
        first, second = Mock(), Mock()
        first.stdin, second.stdin = self.pipe(), self.pipe()
        first.poll.return_value = None
        second.poll.return_value = 0
        with patch.object(audio.sys, "platform", "darwin"), patch.object(
                audio.subprocess, "Popen", side_effect=[first, second]) as spawn:
            engine = audio.Audio().voice()
            engine.speak("龙龙出发")
            self.assertTrue(engine.busy())
            first.stdin.write.assert_called_once_with("龙龙出发".encode())
            engine.speak("到啦")
            first.terminate.assert_called_once()
            first.wait.assert_called_once()
            self.assertFalse(engine.busy())
            engine.close()
            for call in spawn.call_args_list:
                self.assertEqual(call.args[0], ["/usr/bin/say"])
                self.assertEqual(call.kwargs["stdin"], audio.subprocess.PIPE)

    @staticmethod
    def pipe():
        from unittest.mock import MagicMock
        stream = MagicMock()
        stream.__enter__.return_value = stream
        return stream

    def test_cue_only_uses_a_temporary_generated_wave(self):
        def foreground(*, target, daemon):
            return SimpleNamespace(start=target)
        with patch.object(chime.sys, "platform", "darwin"), patch.object(
                chime.threading, "Thread", foreground), patch.object(chime.subprocess, "run") as play:
            chime.play("pat")
        program, path = play.call_args.args[0]
        self.assertEqual(program, "/usr/bin/afplay")
        self.assertEqual(Path(path).suffix, ".wav")
        self.assertFalse(Path(path).exists())
        self.assertFalse(chime.lock.locked())

    def test_trackpad_ignores_boundaries_and_momentum(self):
        w = Mock(expanded=False, scroll_target=None, scroll_amount=0, zoom=1)
        w.sprite_hit.return_value = True
        event = Mock()
        event.modifiers.return_value = Qt.KeyboardModifier.NoModifier
        event.angleDelta.return_value = QPoint()
        with patch.object(ui.sys, "platform", "darwin"):
            def slide(phase, dy):
                event.phase.return_value = phase
                event.pixelDelta.return_value = QPoint(0, dy)
                ui.PetWindow.wheelEvent(w, event)
            slide(Qt.ScrollPhase.ScrollBegin, 0)
            slide(Qt.ScrollPhase.ScrollUpdate, 35)
            w.resize_pet.assert_not_called()
            slide(Qt.ScrollPhase.ScrollUpdate, 25)
            slide(Qt.ScrollPhase.ScrollMomentum, 100)
            slide(Qt.ScrollPhase.ScrollEnd, 0)
            w.resize_pet.assert_called_once_with(1.05)
            slide(Qt.ScrollPhase.ScrollBegin, -70)
            w.resize_pet.assert_called_with(.95)
