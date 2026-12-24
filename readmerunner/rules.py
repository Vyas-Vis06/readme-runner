"""Rules that decide which steps must NOT be run, and why.

This file is standalone (standard library only) because it is used twice:
the parser imports it on the host, and driver.sh runs it inside the container
to check each shell command after bash has split the block into commands.
"""

import re
import shutil
import sys

# Text a reader is expected to replace before running the step.
PLACEHOLDER = re.compile(
    r"<your[\w .-]*>"                   # <your-token>
    r"|\byour[_-]?(?:api|access|secret|auth|own|user|project|repo|file|token|password|key)[\w-]*"
    r"|/?path/to/"
    r"|\bx{4,}\b"
    r"|\bsk-\.\.\.",
    re.IGNORECASE,
)
# In shell, <word> with no spaces is a placeholder; a redirect is "< file".
# Not used for Python, where "<div>" is an ordinary string.
SHELL_PLACEHOLDER = re.compile(r"<[A-Za-z][\w.:/-]*>|(?<!\$)\{\w+\}|\[(?:options|OPTIONS|args|ARGS)\]")

SHELL_RULES = [
    ("needs root", re.compile(r"(?:^|[;&|]\s*)\s*(?:sudo|su|apt|apt-get|yum|dnf|apk|pacman|zypper)\s", re.M)),
    ("other platform", re.compile(r"(?:^|[;&|]\s*)\s*(?:brew|port|choco|scoop|winget|pkg|snap|emerge|nix-env|guix|yay|paru|crew)\s", re.M)),
    ("needs Docker", re.compile(r"(?:^|[;&|]\s*)\s*(?:docker|docker-compose|podman)\s", re.M)),
]

# READMEs offer these next to pip. A clean machine lacks them, which is a choice
# the reader makes and not a README fault, so they run only if already installed.
ALTERNATIVE_TOOL = re.compile(r"(?:^|[;&|]\s*)\s*(uv|uvx|conda|mamba|pipx|pipenv|poetry|pdm|rye|hatch|pixi)\s", re.M)
# "%load_ext x" and "!pip install x" only work in a notebook.
NOTEBOOK = re.compile(r"^\s*[%!]{1,2}[a-z]\w*", re.M)


def shell_skip_reason(command: str) -> str:
    """Return why a shell command should be skipped, or '' to run it."""
    if PLACEHOLDER.search(command) or SHELL_PLACEHOLDER.search(command):
        return "needs user-specific value"
    for reason, pattern in SHELL_RULES:
        if pattern.search(command):
            return reason
    tool = ALTERNATIVE_TOOL.search(command)
    if tool and not shutil.which(tool[1]):
        return f"needs {tool[1]}"
    return ""


def python_skip_reason(code: str) -> str:
    """Return why a Python block should be skipped, or '' to run it."""
    if NOTEBOOK.search(code):
        return "needs a notebook"
    return "needs user-specific value" if PLACEHOLDER.search(code) else ""


if __name__ == "__main__":
    # Called by driver.sh: the command arrives on stdin, the reason goes to stdout.
    print(shell_skip_reason(sys.stdin.read()), end="")
