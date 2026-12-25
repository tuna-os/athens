"""CI and the README install what the contract tests import, before they run."""

from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
INSTALL = "-r tests/requirements.txt"
RUN = "python3 -m unittest discover -s tests"


class TestRequirementsTests(unittest.TestCase):
    def test_requirements_are_pinned(self) -> None:
        lines = (ROOT / "tests/requirements.txt").read_text(encoding="utf-8").splitlines()
        pins = [line for line in lines if line and not line.startswith("#")]
        self.assertTrue(pins)
        for pin in pins:
            self.assertRegex(pin, r"^[A-Za-z0-9_.-]+==[0-9][0-9.]*$")

    def test_install_comes_before_the_tests(self) -> None:
        for path in (".github/workflows/test.yml", "README.md"):
            text = (ROOT / path).read_text(encoding="utf-8")
            self.assertIn(INSTALL, text, path)
            self.assertLess(text.index(INSTALL), text.index(RUN), path)


if __name__ == "__main__":
    unittest.main()
