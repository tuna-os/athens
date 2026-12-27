from pathlib import Path
import json
import os
import subprocess
import tempfile
import textwrap
import unittest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "cas-restore-stream.sh"
REF = "ghcr.io/x/y:z"

# A stand-in for cas_transport.py from tuna-os/bst-ci. It records each call in
# calls.jsonl next to itself and exits with the status the test chose.
STUB = textwrap.dedent(
    """\
    import json, os, sys
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "calls.jsonl"), "a", encoding="utf-8") as log:
        log.write(json.dumps(sys.argv[1:]) + "\\n")
    sys.exit(int(os.environ["STUB_" + sys.argv[1].upper()]))
    """
)


class CasRestoreStreamTests(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name) / "home"
        self.home.mkdir()
        self.stub = Path(tmp.name) / "stub.py"
        self.stub.write_text(STUB, encoding="utf-8")
        self.calls_file = Path(tmp.name) / "calls.jsonl"

    def run_script(
        self, *args: str, exists: int = 0, restore: int = 0
    ) -> subprocess.CompletedProcess[str]:
        env = {
            "PATH": os.environ["PATH"],
            "HOME": str(self.home),
            "CAS_TRANSPORT": str(self.stub),
            "STUB_EXISTS": str(exists),
            "STUB_RESTORE": str(restore),
        }
        return subprocess.run(
            ["bash", str(SCRIPT), *args],
            env=env,
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )

    def calls(self) -> list[list[str]]:
        if not self.calls_file.exists():
            return []
        return [json.loads(line) for line in self.calls_file.read_text(encoding="utf-8").splitlines()]

    def test_missing_manifest_exits_1_and_never_restores(self) -> None:
        result = self.run_script(REF, exists=3)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn(f"no manifest for {REF}", result.stderr)
        self.assertEqual(self.calls(), [["exists", REF]])

    def test_restore_gets_the_ref_and_the_default_cache_dir(self) -> None:
        result = self.run_script(REF)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            self.calls(),
            [["exists", REF], ["restore", REF, str(self.home / ".cache" / "buildstream")]],
        )

    def test_restore_gets_an_explicit_cache_dir(self) -> None:
        cache = str(self.home / "other-cache")
        result = self.run_script(REF, cache)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.calls(), [["exists", REF], ["restore", REF, cache]])

    def test_failed_restore_is_not_the_missing_manifest_status(self) -> None:
        result = self.run_script(REF, restore=3)
        self.assertEqual(result.returncode, 3, result.stderr)
        self.assertNotEqual(result.returncode, 1)
        self.assertNotIn("no manifest", result.stderr)
        self.assertEqual([call[0] for call in self.calls()], ["exists", "restore"])

    def test_no_argument_is_a_usage_error(self) -> None:
        result = self.run_script()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("usage:", result.stderr)
        self.assertEqual(self.calls(), [])


if __name__ == "__main__":
    unittest.main()
