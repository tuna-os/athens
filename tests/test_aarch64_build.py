from pathlib import Path
import unittest

import yaml


ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = yaml.safe_load(
    (ROOT / ".github/workflows/build-multirunner.yml").read_text(encoding="utf-8")
)


class Aarch64BuildTests(unittest.TestCase):
    def test_an_aarch64_run_publishes_nothing(self) -> None:
        # Every job after build_final needs the staged digest, so these two
        # steps are the whole way out of the runner.
        steps = {s.get("name"): s for s in WORKFLOW["jobs"]["build_final"]["steps"]}
        for name in ("Login to GHCR (podman)", "Stage the unsigned image"):
            self.assertIn("inputs.arch != 'aarch64'", steps[name]["if"], name)

    def test_the_plan_and_the_final_job_use_the_same_architecture(self) -> None:
        jobs = WORKFLOW["jobs"]
        self.assertEqual(jobs["multirunner"]["with"]["arch"], "${{ inputs.arch || 'x86_64' }}")
        self.assertIn("'ubuntu-26.04-arm'", jobs["build_final"]["runs-on"])

    def test_no_element_hardcodes_the_x86_64_library_directory(self) -> None:
        for element in (ROOT / "elements").rglob("*.bst"):
            self.assertNotIn(
                "x86_64-linux-gnu", element.read_text(encoding="utf-8"), element.name
            )


if __name__ == "__main__":
    unittest.main()
