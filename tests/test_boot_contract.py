from pathlib import Path
import os
import re
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
CONTRACT = ROOT / "files/boot-contract/athens-boot-contract"
ELEMENT = ROOT / "elements/desktop/boot-contract.bst"
UNIT = "athens-boot-contract.service"


class BootContractTests(unittest.TestCase):
    """The verdict that the boot gate reads must follow the state of the system."""

    def run_contract(
        self, *, dm: str = "lightdm.service", greeter: bool = True, restarts: str = "0 0", session: bool = True,
        cmdline: str = "console=ttyS0,115200n8 console=tty0 tunaos.e2e", branding: str = "", prompt: str = "",
        active: str = "active", greeter_stops: bool = False, connected: bool = True,
    ) -> subprocess.CompletedProcess:
        """Run the contract; `result.serial` is what the serial port holds.

        `prompt` is left there, unterminated, before the run and again before the
        branding replay, as a getty does at any time. With `greeter_stops` the
        greeter process goes away when the contract starts to watch it.
        """
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "root"
            (root / "proc/42").mkdir(parents=True)
            target = "/usr/bin/io.elementary.greeter" if greeter else "/usr/bin/bash"
            (root / "proc/42/exe").symlink_to(target)
            if session:
                entry = root / "usr/share/wayland-sessions/pantheon-wayland.desktop"
                entry.parent.mkdir(parents=True)
                entry.write_text("[Desktop Entry]\n")
            bin_dir = Path(tmp) / "bin"
            bin_dir.mkdir()
            lightdm_log = root / "var/log/lightdm/lightdm.log"
            lightdm_log.parent.mkdir(parents=True)
            lightdm_log.write_text("[+2.01s] DEBUG: Greeter connected version=1\n" if connected else "")
            count = Path(tmp) / "count"
            count.write_text(restarts.replace(" ", "\n") + "\n")
            stop = f"rm -f {root}/proc/42/exe" if greeter_stops else ":"
            systemctl = bin_dir / "systemctl"
            systemctl.write_text(
                "#!/usr/bin/env bash\n"
                'case "$*" in\n'
                f'"show -P Id display-manager.service") echo {dm} ;;\n'
                f'"show -P NRestarts lightdm.service") head -n1 {count}; sed -i 1d {count}; {stop} ;;\n'
                f'"is-active lightdm.service") echo {active} ;;\n'
                "esac\n"
            )
            systemctl.chmod(0o755)
            (root / "proc/cmdline").write_text(cmdline + "\n")
            (root / "dev").mkdir()
            serial = root / "dev/ttyS0"
            serial.write_text(prompt)
            log = Path(tmp) / "branding.log"
            log.write_text(branding)
            journalctl = bin_dir / "journalctl"
            journalctl.write_text(
                "#!/usr/bin/env bash\n"
                'case "$*" in\n'
                f"*'-u tunaos-sibling-branding.service'*) printf %s '{prompt}' >>{serial}; cat {log} ;;\n"
                '*) echo "lightdm journal" ;;\n'
                "esac\n"
            )
            journalctl.chmod(0o755)
            env = dict(
                os.environ,
                PATH=f"{bin_dir}:{os.environ['PATH']}",
                ATHENS_CONTRACT_ROOT=str(root),
                ATHENS_CONTRACT_WAIT="0",
                ATHENS_CONTRACT_SETTLE="0",
                ATHENS_CONTRACT_CONNECT="0",
            )
            result = subprocess.run(["bash", str(CONTRACT)], env=env, capture_output=True, text=True)
            result.serial = serial.read_text()
            return result

    def test_a_running_greeter_passes(self) -> None:
        result = self.run_contract()
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertTrue(result.stdout.splitlines()[-1].startswith("TUNAOS_DESKTOP_CONTRACT_OK "))

    def test_each_broken_state_fails(self) -> None:
        cases = {
            "display-manager": {"dm": "gdm.service"},
            "greeter": {"greeter": False},
            "restarts": {"restarts": "0 3"},
            "session": {"session": False},
            "lightdm": {"active": "inactive"},
            "slow-greeter": {"connected": False},
        }
        for reason, state in cases.items():
            with self.subTest(reason=reason):
                result = self.run_contract(**state)
                self.assertEqual(result.returncode, 1)
                self.assertEqual(
                    result.stdout.splitlines()[-1],
                    f"TUNAOS_DESKTOP_CONTRACT_FAIL desktop=pantheon failed={reason}",
                )

    def test_a_greeter_that_stops_while_watched_fails(self) -> None:
        result = self.run_contract(greeter_stops=True)
        self.assertEqual(result.returncode, 1)
        self.assertIn("FAIL: [greeter] io.elementary.greeter stopped within", result.stdout)
        self.assertEqual(
            result.stdout.splitlines()[-1], "TUNAOS_DESKTOP_CONTRACT_FAIL desktop=pantheon failed=greeter"
        )


class SerialConsoleTests(unittest.TestCase):
    """The gate reads serial.log, but /dev/console is tty0 once Plymouth quits."""

    run_contract = BootContractTests.run_contract

    def test_the_verdict_reaches_the_serial_console(self) -> None:
        result = self.run_contract()
        self.assertEqual([line for line in result.serial.splitlines() if line], result.stdout.splitlines())
        self.assertTrue(result.serial.splitlines()[-1].startswith("TUNAOS_DESKTOP_CONTRACT_OK "))

    def test_a_failure_and_its_journal_reach_the_serial_console(self) -> None:
        lines = self.run_contract(greeter=False).serial.splitlines()
        self.assertTrue(any("FAIL: [greeter]" in line for line in lines), lines)
        self.assertIn("lightdm journal", lines)
        self.assertEqual(lines[-1], "TUNAOS_DESKTOP_CONTRACT_FAIL desktop=pantheon failed=greeter")

    def test_the_branding_verdict_is_repeated_before_the_desktop_verdict(self) -> None:
        for verdict in ("OK variant=athens", "FAIL variant=athens failed=logo"):
            with self.subTest(verdict=verdict):
                log = f"  ok: [logo] x\nTUNAOS_BRANDING_{verdict}\n"
                lines = self.run_contract(branding=log).serial.splitlines()
                self.assertIn(f"TUNAOS_BRANDING_{verdict}", lines[:-1])

    def test_each_line_starts_afresh_after_a_login_prompt(self) -> None:
        # The gate matches the verdicts at the start of a line only.
        prompt = "ip-10-0-2-15 login: "
        for verdict, greeter in (("OK", True), ("FAIL", False)):
            with self.subTest(verdict=verdict):
                result = self.run_contract(greeter=greeter, prompt=prompt, branding=f"TUNAOS_BRANDING_{verdict} x\n")
                self.assertRegex(result.serial, rf"(?m)^TUNAOS_BRANDING_{verdict}( |$)")
                self.assertRegex(result.serial, rf"(?m)^TUNAOS_DESKTOP_CONTRACT_{verdict}( |$)")
                for line in result.stdout.splitlines():
                    self.assertIn(line, result.serial.splitlines())

    def test_only_serial_consoles_of_the_command_line_are_written(self) -> None:
        self.assertEqual(self.run_contract(cmdline="console=tty0 tunaos.e2e").serial, "")

    def test_the_unit_waits_for_the_branding_verdict(self) -> None:
        unit = (ROOT / "files/boot-contract" / UNIT).read_text()
        self.assertRegex(unit, r"(?m)^After=.*\btunaos-sibling-branding\.service\b")


class BootContractEnabledTests(unittest.TestCase):
    """The unit prints the verdict, so the image must enable it."""

    def element(self) -> str:
        return ELEMENT.read_text()

    def test_the_element_enables_the_unit(self) -> None:
        text = self.element()
        symlink = re.search(
            rf"ln -sf \.\./{re.escape(UNIT)}\s+\\?\s*\S*graphical\.target\.wants/{re.escape(UNIT)}", text
        )
        preset = re.search(rf"system-preset/(\d+)-[\w.-]*\.preset", text)
        self.assertTrue(symlink or preset, f"{ELEMENT.name} does not enable {UNIT}")

    def test_the_preset_enables_the_unit_before_any_disabling_preset(self) -> None:
        text = self.element()
        match = re.search(r"install -Dm644 (\S+\.preset)\s+\\?\s*\S*system-preset/(\d+)-[\w.-]*\.preset", text)
        self.assertTrue(match, f"{ELEMENT.name} installs no preset")
        source = ROOT / "files/boot-contract" / match.group(1)
        lines = [l.split() for l in source.read_text().splitlines() if l.strip() and not l.startswith("#")]
        self.assertEqual(lines[0], ["enable", UNIT])
        # gnome-build-meta's 80-gnome.preset and freedesktop-sdk's 90-default.preset
        # come after a preset below 80, and the first matching line wins.
        self.assertLess(int(match.group(2)), 80)


if __name__ == "__main__":
    unittest.main()
