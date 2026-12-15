"""The build record names the wildphylo version and commit it ran with."""
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import wildphylo_record  # noqa: E402


class FakeDist:
    version = "0.3.1"

    def __init__(self, direct_url):
        self._direct_url = direct_url

    def read_text(self, name):
        return self._direct_url if name == "direct_url.json" else None


class WildphyloRecord(unittest.TestCase):
    def test_records_version_and_install_commit(self):
        direct = json.dumps({"url": "git+https://example.org/wildphylo",
                             "vcs_info": {"vcs": "git", "commit_id": "49065c3"}})
        with mock.patch("importlib.metadata.distribution", return_value=FakeDist(direct)):
            self.assertEqual(wildphylo_record.record(),
                             {"version": "0.3.1", "commit": "49065c3"})

    def test_commit_is_unavailable_when_not_a_vcs_install(self):
        with mock.patch("importlib.metadata.distribution", return_value=FakeDist(None)):
            self.assertEqual(wildphylo_record.record(),
                             {"version": "0.3.1", "commit": "unavailable"})

    def test_snakefile_writes_the_record_and_the_default_target_includes_it(self):
        text = (Path(__file__).resolve().parents[1] / "Snakefile").read_text()
        self.assertIn("wildphylo_record.record()", text)
        self.assertIn("wildphylo.json", text)


if __name__ == "__main__":
    unittest.main()
