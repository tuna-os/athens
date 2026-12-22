"""Only one job may read the Secure Boot key, and it runs no code of this repo.

GitHub gives an environment secret only to a job that names the environment,
and `secure-boot-signing` admits only `bst`. A runner gives the secrets of a
job to every process of that job, so the job must stay short.
"""

from pathlib import Path
import re
import unittest

import yaml


ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = ROOT / ".github/workflows"
ENVIRONMENT = "secure-boot-signing"
KEY_JOB = ("build-multirunner.yml", "secure_boot_sign")
# GitHub ignores the case of a secret name.
READ = re.compile(r"secrets\.TUNAOS_SB_|toJSON\(\s*secrets\s*\)|secrets\s*\[", re.IGNORECASE)
KEY_JOB_STEPS = [
    "Check the signing secrets",
    "Checkout the Secure Boot tooling",
    "Pull the unsigned image",
    "Add the Secure Boot layer",
    "Push the signed image",
]
REPOSITORY_CODE = re.compile(r"\bjust\b|\bbst\b|bst2|chunkah|podman (run|create)|docker |\s\./|scripts/")


def workflows():
    for path in sorted([*WORKFLOWS.glob("*.yml"), *WORKFLOWS.glob("*.yaml")]):
        yield path.name, yaml.safe_load(path.read_text(encoding="utf-8"))


class SecureBootEnvironmentTests(unittest.TestCase):
    def setUp(self) -> None:
        self.job = dict(workflows())[KEY_JOB[0]]["jobs"][KEY_JOB[1]]

    def test_no_other_job_reads_the_key(self) -> None:
        for name, workflow in workflows():
            jobs = workflow.pop("jobs", {})
            self.assertNotRegex(yaml.safe_dump(workflow, width=10**6), READ, f"{name}: outside a job")
            for job_name, job in jobs.items():
                self.assertNotEqual(job.get("secrets"), "inherit", f"{name}: {job_name}")
                if (name, job_name) == KEY_JOB:
                    continue
                self.assertNotRegex(yaml.safe_dump(job, width=10**6), READ, f"{name}: {job_name}")
                self.assertNotIn(ENVIRONMENT, str(job.get("environment", "")), f"{name}: {job_name}")

    def test_the_key_job_is_in_the_environment(self) -> None:
        self.assertEqual(self.job["environment"], ENVIRONMENT)
        self.assertRegex(yaml.safe_dump(self.job, width=10**6), READ)

    def test_the_key_job_runs_no_code_of_this_repository(self) -> None:
        self.assertEqual([step.get("name") for step in self.job["steps"]], KEY_JOB_STEPS)
        for step in self.job["steps"]:
            if "uses" in step:
                self.assertTrue(step["uses"].startswith("actions/checkout@"))
                self.assertEqual(step["with"]["repository"], "tuna-os/tunaOS")
                self.assertRegex(step["with"]["ref"], r"^[0-9a-f]{40}$")
                self.assertTrue(step["with"]["path"])
            self.assertNotRegex(step.get("run", ""), REPOSITORY_CODE, step["name"])

    def test_nothing_is_published_without_the_signature(self) -> None:
        jobs = dict(workflows())[KEY_JOB[0]]["jobs"]
        self.assertEqual(jobs["candidate"]["needs"], KEY_JOB[1])
        for name in ("sign", "boot_gate"):
            self.assertEqual(jobs[name]["needs"], "candidate")
        self.assertEqual(jobs["publish"]["needs"], ["candidate", "sign", "boot_gate"])
        self.assertIn("verify-image.sh", yaml.safe_dump(jobs["candidate"], width=10**6))
        # build_final pushes only to the staging name.
        self.assertNotIn("${IMAGE_REGISTRY}/${IMAGE_NAME}", yaml.safe_dump(jobs["build_final"], width=10**6))


if __name__ == "__main__":
    unittest.main()
