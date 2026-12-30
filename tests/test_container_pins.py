from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]


class ContainerPinTests(unittest.TestCase):
    def test_local_build_container_is_pinned_by_digest(self) -> None:
        # `just bst` runs this container privileged, with the source tree
        # mounted read-write. A tag is a name the registry can point somewhere
        # else; a digest names the content.
        justfile = (ROOT / "Justfile").read_text(encoding="utf-8")
        default = re.search(
            r'^export bst2_image := env\("BST2_IMAGE", "([^"]+)"\)$', justfile, re.MULTILINE
        )

        self.assertIsNotNone(default)
        self.assertRegex(default.group(1), r"/bst2@sha256:[0-9a-f]{64}$")

    def test_every_bst2_reference_names_the_same_digest(self) -> None:
        # The graph check, the estimate, source tracking and the build must run
        # one BuildStream. A new reference belongs in this table.
        expected = {
            "Justfile": 1,
            ".github/workflows/build-multirunner.yml": 2,
            ".github/workflows/estimate-build.yml": 1,
            ".github/workflows/test.yml": 1,
            ".github/workflows/track-bst-sources.yml": 1,
        }
        counts: dict[str, int] = {}
        pins: list[tuple[str, str]] = []
        for path in [ROOT / "Justfile", *sorted((ROOT / ".github/workflows").glob("*.yml"))]:
            name = path.relative_to(ROOT).as_posix()
            for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                for suffix in re.findall(r"""/bst2(?![\w-])([^\s"']*)""", line):
                    source = f"{name}:{number}"
                    self.assertRegex(suffix, r"^@sha256:[0-9a-f]{64}$", f"{source} has no digest")
                    counts[name] = counts.get(name, 0) + 1
                    pins.append((source, suffix.removeprefix("@")))

        self.assertEqual(counts, expected)
        self.assertEqual(
            len({digest for _, digest in pins}),
            1,
            "bst2 digests differ:\n" + "\n".join(f"{source}  {digest}" for source, digest in pins),
        )


if __name__ == "__main__":
    unittest.main()
