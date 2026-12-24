"""Run ReadmeRunner on pinned open source projects, or summarise the results.

    python study/run_study.py run OUT [SHARD COUNT]   needs Docker and git
    python study/run_study.py summary OUT             prints Markdown tables

repos.txt holds "owner/name commit" lines. Pinning makes the README text
repeatable; package indexes still change, so results can drift over time.
"""

import json
import subprocess
import sys
import tempfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from readmerunner.report import as_json
from readmerunner.runner import RunnerError, check
from readmerunner.static_check import static_findings

REPOS = [line.split() for line in (Path(__file__).parent / "repos.txt").read_text().splitlines() if line.strip()]


def study_one(name: str, commit: str, out: Path) -> None:
    url = f"https://github.com/{name}"
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        git = ["git", "-C", tmp]
        subprocess.run([*git, "init", "-q"], check=True)
        subprocess.run([*git, "fetch", "-q", "--depth", "1", url, commit], check=True)
        subprocess.run([*git, "checkout", "-q", "FETCH_HEAD"], check=True)
        repo, readme = Path(tmp), Path(tmp, "README.md")
        record = {"repo": name, "commit": commit}
        try:
            result = check(repo, readme, image="python:3.12", timeout=300, repeat=2)
            record |= json.loads(as_json(result, "README.md"))
        except RunnerError as error:
            record |= {"verdict": "tool error", "steps": [], "error": str(error)}
        markdown = readme.read_text(encoding="utf-8", errors="replace")
        record["static"] = [{"line": line, "missing": ref} for line, ref in static_findings(repo, markdown)]
    (out / f"{name.replace('/', '__')}.json").write_text(json.dumps(record, indent=1) + "\n", encoding="utf-8")
    print(f"{name}: {record['verdict']}", flush=True)


def summary(out: Path) -> None:
    records = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(out.glob("*.json"))]
    print("| Repository | Verdict | Line | Cause | Failing step | Static baseline lines |")
    print("| --- | --- | --- | --- | --- | --- |")
    causes = Counter()
    for r in records:
        bad = next((s for s in r["steps"] if s["status"] in ("failed", "timeout")), None)
        line, cause, code = "", "", ""
        if bad:
            line, cause = bad["line"], bad["category"]
            code = "`" + bad["code"].strip().splitlines()[0][:60].replace("|", "\\|").replace("`", "'") + "`"
        if r["verdict"] == "defect":
            causes[cause] += 1
        static = ", ".join(str(f["line"]) for f in r["static"])
        link = f"[{r['repo']}](https://github.com/{r['repo']}/blob/{r['commit']}/README.md)"
        print(f"| {link} | {r['verdict']} | {line} | {cause} | {code} | {static} |")
    print("\n| Verdict | Projects |\n| --- | --- |")
    for verdict, count in Counter(r["verdict"] for r in records).most_common():
        print(f"| {verdict} | {count} |")
    print("\n| Cause of reported defects | Projects |\n| --- | --- |")
    for cause, count in causes.most_common():
        print(f"| {cause} | {count} |")


if __name__ == "__main__":
    command, out = sys.argv[1], Path(sys.argv[2])
    if command == "summary":
        summary(out)
    else:
        out.mkdir(parents=True, exist_ok=True)
        shard, count = map(int, sys.argv[3:5]) if len(sys.argv) > 3 else (0, 1)
        with ThreadPoolExecutor(3) as pool:
            list(pool.map(lambda r: study_one(*r, out), REPOS[shard::count]))
