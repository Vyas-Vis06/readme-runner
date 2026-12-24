import unittest

from readmerunner.classify import classify

# Real error messages, one or more per category.
SAMPLES = {
    "network": "NewConnectionError: Temporary failure in name resolution\nERROR: No matching distribution found for x",
    "needs-credentials": "fatal: could not read Username for 'https://github.com'",
    "needs-input": "EOFError: EOF when reading a line",
    "missing-command": "driver.sh: line 40: mytool: command not found",
    "outdated-interface": "ImportError: cannot import name 'old' from 'pkg'",
    "missing-dependency": "ModuleNotFoundError: No module named 'requests'",
    "outdated-option": "cli.py: error: unrecognized arguments: --verbose",
    "missing-file": "ERROR: Could not open requirements file: [Errno 2] No such file or directory: 'requirements.txt'",
    "incomplete-example": "NameError: name 'client' is not defined",
    "syntax": "SyntaxError: invalid syntax",
    "permission": "bash: ./run.sh: Permission denied",
    "other": "Traceback ...\nValueError: bad value",
}


class ClassifyTest(unittest.TestCase):
    def test_samples(self):
        for category, output in SAMPLES.items():
            self.assertEqual(classify(output), category, output)


if __name__ == "__main__":
    unittest.main()
