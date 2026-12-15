"""Static checks on .github/workflows/rebuild.yml (stdlib only; the repo has no test environment).

Two groups. The compare step must run ``wildphylo gates compare`` against the
config's thresholds: it takes them (nextstrain.update.alert_on_*) and writes
build_comparison.json only when given --config and --build-dir. The commit step
must find every file it requires, and a failure in it must open an issue.
"""

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORKFLOW = ROOT / ".github" / "workflows" / "rebuild.yml"


def compare_command() -> str:
    text = WORKFLOW.read_text()
    start = text.index("- name: Compare against the previous build")
    block = text[start:]
    end = block.find("\n      # ", 1)
    block = block[: end if end != -1 else None]
    match = re.search(r"wildphylo gates compare(?:[^\n]*\\\n)*[^\n]*", block)
    assert match, "no 'wildphylo gates compare' command in the compare step"
    return re.sub(r"\\\n\s*", " ", match.group(0))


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


class CompareStepReadsTheConfig(unittest.TestCase):
    def test_passes_the_config_file(self):
        self.assertRegex(compare_command(), r"--config config/cdv\.yaml\b")
        self.assertTrue((ROOT / "config" / "cdv.yaml").is_file())

    def test_passes_the_dated_build_dir(self):
        self.assertRegex(compare_command(), r'--build-dir "\$build"')
        self.assertRegex(WORKFLOW.read_text(), r'build="builds/cdv/\$\(date \+%Y%m%d\)"')

    def test_does_not_override_thresholds_with_flags(self):
        cmd = compare_command()
        self.assertNotIn("--max-tmrca-shift", cmd)
        self.assertNotIn("alert-on-sequence-loss", cmd)

    def test_summary_still_reads_the_markdown_report(self):
        self.assertIn("build_comparison.md", WORKFLOW.read_text())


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
        issue_i = next(i for i, n in enumerate(order) if n.startswith("Open an issue if the rebuild"))
        self.assertGreater(issue_i, commit_i, "issue step runs before the commit step")
        issue = step("Open an issue if the rebuild")
        self.assertIn("failure()", issue)
        self.assertIn("steps.commit.outcome", issue)
        self.assertRegex(step("Commit the audit trail"), r"\n        id: commit\n")

    def test_a_flagged_change_does_not_hide_a_failed_commit(self):
        issue = step("Open an issue if the rebuild")
        self.assertRegex(issue, r"flagged\s*&&\s*commitFailed")


if __name__ == "__main__":
    unittest.main()
