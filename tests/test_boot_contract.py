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
        self, *, dm: str = "lightdm.service", greeter: bool = True, restarts: str = "0 0", session: bool = True
    ) -> subprocess.CompletedProcess:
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
            count = Path(tmp) / "count"
            count.write_text(restarts.replace(" ", "\n") + "\n")
            systemctl = bin_dir / "systemctl"
            systemctl.write_text(
                "#!/usr/bin/env bash\n"
                'case "$*" in\n'
                f'"show -P Id display-manager.service") echo {dm} ;;\n'
                f'"show -P NRestarts lightdm.service") head -n1 {count}; sed -i 1d {count} ;;\n'
                '"is-active lightdm.service") echo active ;;\n'
                "esac\n"
            )
            systemctl.chmod(0o755)
            env = dict(
                os.environ,
                PATH=f"{bin_dir}:{os.environ['PATH']}",
                ATHENS_CONTRACT_ROOT=str(root),
                ATHENS_CONTRACT_WAIT="0",
                ATHENS_CONTRACT_SETTLE="0",
            )
            return subprocess.run(["bash", str(CONTRACT)], env=env, capture_output=True, text=True)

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
        }
        for reason, state in cases.items():
            with self.subTest(reason=reason):
                result = self.run_contract(**state)
                self.assertEqual(result.returncode, 1)
                self.assertEqual(
                    result.stdout.splitlines()[-1],
                    f"TUNAOS_DESKTOP_CONTRACT_FAIL desktop=pantheon failed={reason}",
                )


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
