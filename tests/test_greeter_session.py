from configparser import ConfigParser
from pathlib import Path
import os
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
FILES = ROOT / "files/lightdm"
WRAPPER = FILES / "greeter-session"
ELEMENT = (ROOT / "elements/desktop/lightdm.bst").read_text()


class GreeterSessionTests(unittest.TestCase):
    """The greeter needs graphical-session.target, or D-Bus activation hangs."""

    def run_wrapper(self, status: int) -> tuple[list[str], subprocess.CompletedProcess]:
        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp) / "log"
            systemctl = Path(tmp) / "systemctl"
            systemctl.write_text(f'#!/bin/sh\necho "$*" >>{log}\nexit {status}\n')
            systemctl.chmod(0o755)
            env = dict(os.environ, PATH=f"{tmp}:{os.environ['PATH']}")
            result = subprocess.run(
                ["bash", str(WRAPPER), "sh", "-c", f'echo "greeter $1" >>{log}; exit 3', "sh", "a b"],
                env=env, capture_output=True, text=True,
            )
            return log.read_text().splitlines(), result

    def test_the_target_starts_before_the_greeter(self) -> None:
        lines, result = self.run_wrapper(0)
        self.assertEqual(lines, ["--user start greeter-session.target", "greeter a b"])
        self.assertEqual(result.returncode, 3)

    def test_the_greeter_runs_when_the_target_fails(self) -> None:
        lines, result = self.run_wrapper(1)
        self.assertEqual(lines[-1], "greeter a b")
        self.assertEqual(result.returncode, 3)

    def test_lightdm_uses_the_installed_wrapper(self) -> None:
        config = ConfigParser()
        config.read(FILES / "50-athens-greeter.conf")
        self.assertEqual(config["Seat:*"]["greeter-wrapper"], "/usr/libexec/athens/greeter-session")
        self.assertIn("%{libexecdir}/athens/greeter-session", ELEMENT)
        self.assertIn("lightdm.conf.d/50-athens-greeter.conf", ELEMENT)

    def test_the_target_is_not_enabled_for_every_user(self) -> None:
        unit = (FILES / "greeter-session.target").read_text()
        self.assertNotIn("[Install]", unit)
        self.assertIn("BindsTo=graphical-session.target", unit)
