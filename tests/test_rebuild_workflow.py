"""The scheduled rebuild must run the comparison gate against the config's thresholds.

``wildphylo gates compare`` takes its thresholds (nextstrain.update.alert_on_*)
and writes build_comparison.json only when given --config and --build-dir. With
--pathogen/--builds-dir/--out alone it uses hardcoded fallbacks, so editing
config/cdv.yaml changes nothing in CI. Stdlib only: the repo has no test
environment, and the workflow is read as text.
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


if __name__ == "__main__":
    unittest.main()
