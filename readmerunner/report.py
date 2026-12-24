"""Show a result as terminal text, JSON or GitHub annotations."""

import json
from dataclasses import asdict

from .runner import Result, Step

SYMBOLS = {"passed": "ok  ", "failed": "FAIL", "timeout": "TIME", "skipped": "skip", "not run": "-   "}


def _title(step: Step) -> str:
    first, *rest = [line for line in step.code.splitlines() if line.strip()] or [""]
    return first.strip()[:90] + (" ..." if rest else "")


def as_text(result: Result, readme: str) -> str:
    lines = []
    for step in result.steps:
        note = f"  [{step.category}]" if step.category else ""
        lines.append(f"{SYMBOLS[step.status]} {readme}:{step.line}  {_title(step)}{note}")
    failure = result.failure
    if failure:
        lines += ["", f"First failing step: {readme}:{failure.line}", "Last lines of its output:"]
        lines += [f"  | {text}" for text in failure.output.splitlines()[-15:]]
        skipped = sum(s.status == "skipped" and s.line < failure.line for s in result.steps)
        if skipped:
            lines.append(f"Note: {skipped} earlier step(s) were skipped, which may be why this one failed.")
    lines += ["", f"Verdict: {result.verdict}" + (f" ({result.platform})" if result.platform else "")]
    return "\n".join(lines)


def as_json(result: Result, readme: str) -> str:
    return json.dumps({"readme": readme, **asdict(result)}, indent=2)


def as_annotation(result: Result, readme: str) -> str:
    """A GitHub Actions command that shows the failure on the README line."""
    failure = result.failure
    if failure is None:
        return ""
    level = "error" if result.verdict == "defect" else "warning"
    message = f"{result.verdict}: {failure.category or 'timeout'}\n" + "\n".join(failure.output.splitlines()[-5:])
    message = message.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
    file = readme.replace("%", "%25").replace(":", "%3A").replace(",", "%2C")
    return f"::{level} file={file},line={failure.line},title=README step failed::{message}"
