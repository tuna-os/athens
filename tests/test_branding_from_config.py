"""Athens takes its brand from tunaos.toml only.

scripts/render-branding.sh renders files/branding/generated/ with tunaOS's
renderer at the commit branding/tunaos.pin names. These tests hold the
checked-in output to that commit, keep brand literals out of the rest of the
repository, and check that both image paths install the generated files.
"""
from pathlib import Path
import os
import re
import shutil
import subprocess
import tempfile
import unittest

import yaml


ROOT = Path(__file__).resolve().parents[1]
GENERATED = ROOT / "files/branding/generated"


def branding_env() -> dict:
    out = subprocess.run(
        ["bash", "-c", f'set -a; . "{GENERATED}/branding.env"; env -0'],
        check=True, capture_output=True, text=True,
    ).stdout
    return dict(item.split("=", 1) for item in out.split("\0") if "=" in item)


class BrandingFromConfigTests(unittest.TestCase):
    def test_no_hand_written_branding(self) -> None:
        result = subprocess.run(["bash", str(ROOT / "scripts/check-branding-hardcodes.sh")],
                                check=False, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_the_hardcode_check_catches_a_literal(self) -> None:
        if shutil.which("git") is None or not (ROOT / ".git").exists():
            self.skipTest("not a git checkout")
        with tempfile.TemporaryDirectory() as tmp:
            clone = Path(tmp) / "repo"
            subprocess.run(["git", "clone", "-q", "--no-hardlinks", str(ROOT), str(clone)], check=True)
            for rel in ("scripts/check-branding-hardcodes.sh", "files/branding/generated/branding.env"):
                (clone / rel).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy(ROOT / rel, clone / rel)
            (clone / "elements/branding/hand-written.bst").write_text(
                f"# accent {branding_env()['SIBLING_ACCENT']}\n")
            subprocess.run(["git", "-C", str(clone), "add", "-A"], check=True)
            result = subprocess.run(["bash", str(clone / "scripts/check-branding-hardcodes.sh")],
                                    check=False, capture_output=True, text=True)
        self.assertEqual(result.returncode, 1)
        self.assertIn("elements/branding/hand-written.bst", result.stdout)

    @unittest.skipIf(os.environ.get("ATHENS_OFFLINE") == "1", "fetches the pinned tunaOS commit")
    def test_generated_branding_matches_the_pinned_config(self) -> None:
        result = subprocess.run(["bash", str(ROOT / "scripts/render-branding.sh"), "--check"],
                                check=False, capture_output=True, text=True, timeout=600)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_the_pin_is_renovate_tracked(self) -> None:
        pin = (ROOT / "branding/tunaos.pin").read_text(encoding="utf-8")
        self.assertRegex(pin, re.compile(r"^TUNAOS_COMMIT=[0-9a-f]{40}$", re.M))
        self.assertIn("# renovate: datasource=git-refs", pin)
        self.assertIn("branding/tunaos\\\\.pin", (ROOT / "renovate.json").read_text(encoding="utf-8"))

    def test_both_image_paths_install_the_generated_files(self) -> None:
        branding = (ROOT / "elements/branding/athens.bst").read_text(encoding="utf-8")
        self.assertIn("path: files/branding/generated/rootfs", branding)
        self.assertIn("path: files/branding/generated/os-release",
                      (ROOT / "elements/os-release.bst").read_text(encoding="utf-8"))
        # The disk image: branding last in the Athens stack.
        athens = (ROOT / "elements/stacks/athens.bst").read_text(encoding="utf-8")
        self.assertTrue(athens.rstrip().endswith("- branding/athens.bst"))
        # The OCI layer: after the GNOME OS stack, so these files replace GNOME OS's.
        stack = (ROOT / "elements/oci/layers/athens-stack.bst").read_text(encoding="utf-8")
        gnomeos = stack.index("gnome-build-meta.bst:oci/gnomeos/stack.bst")
        self.assertGreater(stack.index("- os-release.bst"), gnomeos)
        self.assertGreater(stack.index("- branding/athens.bst"), gnomeos)
        env = branding_env()
        self.assertTrue((GENERATED / "rootfs/usr/share" / env["TUNAOS_PROJECT_ID"] / "sibling-branding.env").is_file())

    def test_branding_replaces_only_the_gnome_os_files_it_names(self) -> None:
        # Overlaps are fatal. Each element whose files Athens replaces must be
        # a runtime dependency, so that it is staged first, and each replaced
        # file must be named in the whitelist (run 51914117536).
        gbm = "gnome-build-meta.bst:"
        for name, parents, replaced in (
            ("branding/athens.bst",
             ["gnomeos-deps/plymouth-gnome-theme.bst", "core-deps/plymouth.bst",
              "oci/integration/os-release.bst"],
             ["%{datadir}/plymouth/plymouthd.defaults", "%{sysconfdir}/issue"]),
            ("os-release.bst", ["oci/integration/os-release.bst"],
             ["%{sysconfdir}/os-release", "%{indep-libdir}/os-release"]),
            ("desktop/settings/settings-defaults.bst", ["gnomeos-deps/flathub-config.bst"],
             ["/usr/share/cups/data/default-testpage.pdf",
              "%{datadir}/flatpak/remotes.d/flathub.flatpakrepo"]),
        ):
            with self.subTest(element=name):
                element = yaml.safe_load((ROOT / "elements" / name).read_text(encoding="utf-8"))
                for parent in parents:
                    self.assertIn(gbm + parent, element.get("depends", []))
                self.assertEqual(element["public"]["bst"].get("overlap-whitelist"), replaced)


if __name__ == "__main__":
    unittest.main()
