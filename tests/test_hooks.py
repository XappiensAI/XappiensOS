"""Los hooks de la ISO y los scripts del paquete sólo citan lo que existe.

Un hook que hace chmod o ejecuta un fichero ausente del overlay tumba la
construcción de la ISO en la etapa chroot, tras horas de debootstrap.
"""

from pathlib import Path
import re
import shutil
import subprocess
import unittest


REPO = Path(__file__).resolve().parents[1]
CONF = REPO / "config/xappiens-os"
OVERLAY = CONF / "includes.chroot"
HOOKS = sorted((CONF / "hooks").glob("*/*.sh"))
MAINTAINER = sorted(p for name in ("preinst", "postinst", "prerm", "postrm")
                    for p in (REPO / "packaging").glob(f"*/{name}"))
# Los scripts que usan el overlay son los de xappiens-default-settings.
SETTINGS = [p for p in MAINTAINER if p.parent.name == "xappiens-default-settings"]

# Rutas del overlay que deben existir; /etc/xappiens se genera al instalar.
OWN_PATH = re.compile(r"/usr/(?:lib|share)/(?:xappiens|systemd)/[\w./@-]+")
UNIT = re.compile(r"systemctl\s+(?:enable|disable|is-enabled)\b[^\n]*?([\w@-]+\.service)")


def text(path):
    return "\n".join(line for line in path.read_text(encoding="utf-8").splitlines()
                     if not line.lstrip().startswith("#"))


class HookReferencesTest(unittest.TestCase):
    def test_scripts_exist(self):
        self.assertTrue(HOOKS)
        self.assertEqual(len(SETTINGS), 4)

    def test_cited_overlay_paths_exist(self):
        for script in HOOKS + SETTINGS:
            for path in OWN_PATH.findall(text(script)):
                path = path.rstrip(".")
                with self.subTest(script=script.name, path=path):
                    self.assertTrue((OVERLAY / path.lstrip("/")).exists(),
                                    f"{script.relative_to(REPO)} cita {path}, que no está en el overlay")

    def test_enabled_units_are_shipped(self):
        units = {p.name for p in OVERLAY.glob("usr/lib/systemd/*/*.service")}
        for script in HOOKS + SETTINGS:
            for unit in UNIT.findall(text(script)):
                with self.subTest(script=script.name, unit=unit):
                    self.assertIn(unit, units)

    def test_hooks_parse_with_bash(self):
        for script in HOOKS:
            with self.subTest(script=script.name):
                subprocess.run(["bash", "-n", str(script)], check=True)

    @unittest.skipUnless(shutil.which("dash"), "dash no está instalado")
    def test_maintainer_scripts_parse_with_dash(self):
        # dpkg los ejecuta con /bin/sh, que en Ubuntu es dash.
        for script in MAINTAINER:
            with self.subTest(script=str(script.relative_to(REPO))):
                self.assertTrue(script.read_text().startswith("#!/bin/sh"))
                subprocess.run(["dash", "-n", str(script)], check=True)


if __name__ == "__main__":
    unittest.main()
