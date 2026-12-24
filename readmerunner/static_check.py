"""Baseline for comparison: find stale references WITHOUT running anything.

It reports files and project names that the README mentions but the repository
does not contain. ReadmeRunner itself never uses these results as evidence.
"""

import re
from pathlib import Path

from .parser import extract

FILE_TOKEN = re.compile(r"(?<![\w/.:@=-])(?:\./)?((?:[\w.-]+/)*[\w-]+\.(?:py|txt|sh|toml|cfg|ini|ya?ml|json))(?![\w/.])")
FROM_IMPORT = re.compile(r"^\s*from\s+([\w.]+)\s+import\s+\(?([\w ,]+)")
CREATES_FILE = re.compile(r">|\b(touch|cp|mv|wget|curl|cat|echo)\b|\bopen\(|-o\s")
IGNORED_DIRS = {".git", ".venv", "node_modules", "__pycache__"}


def static_findings(repo: Path, markdown: str) -> list[tuple[int, str]]:
    """Return (README line, missing reference) pairs."""
    files = [p for p in repo.rglob("*") if p.is_file() and not IGNORED_DIRS & set(p.relative_to(repo).parts)]
    names = {p.name for p in files}
    findings = []
    for block in extract(markdown):
        if block.skip:
            continue
        for number, text in enumerate(block.code.splitlines(), block.line):
            for reference in FILE_TOKEN.findall(text) if block.kind == "shell" else ():
                if CREATES_FILE.search(text):
                    names.add(Path(reference).name)  # the README creates it itself
                elif Path(reference).name not in names:
                    findings.append((number, reference))
            imported = FROM_IMPORT.match(text) if block.kind == "python" else None
            if imported:
                package = imported[1].split(".")[0]
                source = "\n".join(
                    p.read_text(encoding="utf-8", errors="replace")
                    for p in files
                    if p.suffix == ".py" and (p.stem == package or package in p.relative_to(repo).parts)
                )
                for name in re.findall(r"\w+", re.sub(r"\bas\s+\w+", "", imported[2])):
                    # No source means a third-party package, which cannot be judged here.
                    if source and not re.search(rf"\b{name}\b", source):
                        findings.append((number, f"{imported[1]}.{name}"))
    return findings
