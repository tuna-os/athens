from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
CHECK = ROOT / "scripts/check-image-access.sh"

# Everything the two image builds read from this tree. Junction content is
# not here; scripts/check-image-access.sh reads the built image for that.
IMAGE_INPUTS = (
    "mkosi.conf",
    "mkosi.conf.d/**/*",
    "mkosi.images/**/*",
    "elements/**/*.bst",
    "files/**/*",
)

# Access that is convenient on a test VM and wrong on an installed machine.
# A local test build sets its own (see "Build locally" in README.md).
FORBIDDEN = {
    "root password": re.compile(r"^\s*RootPassword\s*=|(?:hashed|plaintext)-password"),
    "password set or blanked": re.compile(
        r"\bpasswd\s+(?:-d|--delete)\b|\bchpasswd\b|\busermod\b.*\s(?:-p|--password)\b|\bsed\b.*\bshadow\b"
    ),
    "passwordless sudo": re.compile(r"\bNOPASSWD\b|!\s*authenticate\b"),
    "passwordless login group": re.compile(r"\bnopasswdlogin\b"),
    "autologin": re.compile(
        r"^\s*Autologin\s*=|autologin-user\s*=|autologin-guest\s*=\s*(?:(?i:true)|1)"
        r"|(?:Automatic|Timed)Login(?:Enable)?\s*=|--autologin\b|agetty\.autologin\b|login\.noauth\b"
        r"""|\bagetty\b.*\s["']?(?:-[8cEhiJmnNpRsUw]*a|--a[utologin]*(?=[\s="']|$))"""
    ),
}


def violations(text: str) -> list[tuple[int, str]]:
    found = []
    lines = text.splitlines()
    for number, line in enumerate(lines, start=1):
        # An agetty command may go on in the following lines.
        following = number
        while "agetty" in line and line.endswith("\\") and following < len(lines):
            if not lines[following].lstrip().startswith("#"):
                line = line[:-1] + " " + lines[following]
            following += 1
        comment = line.lstrip().startswith("#")
        # In sudoers "#" and digits is a user ID that starts a rule.
        uid_rule = re.match(r"\s*#\d", line)
        found.extend(
            (number, name)
            for name, pattern in FORBIDDEN.items()
            if (not comment or (uid_rule and name == "passwordless sudo")) and pattern.search(line)
        )
    return found


class SourceAccessInvariantTests(unittest.TestCase):
    def test_image_inputs_set_no_development_access_defaults(self) -> None:
        inputs = sorted(
            path for pattern in IMAGE_INPUTS for path in ROOT.glob(pattern) if path.is_file()
        )
        self.assertIn(ROOT / "mkosi.images/os/mkosi.conf", inputs)
        self.assertIn(ROOT / "elements/desktop/lightdm.bst", inputs)

        found = [
            f"{path.relative_to(ROOT)}:{number}: {name}"
            for path in inputs
            for number, name in violations(path.read_text(encoding="utf-8", errors="replace"))
        ]

        self.assertEqual(found, [])

    def test_each_default_is_recognised(self) -> None:
        samples = {
            "RootPassword=root": "root password",
            "RootPassword=hashed:": "root password",
            "install -m600 pw %{install-root}/usr/lib/credstore/passwd.hashed-password.root": "root password",
            "passwd -d root": "password set or blanked",
            "echo 'root:root' | chpasswd": "password set or blanked",
            "usermod -p '' athens": "password set or blanked",
            "sed -i 's/^root:[^:]*:/root::/' /etc/shadow": "password set or blanked",
            "echo '%wheel ALL=(ALL) NOPASSWD: ALL' > /etc/sudoers.d/wheel": "passwordless sudo",
            "Defaults !authenticate": "passwordless sudo",
            "#1000 ALL=(ALL) NOPASSWD: ALL": "passwordless sudo",
            "m athens nopasswdlogin": "passwordless login group",
            "Autologin=yes": "autologin",
            "autologin-user=athens": "autologin",
            "AutomaticLoginEnable=True": "autologin",
            "TimedLoginEnable=true": "autologin",
            "autologin-guest=true": "autologin",
            "ExecStart=-/sbin/agetty -aroot %I": "autologin",
            "ExecStart=-agetty --autologin root %I": "autologin",
            "autologin-guest=1": "autologin",
            "autologin-guest = TRUE": "autologin",
            "TimedLoginEnable=1": "autologin",
            "ExecStart=-/sbin/agetty -Jaroot %I": "autologin",
            "ExecStart=-/sbin/agetty -8Ja root %I": "autologin",
            "ExecStart=-/sbin/agetty '-aroot' %I": "autologin",
            "ExecStart=-/sbin/agetty --autol root %I": "autologin",
            "ExecStart=-/sbin/agetty --a=root %I": "autologin",
            "ExecStart=-/sbin/agetty \\\n  -a root %I": "autologin",
            "ExecStart=-/sbin/agetty -a root --noclear %I": "autologin",
            "echo root > %{install-root}/usr/lib/credstore/agetty.autologin": "autologin",
            "install -m600 yes %{install-root}/etc/credstore/login.noauth": "autologin",
        }
        for line, name in samples.items():
            with self.subTest(line=line):
                self.assertIn((1, name), violations(line))

        self.assertEqual(violations("# RootPassword=root\n  # NOPASSWD\nchmod 4755 /usr/bin/passwd"), [])
        self.assertEqual(violations("autologin-guest=0\nagetty -La %I\nagetty --noclear %I"), [])


@unittest.skipIf(shutil.which("sh") is None, "no POSIX shell")
class ImageAccessCheckTests(unittest.TestCase):
    def run_check(self, files: dict[str, str]) -> subprocess.CompletedProcess:
        with tempfile.TemporaryDirectory() as root:
            for name, content in files.items():
                path = Path(root, name)
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(content, encoding="utf-8")
            return subprocess.run(
                ["sh", str(CHECK), root], capture_output=True, text=True, check=False
            )

    def test_root_without_access_defaults_passes(self) -> None:
        result = self.run_check(
            {
                "etc/passwd": "root:x:0:0::/root:/bin/sh\nlightdm:*:990:990::/var/lib/lightdm:/usr/sbin/nologin\n",
                "etc/shadow": "root:!*:19000::::::\nlightdm:!:19000::::::\ndaemon:*:19000::::::\nold:!$y$j9T$salt$hash:19000::::::\n",
                "etc/group": "root:x:0:\nnopasswdlogin:x:990:\nwheel:x:10:athens\n",
                "etc/sudoers": "# %wheel ALL=(ALL) NOPASSWD: ALL\n# Defaults !authenticate\n%wheel ALL=(ALL) ALL\n",
                "etc/lightdm/lightdm.conf": "[Seat:*]\n#autologin-user=\nautologin-user=\nautologin-guest=false\n",
                "etc/lightdm/lightdm.conf.d/0.conf": "[Seat:*]\nautologin-guest=0\n",
                "usr/etc/gdm/custom.conf": "[daemon]\nAutomaticLoginEnable=0\nTimedLoginEnable=0\n",
                # -L takes an optional value, so "a" here is its value.
                "etc/systemd/system/serial-getty@.service": "[Service]\nExecStart=-/sbin/agetty -La --noclear \\\n  --keep-baud %I\n",
                "etc/gdm/custom.conf": "[daemon]\nAutomaticLoginEnable=False\nTimedLoginEnable=False\n",
                "usr/lib/systemd/system/getty@.service": "[Service]\nExecStart=-/sbin/agetty -o '-- \\\\u' --noreset --noclear - ${TERM}\n",
                "usr/lib/systemd/system/autovt@.service": "[Service]\nExecStart=-/sbin/agetty --noclear - ${TERM}\n",
                "usr/lib/systemd/system/kmsconvt@.service": "[Service]\nExecStart=/usr/bin/kmscon --vt=%I --login -- /sbin/agetty --noclear -- -\n",
                "usr/lib/credstore/firstboot.locale": "C.UTF-8\n",
            }
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")

    def test_each_access_default_fails(self) -> None:
        cases = {
            "etc/shadow": ("root::19000::::::\n", "'root' has an empty password"),
            "usr/etc/shadow": ("athens::19000::::::", "'athens' has an empty password"),
            "etc/passwd": ("athens::1000:1000::/home/athens:/bin/sh\n", "'athens' has an empty password"),
            "usr/share/factory/etc/shadow": (
                "daemon:*:19000::::::\nroot:$y$j9T$salt$hash:19000::::::\n",
                "'root' has a password stored in the image",
            ),
            "usr/etc/passwd": ("athens:abJnggxhB/yWI:1000:1000::/home/athens:/bin/sh\n", "'athens' has a password stored in the image"),
            "etc/group": ("nopasswdlogin:x:990:athens\n", "nopasswdlogin has members"),
            "etc/sudoers.d/wheel": ("%wheel ALL=(ALL) NOPASSWD: ALL\n", "NOPASSWD rule"),
            "usr/share/factory/etc/sudoers": ("athens ALL=(ALL) NOPASSWD: ALL\n", "NOPASSWD rule"),
            "usr/etc/sudoers.d/dev": ("Defaults:athens !authenticate\n", "sudo authentication turned off"),
            "etc/lightdm/lightdm.conf.d/50-live.conf": (
                "[Seat:*]\nautologin-user=athens\n",
                "display manager autologin",
            ),
            "usr/share/lightdm/lightdm.conf.d/50-live.conf": (
                "[Seat:*]\nautologin-user = athens\n",
                "display manager autologin",
            ),
            "etc/xdg/lightdm/lightdm.conf.d/50-live.conf": (
                "[Seat:*]\nautologin-user=athens\n",
                "display manager autologin",
            ),
            "etc/gdm/custom.conf": (
                "[daemon]\nAutomaticLoginEnable=True\n",
                "display manager autologin",
            ),
            "usr/lib/systemd/system/getty@tty1.service.d/autologin.conf": (
                "[Service]\nExecStart=\nExecStart=-agetty --autologin root %I\n",
                "console autologin",
            ),
            "etc/systemd/system/getty@tty1.service.d/override.conf": (
                "[Service]\nExecStart=\nExecStart=-/sbin/agetty -a root --noclear %I\n",
                "console autologin",
            ),
            "etc/systemd/system/getty@tty1.service": (
                "[Service]\nExecStart=-/sbin/agetty --autologin root --noclear %I\n",
                "console autologin",
            ),
            "usr/lib/credstore/passwd.hashed-password.root": (
                "$y$j9T$salt$hash\n",
                "root password stored in the image",
            ),
            "etc/sudoers.d/uid": ("#1000 ALL=(ALL) NOPASSWD: ALL\n", "NOPASSWD rule"),
            "usr/etc/gdm/custom.conf": (
                "[daemon]\nTimedLoginEnable=true\nTimedLogin=athens\nTimedLoginDelay=1\n",
                "display manager autologin",
            ),
            "etc/lightdm/lightdm.conf": (
                "[Seat:*]\nautologin-guest=true\n",
                "display manager autologin",
            ),
            "etc/systemd/system/getty@tty1.service.d/a.conf": (
                "[Service]\nExecStart=\nExecStart=-/sbin/agetty -aroot %I\n",
                "console autologin",
            ),
            "usr/share/lightdm/lightdm.conf.d/guest.conf": (
                "[Seat:*]\nautologin-guest=1\n",
                "display manager autologin",
            ),
            "usr/share/factory/etc/lightdm/lightdm.conf": (
                "[Seat:*]\nautologin-guest=TRUE\n",
                "display manager autologin",
            ),
            "usr/share/factory/etc/gdm/custom.conf": (
                "[daemon]\nTimedLoginEnable=1\n",
                "display manager autologin",
            ),
        }
        cases = list(cases.items())
        # Other spellings of the same settings, each alone in its root.
        cases += [
            ("etc/gdm/custom.conf", (f"[daemon]\n{line}\n", "display manager autologin"))
            for line in ("TimedLoginEnable=TRUE", "AutomaticLoginEnable=1")
        ]
        cases += [
            (
                "etc/systemd/system/getty@tty1.service.d/a.conf",
                (f"[Service]\nExecStart=\nExecStart=-/sbin/agetty {arguments} %I\n", "console autologin"),
            )
            for arguments in (
                "-Jaroot",
                "-8Ja root",
                "'-aroot'",
                '"--autologin" root',
                "--autol root",
                "--a=root",
                "\\\n  -a root",
                "--noclear \\\n# comment\n  -a root",
            )
        ]
        # logind starts a console through autovt@, and kmscon runs its own unit.
        cases += [
            (name, ("[Service]\nExecStart=\nExecStart=-/sbin/agetty --autologin root %I\n", "console autologin"))
            for name in (
                "etc/systemd/system/autovt@.service.d/autologin.conf",
                "etc/systemd/system/autovt@.service",
                "usr/lib/systemd/system/kmsconvt@.service.d/autologin.conf",
                "usr/lib/systemd/system/kmsconvt@.service",
            )
        ]
        # The getty units import these credentials, also under a per-terminal name.
        cases += [
            (f"{store}/{name}", (content, "console autologin"))
            for store in ("usr/lib/credstore", "etc/credstore")
            for name, content in (
                ("agetty.autologin", "root"),
                ("login.noauth", "yes"),
                ("tty.virtual.tty1.agetty.autologin", "root"),
                ("tty.serial.ttyS0.login.noauth", "yes"),
            )
        ]
        for name, (content, message) in cases:
            with self.subTest(file=name):
                result = self.run_check({name: content})

                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertIn(f"/{name}", result.stderr)
                self.assertIn(message, result.stderr)

    def test_oci_lint_recipe_runs_the_check_on_the_image(self) -> None:
        recipe = (ROOT / "Justfile").read_text(encoding="utf-8").split("\nlint-oci:\n", 1)[1]
        recipe = recipe.split("\n\n", 1)[0]

        self.assertIn("ghcr.io/tuna-os/athens:latest", recipe)
        self.assertIn("< scripts/check-image-access.sh", recipe)


if __name__ == "__main__":
    unittest.main()
