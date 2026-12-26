"""A job that uses rootful podman and unprivileged skopeo must not share one auth file.

`sudo podman login` writes a root-owned `$XDG_RUNTIME_DIR/containers/auth.json`
that the unprivileged `skopeo login` then cannot read.
"""

from pathlib import Path
import re
import unittest

import yaml


WORKFLOWS = Path(__file__).resolve().parents[1] / ".github/workflows"
SUDO_PODMAN = re.compile(r"sudo podman (login|pull)\b[^\n]*")
SKOPEO = re.compile(r"\bskopeo (login|copy)\b[^\n]*")
AUTHFILE = re.compile(r"--authfile[= ]\s*(\S+)")


def jobs():
    for path in sorted([*WORKFLOWS.glob("*.yml"), *WORKFLOWS.glob("*.yaml")]):
        workflow = yaml.safe_load(path.read_text(encoding="utf-8"))
        for job_name, job in workflow.get("jobs", {}).items():
            script = "\n".join(step.get("run", "") for step in job.get("steps", []))
            yield f"{path.name}: {job_name}", script.replace("\\\n", " ")


class RegistryAuthFileTests(unittest.TestCase):
    def test_rootful_podman_and_skopeo_use_separate_auth_files(self) -> None:
        mixed = 0
        for name, script in jobs():
            podman = [m.group(0) for m in SUDO_PODMAN.finditer(script)]
            skopeo = [m.group(0) for m in SKOPEO.finditer(script)]
            if not (podman and skopeo):
                continue
            mixed += 1
            paths = {"podman": set(), "skopeo": set()}
            for tool, commands in (("podman", podman), ("skopeo", skopeo)):
                for command in commands:
                    found = AUTHFILE.search(command)
                    self.assertIsNotNone(found, f"{name}: no --authfile in `{command}`")
                    paths[tool].add(found.group(1))
            self.assertEqual(len(paths["podman"]), 1, f"{name}: podman auth files differ")
            self.assertEqual(len(paths["skopeo"]), 1, f"{name}: skopeo auth files differ")
            self.assertFalse(paths["podman"] & paths["skopeo"], f"{name}: podman and skopeo share an auth file")
        self.assertGreater(mixed, 0, "no job mixes sudo podman and skopeo; retire this test")


if __name__ == "__main__":
    unittest.main()
