"""Extract runnable installation and usage blocks, with line numbers, from a README."""

import re
from dataclasses import dataclass

from markdown_it import MarkdownIt

from .rules import python_skip_reason

# Headings that mark an installation or usage section. Subsections inherit this.
RELEVANT = re.compile(
    r"\b(install(ation|ing)?|set ?up|getting started|get started|quick ?start|usage|using|use|"
    r"running|run|examples?|how to|build(ing)?|requirements|basics?|tutorial)\b",
    re.IGNORECASE,
)
# Sections aimed at maintainers, or that undo the installation.
IRRELEVANT = re.compile(
    r"\b(uninstall\w*|contribut\w*|develop(ment|ing|ers?)|changelog|release\w*|licen[sc]e|tests?|testing)\b",
    re.IGNORECASE,
)
OTHER_OS = re.compile(r"\b(windows|mac ?os|os ?x|homebrew|powershell)\b", re.IGNORECASE)
LINUX = re.compile(r"\b(linux|unix|ubuntu|debian)\b", re.IGNORECASE)

SHELL_LANGS = {"bash", "sh", "shell", "zsh", "console", "terminal", "shell-session", "shellsession", "sh-session"}
PYTHON_LANGS = {"python", "py", "python3", "pycon", "python-repl"}
WINDOWS_LANGS = {"powershell", "ps1", "pwsh", "cmd", "bat", "batch", "dos"}
# An unlabelled block counts as shell only if it clearly starts with a command.
LOOKS_LIKE_SHELL = re.compile(r"\s*(\$ |pip3? |python3? |git clone |uv |pipx |conda )")
# Install commands are often written inside a sentence instead of a code block.
INLINE_INSTALL = re.compile(r"(\$ )?((python3? -m )?pip3? install \S.*)")

SHELL_PROMPT = re.compile(r"^\s*(?:\([\w.-]+\)\s*)?[$%] ")  # "$ ", "(venv) $ "
PYTHON_PROMPT = re.compile(r"^\s*(>>>|\.\.\.)( |$)")


@dataclass
class Block:
    """One code block. `code` keeps one text line per README line."""

    line: int  # 1-based README line of the first line of code
    kind: str  # "shell" or "python"
    code: str
    skip: str = ""  # reason, if the whole block must not be run


def _keep_shell_input(lines: list[str]) -> list[str]:
    """In a console transcript keep typed commands and blank out their output."""
    if not any(SHELL_PROMPT.match(line) for line in lines):
        return lines
    kept, typing = [], False
    for line in lines:
        if SHELL_PROMPT.match(line):
            text, typing = SHELL_PROMPT.sub("", line), True
        elif typing and (line.startswith("> ") or kept[-1].endswith("\\")):
            text = line.removeprefix("> ")  # bash shows "> " while a command is unfinished
        else:
            text, typing = "", False  # output: blanked, not removed, so line numbers stay right
        kept.append(text)
    return kept


def _keep_python_input(lines: list[str]) -> list[str]:
    """In a >>> transcript keep typed code and blank out the printed results."""
    if not any(line.lstrip().startswith(">>>") for line in lines):
        return lines
    return [PYTHON_PROMPT.sub("", line) if PYTHON_PROMPT.match(line) else "" for line in lines]


def _language(info: str) -> str:
    """'```{.python} title=x' and '```python title=x' both give 'python'."""
    words = re.split(r"[\s,{}]+", info.strip().lower())
    return next((word.lstrip(".") for word in words if word), "")


def _is_relevant(headings: dict[int, str]) -> bool:
    titles = headings.values()
    return any(RELEVANT.search(t) for t in titles) and not any(IRRELEVANT.search(t) for t in titles)


def _inline_installs(token, source: list[str]) -> list[Block]:
    """Find `pip install x` commands written inside a paragraph."""
    found = []
    first, end = token.map
    for child in token.children:
        command = INLINE_INSTALL.fullmatch(child.content) if child.type == "code_inline" else None
        if command:
            line = next((n for n in range(first, end) if child.content in source[n]), first)
            found.append(Block(line + 1, "shell", command[2]))
    return found


def extract(markdown: str) -> list[Block]:
    """Return the shell and Python blocks of installation and usage sections, in order."""
    tokens = MarkdownIt("commonmark").parse(markdown)
    headings: dict[int, str] = {}  # heading level -> title, for the current position
    seen_title = False
    source = markdown.splitlines()
    blocks: list[Block] = []

    for i, token in enumerate(tokens):
        if token.type == "heading_open":
            level, title = int(token.tag[1]), tokens[i + 1].content
            headings = {lvl: text for lvl, text in headings.items() if lvl < level}
            # The first H1 is the project name ("Use-case Runner"), not a section.
            if level == 1 and not seen_title:
                seen_title = True
            else:
                headings[level] = title
            continue

        if not _is_relevant(headings):
            continue
        if token.type == "inline" and tokens[i - 1].type != "heading_open":
            blocks += _inline_installs(token, source)
        if token.type not in ("fence", "code_block"):
            continue

        lang = _language(token.info)
        lines = token.content.splitlines()
        # A fence's first code line is one below the ``` line; map is 0-based.
        line = token.map[0] + (2 if token.type == "fence" else 1)

        if lang in WINDOWS_LANGS:
            blocks.append(Block(line, "shell", token.content, "other platform"))
            continue
        if lang in PYTHON_LANGS or (not lang and token.content.lstrip().startswith(">>>")):
            kind, lines = "python", _keep_python_input(lines)
        elif lang in SHELL_LANGS or (not lang and LOOKS_LIKE_SHELL.match(token.content)):
            kind, lines = "shell", _keep_shell_input(lines)
        else:
            continue  # output samples, config files, other languages

        code = "\n".join(lines)
        if not code.strip():
            continue
        section = " / ".join(headings.values())
        if OTHER_OS.search(section) and not LINUX.search(section):
            skip = "other platform"
        else:
            skip = python_skip_reason(code) if kind == "python" else ""
        blocks.append(Block(line, kind, code, skip))
    return blocks
