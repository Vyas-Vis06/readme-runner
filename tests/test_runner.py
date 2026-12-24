"""Tests for the driver and the verdict logic. None of them needs Docker.

The driver tests run driver.sh with the local bash, on the harmless blocks below.
"""

import io
import json
import shutil
import subprocess
import sys
import tarfile
import tempfile
import unittest
from pathlib import Path

from readmerunner.parser import Block
from readmerunner.report import as_annotation, as_json, as_text
from readmerunner.runner import Result, Step, _pack, judge, parse_output, payload

GIT_BASH = Path("C:/Program Files/Git/bin/bash.exe")  # plain "bash" on Windows may be WSL
BASH = str(GIT_BASH) if GIT_BASH.exists() else shutil.which("bash")


@unittest.skipUnless(BASH, "needs bash")
class DriverTest(unittest.TestCase):
    def drive(self, *blocks: Block) -> list[Step]:
        with tempfile.TemporaryDirectory() as tmp:
            scripts, work = Path(tmp, "rr"), Path(tmp, "repo")
            scripts.mkdir()
            work.mkdir()
            for name, data in payload(list(blocks)).items():
                (scripts / name).write_bytes(data)
            done = subprocess.run(
                [BASH, (scripts / "driver.sh").as_posix(), scripts.as_posix(), "abc", Path(sys.executable).as_posix()],
                cwd=work, capture_output=True, timeout=120,
            )  # fmt: skip
            return parse_output(done.stdout.decode(), "abc", list(blocks))

    def test_shell_state_carries_over(self):
        steps = self.drive(
            Block(3, "shell", "mkdir out\ncd out\nexport GREETING=hi"),
            Block(9, "shell", 'test "$GREETING" = hi\ntest "$(basename "$PWD")" = out'),
        )
        self.assertEqual([(s.line, s.status) for s in steps], [(n, "passed") for n in (3, 4, 5, 9, 10)])

    def test_multi_line_commands_stay_together(self):
        code = "echo one \\\n  two\n# comment\n\ncat <<END\nbody\nEND\nif true; then\n  echo yes\nfi"
        steps = self.drive(Block(10, "shell", code))
        self.assertEqual([(s.line, s.status) for s in steps], [(10, "passed"), (14, "passed"), (17, "passed")])
        self.assertEqual(steps[1].output, "body")

    def test_stops_at_first_failure(self):
        steps = self.drive(Block(5, "shell", "true\ncd missing && true\necho no"), Block(20, "shell", "echo never"))
        self.assertEqual([(s.line, s.status) for s in steps], [(5, "passed"), (6, "failed"), (20, "not run")])
        self.assertEqual(steps[1].category, "missing-file")

    def test_exit_and_set_e_are_reported(self):
        self.assertEqual(self.drive(Block(1, "shell", "exit 3"))[0].status, "failed")
        steps = self.drive(Block(1, "shell", "set -e\necho fine\nfalse"))
        self.assertEqual([s.status for s in steps], ["passed", "passed", "failed"])

    def test_skipped_command_does_not_stop_the_block(self):
        steps = self.drive(Block(1, "shell", "sudo apt-get install jq\necho hi"))
        self.assertEqual([(s.status, s.category) for s in steps], [("skipped", "needs root"), ("passed", "")])

    def test_python_blocks_share_names_and_report_readme_lines(self):
        steps = self.drive(
            Block(4, "python", "import math\nradius = 2"),
            Block(8, "python", "print(radius)"),
            Block(12, "python", "area = 1\nmath.area(radius)"),
        )
        self.assertEqual([(s.line, s.status) for s in steps], [(4, "passed"), (8, "passed"), (13, "failed")])
        self.assertEqual(steps[1].output, "2")
        self.assertEqual(steps[2].category, "outdated-interface")

    def test_timeout_marks_the_unfinished_step(self):
        text = "\n@@RR n START 0 0 1\n\n@@RR n END 0\n\n@@RR n START 0 1 1\nserving"
        steps = parse_output(text, "n", [Block(1, "shell", "a\nb")], timed_out=True)
        self.assertEqual([s.status for s in steps], ["passed", "timeout"])


class JudgeTest(unittest.TestCase):
    def verdict(self, *runs: Step) -> str:
        results = iter([[step] for step in runs])
        return judge(lambda: next(results)).verdict

    def test_verdicts(self):
        ok = Step(1, "shell", "x", "passed")
        bad = Step(1, "shell", "x", "failed", "missing-file")
        self.assertEqual(self.verdict(ok), "pass")
        self.assertEqual(self.verdict(bad, bad), "defect")
        self.assertEqual(self.verdict(bad, ok), "unstable")
        self.assertEqual(self.verdict(Step(1, "shell", "x", "failed", "network")), "unstable")
        self.assertEqual(self.verdict(Step(1, "shell", "x", "failed", "needs-credentials")), "blocked")
        self.assertEqual(self.verdict(Step(1, "shell", "x", "timeout")), "timeout")
        self.assertEqual(self.verdict(Step(1, "shell", "x", "skipped", "needs root")), "nothing run")


class PackTest(unittest.TestCase):
    def test_secrets_are_not_copied(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name in ("app.py", "config", ".env", ".git/HEAD", ".git/config"):
                path = Path(tmp, name)
                path.parent.mkdir(exist_ok=True)
                path.write_text("x")
            archive = io.BytesIO()
            _pack(Path(tmp), {"plan": b""}, archive)
            archive.seek(0)
            files = {m.name for m in tarfile.open(fileobj=archive) if m.isfile()}
        self.assertEqual(files, {"repo/app.py", "repo/config", "repo/.git/HEAD", "rr/plan"})


class ReportTest(unittest.TestCase):
    def test_failure_output(self):
        step = Step(7, "shell", "tool", "failed", "missing-command", "100%\ntool: command not found")
        result = Result("defect", [step], "linux container, python:3.12")
        self.assertIn("FAIL README.md:7  tool  [missing-command]", as_text(result, "README.md"))
        self.assertIn("Verdict: defect (linux container, python:3.12)", as_text(result, "README.md"))
        self.assertEqual(json.loads(as_json(result, "README.md"))["platform"], "linux container, python:3.12")
        note = as_annotation(result, "README.md")
        self.assertTrue(note.startswith("::error file=README.md,line=7,"))
        self.assertIn("100%25%0A", note)


if __name__ == "__main__":
    unittest.main()
