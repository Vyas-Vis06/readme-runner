"""Turn the output of a failed step into a cause category."""

import re

# Order matters: the first match wins. pip, for example, prints "No matching
# distribution found" after a DNS failure too, so network errors come first.
CATEGORIES = [
    ("network", r"Temporary failure in name resolution|Could not resolve host|Network is unreachable"
                r"|Connection (?:timed out|refused|reset)|NewConnectionError|ReadTimeoutError|ConnectTimeout"
                r"|Max retries exceeded|\b50[0234] Server Error|rate limit"),
    ("needs-credentials", r"Authentication failed|could not read Username|Permission denied \(publickey"
                          r"|\b401\b.*(?:Unauthorized|Client Error)|(?i:api[ _-]?key|access token).*(?i:required|missing|not set|invalid|must be)"),
    ("needs-input", r"EOFError: EOF when reading a line|Input is not a terminal|not a tty|^Aborted!$|: Aborted!$"),
    ("missing-command", r"command not found"),
    ("outdated-interface", r"cannot import name|has no attribute|unexpected keyword argument"
                           r"|takes \d+ positional arguments?|missing \d+ required (?:positional|keyword-only) argument"),
    ("missing-dependency", r"ModuleNotFoundError|No module named|No matching distribution found"
                           r"|Could not find a version that satisfies"),
    ("outdated-option", r"(?i:no such option|unrecognized arguments?|unrecognized option|unknown option"
                        r"|invalid option|invalid choice|no such command)"),
    ("missing-file", r"No such file or directory|FileNotFoundError|does not appear to be a Python project"
                     r"|is not a valid editable requirement"),
    ("incomplete-example", r"NameError"),
    ("syntax", r"SyntaxError|IndentationError|syntax error"),
    ("permission", r"Permission denied|PermissionError"),
]
_COMPILED = [(name, re.compile(pattern, re.M)) for name, pattern in CATEGORIES]

# Failures that say something about the environment, not about the README.
NOT_A_DEFECT = {"network", "needs-credentials", "needs-input", "no-install-step"}

INSTALLS = re.compile(r"\b(install|add|sync)\b")


def lacks_install_step(category: str, commands: list[str]) -> bool:
    """True if something is missing but no install command was run at all.

    Many READMEs only link to an installation page. Then the example cannot work
    on a clean machine, but no written step is wrong either.
    """
    return category in ("missing-dependency", "missing-command") and not any(map(INSTALLS.search, commands))


def classify(output: str) -> str:
    """Return the cause category for the output of a failed step."""
    for name, pattern in _COMPILED:
        if pattern.search(output):
            return name
    return "other"
