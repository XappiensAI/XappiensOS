"""El wrapper de captura reintenta tras reiniciar el portal COSMIC."""

import importlib.machinery
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest import mock


ROOT = Path(__file__).resolve().parents[1] / "config/xappiens-os/includes.chroot/usr/lib/xappiens"


def load(name, filename):
    path = ROOT / filename
    loader = importlib.machinery.SourceFileLoader(name, str(path))
    module = importlib.util.module_from_spec(
        importlib.util.spec_from_loader(loader.name, loader)
    )
    loader.exec_module(module)
    return module


screenshot = load("xappiens_screenshot", "screenshot")
desktop = load("configure_desktop", "configure-desktop")


class ScreenshotWrapperTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.home = Path(self.temp.name)
        self.pictures = self.home / "Imágenes"
        self.pictures.mkdir()

    def test_pictures_dir_uses_imagenes_and_creates_screenshots(self):
        with mock.patch.object(screenshot.Path, "home", return_value=self.home):
            with mock.patch.object(screenshot.subprocess, "run") as run:
                run.return_value = mock.Mock(returncode=1, stdout="")
                target = screenshot.pictures_dir()
        self.assertEqual(target, self.pictures / "Screenshots")
        self.assertTrue(target.is_dir())

    def test_capture_retries_after_portal_restart(self):
        calls = []

        def fake_run(interactive, save_dir):
            calls.append((interactive, str(save_dir)))
            return 1 if len(calls) == 1 else 0

        with mock.patch.object(screenshot, "pictures_dir",
                               return_value=self.pictures / "Screenshots"), \
             mock.patch.object(screenshot, "portal_cosmic_running", return_value=True), \
             mock.patch.object(screenshot, "restart_portal_cosmic") as restart, \
             mock.patch.object(screenshot, "run_cosmic_screenshot", side_effect=fake_run):
            code = screenshot.capture(interactive=False)
        self.assertEqual(code, 0)
        self.assertEqual(len(calls), 2)
        restart.assert_called_once()

    def test_patch_system_actions_replaces_upstream_command(self):
        text = '{\n    Screenshot: "cosmic-screenshot",\n}\n'
        self.assertEqual(
            desktop.patch_system_actions(text),
            '{\n    Screenshot: "/usr/lib/xappiens/screenshot",\n}\n',
        )


if __name__ == "__main__":
    unittest.main()
