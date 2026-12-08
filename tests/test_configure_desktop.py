"""El atajo propio conserva upstream y nunca reemplaza configuración ajena."""

import contextlib
import io
import importlib.machinery
import importlib.util
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile
import unittest


SCRIPT = (Path(__file__).resolve().parents[1] / "config/xappiens-os/includes.chroot"
          / "usr/lib/xappiens/configure-desktop")
LOADER = importlib.machinery.SourceFileLoader("configure_desktop", str(SCRIPT))
SPEC = importlib.util.spec_from_loader(LOADER.name, LOADER)
desktop = importlib.util.module_from_spec(SPEC)
LOADER.exec_module(desktop)


class DesktopConfigurationTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root / "upstream"
        self.source.mkdir()
        self.original = '{\n    (modifiers: [Super], key: "t"): System(Terminal),\n}\n'
        (self.source / "defaults").write_text(self.original)
        (self.source / "system_actions").write_text(
            '{\n    Terminal: "cosmic-term",\n'
            '    Screenshot: "cosmic-screenshot",\n}\n'
        )
        self.destination = self.root / "generated" / "v1"

    def test_preserves_upstream_and_copies_complete_directory(self):
        desktop.configure(self.source, self.destination)
        self.assertTrue(self.destination.is_symlink())
        self.assertEqual((self.source / "defaults").read_text(), self.original)
        self.assertIn('key: "t"', (self.destination / "defaults").read_text())
        self.assertIn(desktop.BINDING, (self.destination / "defaults").read_text())
        self.assertIn(desktop.SCREENSHOT_BINDINGS,
                      (self.destination / "defaults").read_text())
        actions = (self.destination / "system_actions").read_text()
        self.assertIn(desktop.SCREENSHOT_ACTION, actions)
        self.assertNotIn(desktop.SCREENSHOT_ACTION_UPSTREAM, actions)
        self.assertIn('Terminal: "cosmic-term"', actions)

    def test_idempotent_refresh_and_withdraw_on_unknown_format(self):
        desktop.configure(self.source, self.destination)
        previous = self.destination.resolve()
        desktop.configure(self.source, self.destination)
        self.assertEqual(self.destination.resolve(), previous)
        (self.source / "system_actions").write_text(
            '{\n    Terminal: "new-terminal",\n'
            '    Screenshot: "cosmic-screenshot",\n}\n'
        )
        desktop.configure(self.source, self.destination)
        self.assertNotEqual(self.destination.resolve(), previous)
        self.assertFalse(previous.exists())
        generation = self.destination.resolve()
        (self.source / "defaults").write_text("unexpected new format")
        with self.assertRaises(ValueError):
            desktop.configure(self.source, self.destination)
        # Sin copia caducada: COSMIC vuelve a mandar con sus atajos nuevos.
        self.assertFalse(self.destination.is_symlink() or self.destination.exists())
        self.assertFalse(generation.exists())

    def test_changed_screenshot_action_keeps_shortcuts_and_upstream_action(self):
        actions = '{\n    Screenshot: "cosmic-screenshot --new-flag",\n}\n'
        (self.source / "system_actions").write_text(actions)
        with contextlib.redirect_stderr(io.StringIO()) as err:
            desktop.configure(self.source, self.destination)
        self.assertIn("Impr Pant", err.getvalue())
        self.assertEqual((self.destination / "system_actions").read_text(), actions)
        self.assertIn("clipboard-history", (self.destination / "defaults").read_text())

    def test_preserves_foreign_configuration_and_removes_only_own_generation(self):
        self.destination.mkdir(parents=True)
        sentinel = self.destination / "custom"
        sentinel.write_text("administrator's settings")
        with self.assertRaises(ValueError):
            desktop.configure(self.source, self.destination)
        with self.assertRaises(ValueError):
            desktop.remove(self.destination)
        self.assertEqual(sentinel.read_text(), "administrator's settings")
        sentinel.unlink()
        self.destination.rmdir()
        desktop.configure(self.source, self.destination)
        generation = self.destination.resolve()
        desktop.remove(self.destination)
        self.assertFalse(self.destination.exists())
        self.assertFalse(generation.exists())
        self.assertTrue(self.source.exists())

    def test_preserves_admin_edits_inside_generated_configuration(self):
        desktop.configure(self.source, self.destination)
        (self.destination / "defaults").write_text("administrator's override")
        with self.assertRaises(ValueError):
            desktop.configure(self.source, self.destination)
        with self.assertRaises(ValueError):
            desktop.remove(self.destination)
        self.assertEqual((self.destination / "defaults").read_text(),
                         "administrator's override")

    def _profile_env(self, manager_value=""):
        # Sustituye systemctl; estas pruebas no acceden al gestor real del usuario.
        binaries = self.root / "bin"
        binaries.mkdir(exist_ok=True)
        fake_systemctl = binaries / "systemctl"
        fake_systemctl.write_text(
            '#!/bin/sh\n'
            'case "$*" in\n'
            '  "--user show-environment") [ -n "$XAPPIENS_TEST_MANAGER" ] && '
            'printf "XDG_DATA_DIRS=%s\\n" "$XAPPIENS_TEST_MANAGER"; exit 0 ;;\n'
            '  "--user import-environment XDG_DATA_DIRS") '
            'printf %s "$XDG_DATA_DIRS" > "$XAPPIENS_TEST_ENV_FILE" ;;\n'
            '  *) exit 1 ;;\n'
            'esac\n')
        fake_systemctl.chmod(0o755)
        imported = self.root / "imported-environment"
        imported.unlink(missing_ok=True)
        env = {k: v for k, v in os.environ.items()
               if k not in ("SSH_CONNECTION", "SSH_TTY", "XDG_SESSION_TYPE")}
        env.update(PATH=str(binaries) + os.pathsep + os.environ.get("PATH", ""),
                   XAPPIENS_TEST_ENV_FILE=str(imported),
                   XAPPIENS_TEST_MANAGER=manager_value)
        return env, imported

    def _source_profile(self, env):
        profile = SCRIPT.parents[3] / "etc/profile.d/xappiens-desktop.sh"
        return subprocess.run(["/bin/sh", "-c",
                               '. "$1"; . "$1"; printf %s "$XDG_DATA_DIRS"',
                               "test-profile", str(profile)],
                              env=env, text=True, capture_output=True, check=True)

    def test_profile_preserves_data_paths_and_does_not_duplicate(self):
        for value, expected in (("", "/etc/xappiens:/usr/local/share:/usr/share"),
                                ("/custom:/usr/share", "/etc/xappiens:/custom:/usr/share"),
                                ("/etc/xappiens:/custom", "/etc/xappiens:/custom")):
            with self.subTest(value=value):
                env, imported = self._profile_env()
                env["XDG_DATA_DIRS"] = value
                self.assertEqual(self._source_profile(env).stdout, expected)
                self.assertEqual(imported.read_text(), expected)

    def test_profile_never_overrides_manager_from_ssh_tty_or_when_present(self):
        cases = (({"SSH_CONNECTION": "10.0.0.1 1 10.0.0.2 22"}, ""),
                 ({"SSH_TTY": "/dev/pts/3"}, ""),
                 ({"XDG_SESSION_TYPE": "tty"}, ""),
                 ({}, "/etc/xappiens:/usr/local/share:/usr/share"))
        for extra, manager in cases:
            with self.subTest(extra=extra, manager=manager):
                env, imported = self._profile_env(manager)
                env.update(extra, XDG_DATA_DIRS="/ssh-only:/usr/share")
                self.assertEqual(self._source_profile(env).stdout,
                                 "/etc/xappiens:/ssh-only:/usr/share")
                self.assertFalse(imported.exists())

    def test_user_environment_generator_preserves_and_quotes_data_paths(self):
        generator = (SCRIPT.parents[3]
                     / "usr/lib/systemd/user-environment-generators/90-xappiens-desktop")
        for value, expected in ((None, "/etc/xappiens:/usr/local/share:/usr/share"),
                                ("", "/etc/xappiens:/usr/local/share:/usr/share"),
                                ("/custom:/usr/share", "/etc/xappiens:/custom:/usr/share"),
                                ("/etc/xappiens:/custom", "/etc/xappiens:/custom"),
                                ("/custom data/á:/usr/share", "/etc/xappiens:/custom data/á:/usr/share")):
            with self.subTest(value=value):
                env = dict(os.environ)
                if value is None:
                    env.pop("XDG_DATA_DIRS", None)
                else:
                    env["XDG_DATA_DIRS"] = value
                result = subprocess.run([sys.executable, str(generator)], env=env,
                                        text=True, capture_output=True, check=True)
                # Los generadores producen asignaciones escapadas para el gestor.
                assignment, = shlex.split(result.stdout)
                self.assertEqual(assignment, "XDG_DATA_DIRS=" + expected)


if __name__ == "__main__":
    unittest.main()
