# How ReadmeRunner works

This document explains the code, file by file, and the reason behind each main decision.

## The path of one check

```text
README.md
   |  parser.py      find install/usage blocks and their line numbers
   |  rules.py       mark blocks that must not be run
   v
list of blocks
   |  runner.py      start a locked-down container, copy the project in
   v
driver.sh            inside the container: split blocks into commands, run them in one shell
   |  pyrun.py       inside the container: run one Python block
   v
marked output
   |  runner.py      turn the output into steps
   |  classify.py    find the cause of the failed step
   |  runner.py      repeat in a new container and decide the verdict
   v
report.py            terminal text, JSON, GitHub annotation
```

`cli.py` connects these parts, and `static_check.py` is a separate baseline used only for comparison.

## Parser (`parser.py`)

The README is parsed with `markdown-it-py`, which gives the source position of every element. For each
heading the parser remembers its parent headings, so "From source" under "Installation" counts as an
installation section. The project title is ignored, because a project called "Use this" is not a usage section.
Sections about contributing, testing, releasing or uninstalling are left out.

What is taken from a relevant section:

- code blocks marked as shell or Python;
- unmarked blocks that start with a well-known command such as `pip` or with a `$` prompt;
- `pip install ...` commands written inside a sentence, which is very common in short READMEs.

Many blocks are transcripts that mix typed commands with their output. In those, prompts are removed and
output lines are **blanked, not deleted**. The number of lines stays the same, so line numbers stay correct.

## Skip rules (`rules.py`)

Some steps cannot be judged automatically. Running them would only create false alarms, so they are skipped
with a reason:

| Reason | Example |
| --- | --- |
| needs user-specific value | `export TOKEN=<your-token>` |
| needs root | `sudo apt-get install jq` |
| other platform | `brew install jq`, PowerShell blocks, a section named "Windows" |
| needs Docker | `docker run app` |
| needs uv, needs conda, ... | an alternative installer that a clean machine does not have |
| needs a notebook | `%load_ext dotenv` |

This file uses only the standard library because it also runs inside the container. There, each command is
checked separately, so one `sudo` line does not hide the rest of its block.

## Driver (`driver.sh` and `pyrun.py`)

All blocks run in **one** bash process. A `cd`, an `export` or an activated virtual environment therefore stays
in effect for later blocks, as it does for a real reader.

A block is split into commands by asking bash itself: lines are added until `bash -n` accepts the text without
any message. This handles line continuations, `if` blocks and heredocs without a home-made shell parser.

The driver stops at the first failing command. Later steps depend on earlier ones, so continuing would report
one defect many times.

Results are printed as marker lines containing a random number that is new for every run. A README command
cannot produce a fake marker by accident.

Python blocks share their names, so an example can use an `import` from the block above it. Earlier blocks are
replayed silently before the current one. Their side effects happen again, which is a known limit. Blocks are
padded with empty lines, so a Python traceback shows the README line number directly. Installed packages are
found before the project folder, because a reader who ran `pip install x` uses the installed `x`.

## Container (`runner.py`)

README commands are untrusted input. The container therefore has:

- no host folders: the project is copied in as a tar stream;
- no secrets: `.env` files and `.git/config` (which can contain a CI token) are never copied;
- an unprivileged user, no Linux capabilities and no way to gain privileges;
- limits on memory, processors, number of processes and time.

It does have network access, because `pip install` needs it. The container is removed after every run, also
after a timeout or an error. There is no option to run steps directly on the host.

## Causes (`classify.py`)

The output of the failed step is compared with a list of known error messages. The order matters: `pip` prints
"No matching distribution found" when the network is down too, so network errors are checked first.

| Cause | Typical message |
| --- | --- |
| `missing-dependency` | `ModuleNotFoundError`, no matching distribution |
| `missing-command` | command not found |
| `missing-file` | no such file or directory |
| `outdated-option` | unrecognized arguments, no such option |
| `outdated-interface` | cannot import name, unexpected keyword argument |
| `incomplete-example` | `NameError` |
| `syntax`, `permission` | syntax error, permission denied |
| `other` | anything else |
| `network`, `needs-credentials`, `needs-input`, `no-install-step` | not counted as README defects |

## Verdicts

| Verdict | Meaning | Exit status |
| --- | --- | --- |
| pass | every step that could run worked | 0 |
| defect | the same step failed with the same cause in every run | 1 |
| unstable | the failure did not repeat, or it was a network error | 0 |
| blocked | needs credentials or typed input, or the README has no install command | 0 |
| timeout | a step did not finish in time, often because it starts a server | 0 |
| nothing run | no step could be run | 0 |

Exit status 2 means that the check itself could not run, for example because Docker is missing.

## How it is tested

1. **Unit tests** (`tests/`) cover the parser, skip rules, causes, verdicts, secret filtering and the static
   baseline. The driver is run with the local bash on small harmless blocks. Docker is not needed.
2. **Labelled dataset** (`dataset/`) holds small projects whose defect was planted on purpose, so the correct
   verdict, line and cause are known. `dataset/evaluate.py` runs all of them in Docker and fails on any mismatch.
3. **Action test**: CI uses `action.yml` on a working and a broken project, and on this repository's own README.
4. **Study** (`study/`) runs the tool on real projects. See [STUDY.md](STUDY.md).
