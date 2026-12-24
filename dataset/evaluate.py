"""Run ReadmeRunner on every labelled project and compare with labels.json.

Needs Docker. Exits with 1 if any verdict, line or category is wrong.
The last column shows whether the static baseline finds the same line.
"""

import json
import sys
from pathlib import Path

from readmerunner.runner import check
from readmerunner.static_check import static_findings

here = Path(__file__).parent
labels = json.loads((here / "labels.json").read_text(encoding="utf-8"))
wrong = 0
print("| Project | Expected | ReadmeRunner | Correct | Static baseline |")
print("| --- | --- | --- | --- | --- |")
for name, label in labels.items():
    readme = here / name / "README.md"
    result = check(here / name, readme, image="python:3.12", timeout=300, repeat=2)
    failure = result.failure
    found = {"verdict": result.verdict}
    if failure:
        found |= {"line": failure.line, "category": failure.category}
    correct = found == label
    wrong += not correct

    baseline = [line for line, _ in static_findings(here / name, readme.read_text(encoding="utf-8"))]
    if "line" in label:
        static = "found" if label["line"] in baseline else "missed"
    else:
        static = "false alarm" if baseline else "clean"
    show = lambda d: " ".join(str(v) for v in d.values())  # noqa: E731
    print(f"| {name} | {show(label)} | {show(found)} | {'yes' if correct else 'NO'} | {static} |", flush=True)
    if not correct and failure:
        print(failure.output, file=sys.stderr)
print(f"\n{len(labels) - wrong} of {len(labels)} correct")
sys.exit(bool(wrong))
