"""Lógica sin pantalla del recorte de área (Super + Mayús + S)."""

import importlib.machinery
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest import mock


ROOT = Path(__file__).resolve().parents[1] / "config/xappiens-os/includes.chroot/usr/lib/xappiens"


def load(name, filename):
    loader = importlib.machinery.SourceFileLoader(name, str(ROOT / filename))
    module = importlib.util.module_from_spec(
        importlib.util.spec_from_loader(loader.name, loader)
    )
    loader.exec_module(module)
    return module


try:
    snip = load("xappiens_snip_area", "snip-area")
except (ImportError, ValueError) as error:  # sin PyGObject/GTK 3
    snip = None
    SKIP = str(error)
else:
    SKIP = ""
screenshot = load("xappiens_screenshot_restart", "screenshot")


@unittest.skipIf(snip is None, SKIP)
class SnipAreaTest(unittest.TestCase):
    def test_single_monitor_shows_whole_capture(self):
        # Pantalla 2560x1600 lógica a escala 1.5: captura de 3840x2400.
        self.assertEqual(
            snip.monitor_regions([(0, 0, 2560, 1600)], 3840, 2400),
            [(0, 0.0, 0.0, 3840.0, 2400.0)],
        )

    def test_two_monitors_split_capture_by_logical_layout(self):
        regions = snip.monitor_regions(
            [(0, 0, 1920, 1080), (1920, 0, 1280, 1080)], 6400, 2160
        )
        self.assertEqual(regions, [
            (0, 0.0, 0.0, 3840.0, 2160.0),
            (1, 3840.0, 0.0, 2560.0, 2160.0),
        ])

    def test_inconsistent_aspect_falls_back_to_one_window(self):
        regions = snip.monitor_regions(
            [(0, 0, 1920, 1080), (1920, 0, 1920, 1080)], 1920, 1080, fallback=1
        )
        self.assertEqual(regions, [(1, 0.0, 0.0, 1920.0, 1080.0)])

    def test_normalize_orders_and_clamps_to_monitor(self):
        bounds = (100.0, 0.0, 200.0, 100.0)
        self.assertEqual(snip.normalize((250, 80), (50, 10), bounds), (100, 10, 150, 70))
        self.assertIsNone(snip.normalize((120, 10), (121, 50), bounds))
        self.assertIsNone(snip.normalize(None, (1, 1), bounds))

    def test_request_path_follows_portal_convention(self):
        self.assertEqual(
            snip.request_path(":1.234", "tok"),
            "/org/freedesktop/portal/desktop/request/1_234/tok",
        )

    def test_uri_to_path_decodes_and_rejects_remote(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "captura con espacio.png"
            path.write_bytes(b"x")
            self.assertEqual(snip.uri_to_path(path.as_uri()), path)
        with self.assertRaises(RuntimeError):
            snip.uri_to_path("https://example.invalid/a.png")

    def test_only_temporary_portal_files_are_deleted(self):
        with tempfile.TemporaryDirectory() as temp:
            temp = Path(temp)
            portal = temp / "tmp"
            pictures = temp / "Imágenes"
            portal.mkdir()
            pictures.mkdir()
            transient = portal / "screenshot-a.png"
            kept = pictures / "Screenshot_b.png"
            transient.write_bytes(b"x")
            kept.write_bytes(b"x")
            with mock.patch.object(snip.tempfile, "gettempdir", return_value=str(portal)):
                snip.discard_portal_file(transient)
                snip.discard_portal_file(kept)
            self.assertFalse(transient.exists())
            self.assertTrue(kept.exists())

    def test_missing_gi_cairo_is_reported_before_any_window(self):
        with mock.patch.object(snip.gi, "require_foreign", side_effect=ImportError("x")), \
             mock.patch.object(snip, "notify") as notify, \
             mock.patch.object(snip, "portal_screenshot") as portal:
            self.assertEqual(snip.main([]), 1)
        portal.assert_not_called()
        self.assertIn("python3-gi-cairo", notify.call_args.args[1])


class PortalRestartTest(unittest.TestCase):
    def test_restart_uses_systemd_unit_without_killing_by_hand(self):
        with mock.patch.object(screenshot.subprocess, "run") as run, \
             mock.patch.object(screenshot.subprocess, "Popen") as popen, \
             mock.patch.object(screenshot.time, "sleep"):
            run.return_value = mock.Mock(returncode=0)
            screenshot.restart_portal_cosmic()
        self.assertEqual(run.call_count, 1)
        self.assertEqual(run.call_args.args[0][:3], ["systemctl", "--user", "restart"])
        popen.assert_not_called()

    def test_restart_falls_back_when_unit_is_unavailable(self):
        with mock.patch.object(screenshot.subprocess, "run") as run, \
             mock.patch.object(screenshot.subprocess, "Popen") as popen, \
             mock.patch.object(screenshot.time, "sleep"), \
             mock.patch.object(screenshot.Path, "is_file", return_value=True):
            run.return_value = mock.Mock(returncode=5)
            screenshot.restart_portal_cosmic()
        self.assertEqual(run.call_args_list[1].args[0][0], "pkill")
        popen.assert_called_once()


if __name__ == "__main__":
    unittest.main()
