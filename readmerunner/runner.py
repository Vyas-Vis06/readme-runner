"""Run README blocks in a fresh, locked-down container and judge the result."""

import io
import os
import re
import secrets
import subprocess
import tarfile
import tempfile
from dataclasses import dataclass
from pathlib import Path

from .classify import NOT_A_DEFECT, classify, lacks_install_step
from .parser import Block, extract

HERE = Path(__file__).parent
# Local clutter, plus files that can hold secrets. README commands are untrusted
# input with network access, and .git/config can contain a CI access token.
NEVER_COPY = re.compile(r"(^|/)(\.venv|node_modules|__pycache__|\.tox|\.env)(/|$)|(^|/)\.git/(.*/)?config$")
OUTPUT_LIMIT = 4000  # characters of output kept per step


class RunnerError(Exception):
    """The check itself could not run. This is never a README defect."""


@dataclass
class Step:
    """One executed (or skipped) command."""

    line: int
    kind: str
    code: str
    status: str  # passed, failed, timeout, skipped, not run
    category: str = ""  # cause of a failure, or reason for a skip
    output: str = ""


@dataclass
class Result:
    # pass, defect, unstable, timeout, blocked (needs credentials, input or an install step), nothing run
    verdict: str
    steps: list[Step]
    platform: str = ""  # where the steps ran, because a result only holds for that

    @property
    def failure(self) -> Step | None:
        return next((s for s in self.steps if s.status in ("failed", "timeout")), None)


def payload(blocks: list[Block]) -> dict[str, bytes]:
    """Files the driver needs: the scripts, the plan and one file per block."""
    files = {name: (HERE / name).read_bytes() for name in ("driver.sh", "pyrun.py", "rules.py")}
    plan = []
    for i, block in enumerate(blocks):
        if block.skip:
            continue
        plan.append(f"{block.kind} {i}\n")
        padding = "\n" * (block.line - 1) if block.kind == "python" else ""
        files[str(i)] = (padding + block.code + "\n").encode()
    files["plan"] = "".join(plan).encode()
    # A Windows checkout may have CRLF endings, which bash rejects.
    return {name: data.replace(b"\r\n", b"\n") for name, data in files.items()}


def parse_output(text: str, nonce: str, blocks: list[Block], timed_out: bool = False) -> list[Step]:
    """Turn the driver's marked output into steps, in README order."""
    # -> [before, marker, text after it, marker, text after it, ...]
    parts = re.split(rf"\r?\n@@RR {nonce} (.*?)\r?\n", text)
    steps: list[Step] = []
    current = None
    reached = -1  # index of the last block that was started
    for marker, body in zip(parts[1::2], parts[2::2]):
        word, *args = marker.split(" ", 4)
        if word in ("START", "SKIP"):
            index, offset, count = map(int, args[:3])
            block, reached = blocks[index], index
            if block.kind == "python":
                line, code = block.line, block.code
            else:
                line = block.line + offset
                code = "\n".join(block.code.split("\n")[offset : offset + count])
            current = Step(line, block.kind, code.strip("\n"), "timeout" if timed_out else "failed")
            steps.append(current)
            if word == "SKIP":
                current.status, current.category = "skipped", args[3]
            else:
                current.output = body.strip()[-OUTPUT_LIMIT:]
        elif word == "END" and args[0] == "0":
            current.status = "passed"
        elif word == "END":
            current.status = "failed"

    for step in steps:
        if step.status == "failed":
            step.category = classify(step.output)
            if lacks_install_step(step.category, [s.code for s in steps if s.kind == "shell" and s.status != "skipped"]):
                step.category = "no-install-step"
            # Point at the exact line inside a longer Python block.
            inside = re.findall(r'File "README", line (\d+)', step.output)
            if inside:
                step.line = int(inside[-1])

    for i, block in enumerate(blocks):
        if block.skip:
            steps.append(Step(block.line, block.kind, block.code.strip("\n"), "skipped", block.skip))
        elif i > reached:
            steps.append(Step(block.line, block.kind, block.code.strip("\n"), "not run"))
    return sorted(steps, key=lambda s: s.line)


def _pack(repo: Path, files: dict[str, bytes], target) -> None:
    """Write the repository (as repo/) and the driver files (as rr/) to a tar file."""

    def keep(info: tarfile.TarInfo) -> tarfile.TarInfo | None:
        if NEVER_COPY.search(info.name.removeprefix("repo/")):
            return None
        if os.name == "nt":
            info.mode = 0o755  # Windows has no executable bit to copy
        return info

    with tarfile.open(fileobj=target, mode="w") as tar:
        tar.add(repo, "repo", filter=keep)
        for name, data in files.items():
            info = tarfile.TarInfo(f"rr/{name}")
            info.size = len(data)
            info.mode = 0o644
            tar.addfile(info, io.BytesIO(data))


def _docker(*args: str, **kwargs) -> subprocess.CompletedProcess:
    try:
        done = subprocess.run(["docker", *args], capture_output=True, **kwargs)
    except FileNotFoundError:
        raise RunnerError("Docker is not installed or not on PATH. Try --dry-run to only list the steps.") from None
    if done.returncode:
        raise RunnerError(f"docker {args[0]} failed: {done.stderr.decode(errors='replace').strip()}")
    return done


def run_in_docker(repo: Path, blocks: list[Block], image: str, timeout: int) -> list[Step]:
    """Run all blocks once in a new container, which is always removed afterwards."""
    nonce = secrets.token_hex(8)
    name = f"readmerunner-{nonce}"
    try:
        # No host folders and no secrets: files go in as a tar stream.
        _docker(
            "run", "--detach", "--rm", "--init", "--name", name,
            "--user", "nobody", "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
            "--memory", "2g", "--cpus", "2", "--pids-limit", "512",
            "--env", "HOME=/tmp/home", "--env", "PIP_DISABLE_PIP_VERSION_CHECK=1",
            "--entrypoint", "sleep", image, str(timeout + 300),
        )  # fmt: skip
        with tempfile.TemporaryFile() as archive:
            _pack(repo, payload(blocks), archive)
            archive.seek(0)
            _docker("exec", "-i", name, "sh", "-c", "mkdir -p /tmp/home && tar -xf - -C /tmp", stdin=archive)

        # ~/.local/bin is where pip puts commands for a non-root user.
        script = (
            'export PATH="$HOME/.local/bin:$PATH"; cd /tmp/repo && '
            f'exec bash /tmp/rr/driver.sh /tmp/rr {nonce} "$(command -v python3)"'
        )
        with tempfile.TemporaryFile() as log:
            timed_out = False
            try:
                subprocess.run(
                    ["docker", "exec", name, "bash", "-c", script],
                    stdout=log, stderr=subprocess.STDOUT, timeout=timeout,
                )  # fmt: skip
            except subprocess.TimeoutExpired:
                timed_out = True
            log.seek(0)
            text = log.read().decode(errors="replace")
        if f"@@RR {nonce}" not in text and not timed_out:
            raise RunnerError(f"the driver did not start: {text.strip()[-500:]}")
        return parse_output(text, nonce, blocks, timed_out)
    finally:
        # Stopping the "docker exec" client would leave the command running.
        subprocess.run(["docker", "rm", "--force", name], capture_output=True, check=False)


def judge(run_once, repeat: int = 2) -> Result:
    """Run the steps; if one fails, run again to separate defects from bad luck."""
    first = Result("pass", run_once())
    failure = first.failure
    if failure is None:
        if not any(s.status == "passed" for s in first.steps):
            first.verdict = "nothing run"
    elif failure.status == "timeout":
        first.verdict = "timeout"
    elif failure.category == "network":
        first.verdict = "unstable"
    elif failure.category in NOT_A_DEFECT:
        first.verdict = "blocked"
    else:
        first.verdict = "defect"
        for _ in range(repeat - 1):
            again = Result("", run_once()).failure
            if again is None or (again.line, again.category) != (failure.line, failure.category):
                first.verdict = "unstable"
                break
    return first


def check(repo: Path, readme: Path, image: str, timeout: int, repeat: int) -> Result:
    """Check one README end to end."""
    blocks = extract(readme.read_text(encoding="utf-8", errors="replace"))
    if all(block.skip for block in blocks):
        return Result("nothing run", parse_output("", "", blocks))
    result = judge(lambda: run_in_docker(repo, blocks, image, timeout), repeat)
    result.platform = f"linux container, {image}"
    return result
