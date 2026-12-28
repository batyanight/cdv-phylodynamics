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


class FlaggedBuilds(unittest.TestCase):
    """home#409: a regression is not the next baseline; a review leaves a trace."""

    def test_compare_step_exports_the_verdict(self):
        compare = step("Compare against the previous build")
        self.assertRegex(compare, r"\n        id: compare\n")
        self.assertIn("build_comparison.json", compare)
        self.assertRegex(compare, r'verdict=.*>> "\$GITHUB_OUTPUT"')

    def test_a_review_verdict_opens_an_issue(self):
        issue = step("Open an issue if the comparison asks for review")
        self.assertIn("steps.compare.outputs.verdict == 'review'", issue)
        self.assertIn("always()", issue)
        self.assertIn("issues.create", issue)

    def test_the_regression_issue_names_the_quarantined_build(self):
        self.assertIn("-regression", step("Open an issue if the rebuild"))


class QuarantinedBuildIsNotTheBaseline(unittest.TestCase):
    """Runs wildphylo's own baseline selection when wildphylo is importable."""

    def setUp(self):
        try:
            from wildphylo.stages import gates, publish  # noqa: F401
        except ImportError:
            self.skipTest("wildphylo is not installed (the cdv-phylo env has it)")

    def test_next_run_compares_against_the_last_good_build(self):
        import json
        import subprocess
        import tempfile

        from wildphylo.stages.gates import compare_builds, dated_builds
        from wildphylo.stages.publish import previous_build

        with tempfile.TemporaryDirectory() as tmp:
            builds = Path(tmp) / "builds"
            full = [f"MZ1{i:05d}" for i in range(100)]

            def build(name, accs, verdict=None):
                d = builds / "cdv" / name
                (d / "raw").mkdir(parents=True)
                (d / "raw" / "cdv.acc").write_text("\n".join(accs) + "\n")
                if verdict:
                    (d / "build_comparison.json").write_text(json.dumps({"verdict": verdict}))
                return d

            build("20260101", full, "ok")
            flagged = build("20260201", full[:90], "regression")
            out = subprocess.run(
                [str(ROOT / "scripts" / "quarantine-regression.sh"), str(flagged)],
                check=True,
                capture_output=True,
                text=True,
            ).stdout.strip()
            self.assertEqual(out, f"{flagged}-regression")

            # check-updates' baseline is the last good build, not the flagged one.
            self.assertEqual(previous_build(builds, "cdv"), ("20260101", 100))

            # Next month's gates compare pairs the new build with the last good
            # one, so the ten lost accessions are reported again.
            build("20260301", full[:90])
            prev, curr = dated_builds(builds / "cdv")[-2:]
            self.assertEqual((prev.name, curr.name), ("20260101", "20260301"))
            self.assertEqual(compare_builds(prev, curr, "cdv").verdict, "regression")


if __name__ == "__main__":
    unittest.main()
