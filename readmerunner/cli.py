"""Command line entry point."""

import argparse
import os
import sys
from pathlib import Path

from .parser import extract
from .report import as_annotation, as_json, as_text
from .runner import RunnerError, check
from .static_check import static_findings

EXIT_OK, EXIT_DEFECT, EXIT_ERROR = 0, 1, 2


def _positive(text: str) -> int:
    value = int(text)
    if value < 1:
        raise argparse.ArgumentTypeError("must be 1 or more")
    return value


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="readmerunner",
        description="Run the install and usage steps of a README exactly as written, in a fresh container.",
        epilog="Exit status: 0 no defect found, 1 README defect found, 2 the check could not run.",
    )
    parser.add_argument("repo", nargs="?", default=".", type=Path, help="project folder (default: current folder)")
    parser.add_argument("--readme", default="README.md", help="README path inside the project (default: README.md)")
    parser.add_argument("--image", default="python:3.12", help="Docker image to run in (default: python:3.12)")
    parser.add_argument("--timeout", type=_positive, default=600, help="seconds allowed per run (default: 600)")
    parser.add_argument("--repeat", type=_positive, default=2, help="runs needed to confirm a failure (default: 2)")
    parser.add_argument("--json", type=Path, metavar="FILE", help="also write the full result as JSON")
    parser.add_argument("--dry-run", action="store_true", help="list the steps without running them (no Docker needed)")
    parser.add_argument("--static", action="store_true", help="only look for missing files and names (no Docker needed)")
    args = parser.parse_args(argv)

    # README text can contain characters the Windows console encoding lacks.
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    readme = args.repo / args.readme
    if not readme.is_file():
        print(f"error: {readme} not found", file=sys.stderr)
        return EXIT_ERROR

    if args.dry_run or args.static:
        markdown = readme.read_text(encoding="utf-8", errors="replace")
        if args.static:
            for line, reference in static_findings(args.repo, markdown):
                print(f"{args.readme}:{line}  missing: {reference}")
        else:
            for block in extract(markdown):
                print(f"{args.readme}:{block.line}  {block.kind}" + (f"  [skip: {block.skip}]" if block.skip else ""))
                print("\n".join(f"    {text}" for text in block.code.splitlines() if text.strip()))
        return EXIT_OK

    try:
        result = check(args.repo, readme, args.image, args.timeout, args.repeat)
    except RunnerError as error:
        print(f"error: {error}", file=sys.stderr)
        return EXIT_ERROR

    print(as_text(result, args.readme))
    if args.json:
        args.json.write_text(as_json(result, args.readme), encoding="utf-8")
    if os.environ.get("GITHUB_ACTIONS") == "true" and result.failure:
        print(as_annotation(result, readme.as_posix()))
    return EXIT_DEFECT if result.verdict == "defect" else EXIT_OK
