from configparser import ConfigParser
from pathlib import Path
import re
import shutil
import subprocess
import unittest


ROOT = Path(__file__).resolve().parents[1]


def read_mkosi_config(path: Path) -> ConfigParser:
    config = ConfigParser(interpolation=None, strict=False)
    with path.open(encoding="utf-8") as stream:
        config.read_file(stream)
    return config


class AthensImageContractTests(unittest.TestCase):
    def test_mkosi_image_id_stack_and_partition_labels_agree(self) -> None:
        root_config = read_mkosi_config(ROOT / "mkosi.conf")
        image_path = ROOT / "mkosi.images/os/mkosi.conf"
        image_config = read_mkosi_config(image_path)

        self.assertEqual(root_config["Output"]["ImageId"], "athens")
        self.assertEqual(image_config["Output"]["Output"], "athens_%v")
        self.assertEqual(image_config["Content"]["Packages"], "stacks/athens.bst")
        self.assertTrue((ROOT / "elements/stacks/athens.bst").is_file())

        labels = []
        for path in (ROOT / "mkosi.images/os/mkosi.repart").glob("*.conf"):
            labels.extend(re.findall(r"^Label=(.+)$", path.read_text(encoding="utf-8"), re.MULTILINE))
        self.assertTrue(labels)
        self.assertTrue(
            all(label.startswith("athens") or label == "_empty" for label in labels),
            labels,
        )
        image_filter = next(
            line for line in image_config["Content"]["KernelCommandLine"].splitlines()
            if "systemd.image_filter=" in line
        )
        self.assertIn("usr=athens_*", image_filter)
        self.assertIn("root=athens-*", image_filter)

    def test_active_image_has_no_unconfigured_upstream_update_sources(self) -> None:
        update_dir = ROOT / "mkosi.images/os/mkosi.extra/usr/lib/sysupdate.d"
        signing_key = ROOT / "mkosi.images/os/mkosi.extra/usr/lib/systemd/import-pubring.pgp"

        self.assertFalse(list(update_dir.glob("*.transfer")))
        self.assertFalse(signing_key.exists())

    def test_no_second_copy_of_a_gnome_os_library(self) -> None:
        # GNOME OS ships gnome-build-meta's builds of these. A second build
        # overwrites its files, and overlaps are fatal (run 51914117536).
        second_copy = re.compile(
            r"^\s*- (freedesktop-sdk\.bst:components/(?:fwupd|udisks)\.bst"
            r"|deps/libevolution\S*\.bst)$", re.M)
        found = [
            f"{path.relative_to(ROOT)}: {name}"
            for path in (ROOT / "elements").rglob("*.bst") if path.is_file()
            for name in second_copy.findall(path.read_text(encoding="utf-8"))
        ]
        self.assertEqual(found, [])

    def test_git_crates_use_the_alias_that_git_mirrors_gives(self) -> None:
        # cargo2 registers the `repo` of the ref but fetches the mirrored URL.
        # When the two differ, BuildStream stops with "URL was not seen at
        # configure time" (run 51136109270). `track` writes the alias itself.
        config = (ROOT / "project.conf").read_text(encoding="utf-8")
        mirrored = re.findall(r"^ {8}(https://\S+): \"\w+:\"$", config, re.MULTILINE)
        self.assertIn("https://github.com/", mirrored)
        for path in (ROOT / "elements").rglob("*.bst"):
            for repo in re.findall(r"^\s+repo: (\S+)$", path.read_text(encoding="utf-8"), re.MULTILINE):
                self.assertFalse(repo.startswith(tuple(mirrored)), f"{path.name}: {repo}")

    def test_display_settings_depends_on_pantheon_wayland(self) -> None:
        # Its src/meson.build needs pantheon-wayland-1 (run 51883859150).
        element = (ROOT / "elements/desktop/settings/settings-display.bst").read_text(encoding="utf-8")
        depends = element.split("\ndepends:\n", 1)[1]
        self.assertIn("- deps/pantheon-wayland.bst\n", depends)

    def test_dock_declares_what_its_meson_build_needs(self) -> None:
        # Its meson.build needs gnome-desktop-4, wayland-client and
        # wayland-scanner (run 51907885920).
        element = (ROOT / "elements/desktop/dock.bst").read_text(encoding="utf-8")
        depends = element.split("\ndepends:\n", 1)[1]
        self.assertIn("- gnome-build-meta.bst:core/gnome-desktop.bst\n", depends)
        self.assertIn("- freedesktop-sdk.bst:components/wayland.bst\n", depends)

    def test_bootc_oci_target_uses_athens_layer_and_gnomeos_parent(self) -> None:
        target = (ROOT / "elements/oci/athens.bst").read_text(encoding="utf-8")
        layer = (ROOT / "elements/oci/layers/athens.bst").read_text(encoding="utf-8")
        stack = (ROOT / "elements/oci/layers/athens-stack.bst").read_text(encoding="utf-8")

        self.assertIn("gnome-build-meta.bst:oci/gnomeos/image.bst", target)
        self.assertIn("oci/layers/athens.bst", target)
        self.assertIn("mode: oci", target)
        self.assertIn("'containers.bootc': '1'", target)
        # The title comes from tunaos.toml via the layer's sibling-branding.env.
        self.assertIn("'org.opencontainers.image.title': '${SIBLING_NAME}'", target)
        self.assertIn("'org.opencontainers.image.source': 'https://github.com/tuna-os/athens'", target)
        self.assertIn("'org.opencontainers.image.ref.name': 'ghcr.io/tuna-os/athens:latest'", target)
        self.assertIn("kind: compose", layer)
        self.assertIn("stacks/pantheon.bst", stack)
        self.assertIn("stacks/codecs.bst", stack)
        self.assertNotIn("stacks/athens.bst", stack)
        self.assertNotIn("stacks/base-system.bst", stack)
        self.assertIn("gnome-build-meta.bst:oci/gnomeos/stack.bst", stack)
        self.assertNotRegex(target, r"(?i)\b(?:root|mount\.usr)=dissect\b|verity")
        self.assertNotRegex(layer, r"(?i)\b(?:root|mount\.usr)=dissect\b|verity")

    def test_root_and_home_links_stay_inside_the_image_root(self) -> None:
        # bootc resolves /root inside the target root to inject the root SSH
        # key. An absolute link leaves that root, and the install fails with
        # "a path led outside of the filesystem" (run 52481679204).
        target = (ROOT / "elements/oci/athens.bst").read_text(encoding="utf-8")
        prepared = target.index("prepare-image.sh \\")
        packaged = target.index("build-oci <<EOF")
        for name, destination in (("root", "var/roothome"), ("home", "var/home")):
            links = list(re.finditer(rf"^ +ln -snfT (\S+) /layer/{name}$", target, re.MULTILINE))
            self.assertEqual([link[1] for link in links], [destination], name)
            self.assertTrue(prepared < links[0].start() < packaged, name)

    def test_bootc_oci_build_and_export_are_separate_from_mkosi_disk_output(self) -> None:
        justfile = (ROOT / "Justfile").read_text(encoding="utf-8")
        root_config = read_mkosi_config(ROOT / "mkosi.conf")
        image_config = read_mkosi_config(ROOT / "mkosi.images/os/mkosi.conf")

        self.assertIn("just bst build oci/athens.bst", justfile)
        self.assertIn("bst artifact checkout oci/athens.bst --directory buildstream-oci", justfile)
        self.assertIn("podman pull oci:buildstream-oci", justfile)
        self.assertIn("bootc container lint", justfile)
        self.assertNotIn("buildstream-oci", root_config["Output"]["OutputDirectory"])
        self.assertEqual(image_config["Output"]["Format"], "disk")
        self.assertIn("root=dissect", image_config["Content"]["KernelCommandLine"])
        self.assertIn("mount.usr=dissect", image_config["Content"]["KernelCommandLine"])

    def test_every_tracked_mkosi_input_is_read_by_the_image_build(self) -> None:
        # mkosi reads the root mkosi.* files and the subimages under
        # mkosi.images/. Configuration kept anywhere else is never built, so it
        # cannot be relied on to describe what Athens produces.
        if shutil.which("git") is None or not (ROOT / ".git").exists():
            self.skipTest("not a git checkout")

        tracked = subprocess.run(
            ["git", "ls-files", "-z"],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        ).stdout
        orphaned = [
            path
            for path in tracked.split("\0")
            if path
            and any(part.startswith("mkosi.") for part in Path(path).parts)
            and not Path(path).parts[0].startswith("mkosi.")
        ]

        self.assertEqual(orphaned, [])


if __name__ == "__main__":
    unittest.main()
