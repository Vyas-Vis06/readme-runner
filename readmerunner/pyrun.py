"""Runs inside the container: execute one README Python block.

usage: pyrun.py EARLIER... CURRENT

Readers paste blocks into one session, so names from earlier blocks must exist.
ponytail: earlier blocks are replayed silently, which repeats their side effects;
keep one Python process alive between blocks if that ever gives a wrong result.
"""

import contextlib
import io
import os
import sys

*earlier, current = sys.argv[1:]
sys.argv = [""]
# Installed packages win over the project folder: after "pip install x" a reader
# uses the installed x, not a source checkout that may need a build first.
sys.path[0:1] = []
sys.path.append(os.getcwd())
namespace = {"__name__": "__main__"}


def run(path):
    # Blocks are padded with blank lines, so tracebacks show README line numbers.
    with open(path, encoding="utf-8") as handle:
        exec(compile(handle.read(), "README", "exec"), namespace)


for path in earlier:
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        with contextlib.suppress(Exception):
            run(path)
run(current)
