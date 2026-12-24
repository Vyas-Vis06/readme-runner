# ReadmeRunner

ReadmeRunner tests a README the way a new user experiences it. It takes the installation and usage steps,
runs them **exactly as written** in a fresh Docker container, and reports the first step that fails, with its
line number and a cause.

It does not guess or repair. A repaired step would hide the mistake that the maintainer needs to know about.

```text
ok   README.md:6  python convert.py 10
FAIL README.md:7  python convert.py 10 --verbose  [outdated-option]

First failing step: README.md:7
Last lines of its output:
  | usage: convert.py [-h] [--log-level LOG_LEVEL] km
  | convert.py: error: unrecognized arguments: --verbose

Verdict: defect (linux container, python:3.12)
```

## Why

Nothing in a normal build checks the commands in a README. They break silently when a dependency is renamed,
an option is removed, a file moves or a function changes. The person who finds out is the new user, who cannot
tell whether the mistake is in the instructions or on their own machine.

## Installation

You need Python 3.10 or newer. Docker is needed to run steps, but not to list them.
Clone this repository, open a terminal in its folder and run:

```bash
pip install .
```

## Usage

List the steps that would be run, without running anything:

```bash
readmerunner dataset/outdated-option --dry-run
```

Check a project. This needs Docker:

```bash
readmerunner <project-folder>
```

Look for missing files and names without running anything (the baseline used for comparison):

```bash
readmerunner dataset/missing-file --static
```

See all options, such as `--timeout`, `--image`, `--repeat` and `--json`:

```bash
readmerunner --help
```

The exit status is 0 if no defect was found, 1 if the README has a defect and 2 if the check could not run.

## In GitHub Actions

Add this file to a repository as `.github/workflows/readme.yml`. A broken step then fails the workflow and is
shown on its README line.

```yaml
name: README
on: [push, pull_request]
permissions:
  contents: read
jobs:
  readme:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v6
      - uses: Vyas-Vis06/readme-runner@main
```

## What it does, in short

1. **Extract** shell and Python steps from installation and usage sections, keeping their line numbers.
2. **Skip** what cannot be judged, with a reason: secrets and placeholders, `sudo`, other operating systems,
   alternative installers.
3. **Run** the rest in order in one shell session, inside a container without host folders, secrets or root.
4. **Classify** the first failure, for example `missing-dependency`, `missing-file` or `outdated-option`.
5. **Repeat** in a new container. Only a failure that happens again is called a defect.

[docs/HOW_IT_WORKS.md](docs/HOW_IT_WORKS.md) explains every part and the reasons behind it.

## Results

- **Labelled dataset:** 13 small projects with a known answer, run in Docker on every push. The tool must get
  every verdict, line and cause right, or CI fails.
- **Real projects:** 34 well-known Python projects were checked. 8 failures were reported: 2 real defects,
  2 incomplete examples and 4 false alarms. [docs/STUDY.md](docs/STUDY.md) has the details.

## Project layout

| Path | Content |
| --- | --- |
| `readmerunner/` | the tool |
| `tests/` | unit tests, no Docker needed: `python -m unittest discover -s tests` |
| `dataset/` | labelled projects and `evaluate.py` |
| `study/` | project list, study script and raw results |
| `docs/` | explanation of the code, and the study report |
| `action.yml` | the GitHub Action |
| `.github/workflows/` | CI and the study workflow |

## Branches

| Branch | Purpose |
| --- | --- |
| `main` | finished, tested version |
| `dev` | where finished features are combined and tested first |
| `feat/...` | one branch per piece of work: `parser`, `classifier`, `runner`, `dataset`, `ci`, `study`, `docs`, `platform` |
| `study-results` | written automatically by the study workflow |

Commit messages start with their type: `feat:`, `fix:`, `docs:`, `ci:`, `chore:`.

## Limits

- Only Python projects on Linux, and only Markdown READMEs.
- A command that returns a non-zero status on purpose, such as a linter that finds problems, looks like a failure.
- Examples that are alternatives to each other are still run one after the other in the same session.
- A container is a strong barrier but not a perfect one. For READMEs you do not trust, prefer a CI machine to
  your own computer.
