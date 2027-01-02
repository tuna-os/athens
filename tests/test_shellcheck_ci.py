from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
COMMAND = "shellcheck -x -S warning scripts/*.sh"


class ShellcheckCiTests(unittest.TestCase):
    def test_checks_job_lints_the_shell_scripts(self) -> None:
        workflow = (ROOT / ".github/workflows/test.yml").read_text(encoding="utf-8")
        checks = re.search(r"^  checks:\n(.*?)(?=^  \S)", workflow, re.MULTILINE | re.DOTALL)
        self.assertIsNotNone(checks, "no checks job in test.yml")
        self.assertRegex(
            checks.group(1),
            re.compile(r"^\s+run:\s+" + re.escape(COMMAND) + r"\s*$", re.MULTILINE),
            "the checks job does not run: " + COMMAND,
        )


if __name__ == "__main__":
    unittest.main()
