from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]


class BstCiPinTests(unittest.TestCase):
    def test_every_bst_ci_reference_names_the_same_commit(self) -> None:
        pins: dict[str, str] = {}
        for workflow in sorted((ROOT / ".github/workflows").glob("*.yml")):
            refs = re.findall(
                r"^\s*(?:-\s+)?uses:\s*tuna-os/bst-ci/[^@\s]+@(\S+)",
                workflow.read_text(encoding="utf-8"),
                re.MULTILINE,
            )
            for number, ref in enumerate(refs, 1):
                pins[f"{workflow.name} #{number}"] = ref
        self.assertTrue(pins, "no workflow uses tuna-os/bst-ci")

        for name, pattern in (
            ("Justfile", r'^bst_ci_commit := "([^"]+)"$'),
            ("scripts/cas-restore-stream.sh", r"^BST_CI_COMMIT=(\S+)$"),
        ):
            found = re.search(pattern, (ROOT / name).read_text(encoding="utf-8"), re.MULTILINE)
            self.assertIsNotNone(found, f"no bst-ci commit in {name}")
            pins[name] = found.group(1)

        for source, ref in pins.items():
            self.assertRegex(ref, r"^[0-9a-f]{40}$", source)
        self.assertEqual(
            len(set(pins.values())),
            1,
            "bst-ci commits differ:\n" + "\n".join(f"{ref}  {source}" for source, ref in pins.items()),
        )


if __name__ == "__main__":
    unittest.main()
