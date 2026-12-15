"""Static checks on .github/workflows/rebuild.yml (no PyYAML needed)."""
import re
import unittest
from pathlib import Path

WORKFLOW = Path(__file__).resolve().parents[1] / ".github/workflows/rebuild.yml"


def steps():
    """List of (step name, step text), in file order."""
    text = WORKFLOW.read_text()
    parts = re.split(r"^      - (?=name:|uses:)", text, flags=re.M)[1:]
    out = []
    for p in parts:
        m = re.match(r"name: (.+)", p)
        if m:
            out.append((m.group(1).strip(), p))
    return out


def step(prefix):
    for name, body in steps():
        if name.startswith(prefix):
            return body
    raise AssertionError(f"no step starting {prefix!r}")


class RebuildWorkflow(unittest.TestCase):
    def test_pipeline_target_builds_every_file_the_commit_step_requires(self):
        commit = step("Commit the audit trail")
        required = re.findall(r'\[ -f "\$build/([^"]+)" \]', commit)
        self.assertTrue(required, "commit step checks no files")
        pipeline = step("Run the pipeline")
        for rel in required:
            self.assertRegex(
                pipeline,
                r"builds/cdv/\$\(date \+%Y%m%d\)/" + re.escape(rel),
                f"pipeline step never asks for {rel}, so the commit step aborts",
            )

    def test_a_commit_step_failure_opens_an_issue(self):
        order = [n for n, _ in steps()]
        commit_i = next(i for i, n in enumerate(order) if n.startswith("Commit the audit trail"))
        issue_i = next(i for i, n in enumerate(order) if n.startswith("Open an issue"))
        self.assertGreater(issue_i, commit_i, "issue step runs before the commit step")
        issue = step("Open an issue")
        self.assertIn("failure()", issue)
        self.assertIn("steps.commit.outcome", issue)
        self.assertRegex(step("Commit the audit trail"), r"\n        id: commit\n")

    def test_a_flagged_change_does_not_hide_a_failed_commit(self):
        issue = step("Open an issue")
        self.assertRegex(issue, r"flagged\s*&&\s*commitFailed")


if __name__ == "__main__":
    unittest.main()
