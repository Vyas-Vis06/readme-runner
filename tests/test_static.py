import unittest
from pathlib import Path

from readmerunner.static_check import static_findings

DATASET = Path(__file__).parent.parent / "dataset"


class StaticTest(unittest.TestCase):
    def findings(self, name):
        repo = DATASET / name
        return static_findings(repo, (repo / "README.md").read_text(encoding="utf-8"))

    def test_finds_missing_files_and_names(self):
        self.assertEqual(self.findings("missing-file"), [(7, "requirements.txt")])
        self.assertEqual(self.findings("renamed-function"), [(6, "slugs.slugify")])

    def test_no_false_alarms_on_working_projects(self):
        for name in ("ok-install", "ok-shell-state", "ok-skipped-steps", "ok-alternatives"):
            self.assertEqual(self.findings(name), [], name)

    def test_cannot_see_a_removed_option(self):
        self.assertEqual(self.findings("outdated-option"), [])


if __name__ == "__main__":
    unittest.main()
