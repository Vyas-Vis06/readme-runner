# Study: README steps of 34 Python projects

This is the first evaluation of ReadmeRunner on real projects. It is small, and its main use was to find out
where the tool itself goes wrong.

## Method

- **Sample:** 34 well-known Python projects with a `README.md`, each pinned to one commit
  ([study/repos.txt](../study/repos.txt)). They were picked by hand, not at random.
- **Environment:** `python:3.12` image on GitHub Actions, 300 seconds per run, failures repeated once.
- **Raw results:** one JSON file per project and a summary table in [study/results](../study/results/SUMMARY.md).
- **Review:** each reported failure was compared with the README text around it. This review was done by an
  AI assistant (Claude) and has not yet been confirmed by a person.

The study was run three times. Of the 21 defects reported by the first run, only 2 pointed at a real problem in the
README (python-colorlog and sqlite-utils). In 8 cases the README had no install command that could run, and the
other 11 were false alarms of the tool. The tool was then corrected (see the last section) and run again on the
**same** projects. The thefuck and python-fire findings below only appeared after these corrections, because an
earlier false alarm had stopped the run. The numbers below are therefore optimistic. A fair estimate of accuracy
needs a new sample.

## RQ1: How often do README steps fail as written?

| Verdict | Projects |
| --- | --- |
| pass | 14 |
| defect reported | 8 |
| blocked: no install command in the README (8), or typed input needed (1) | 9 |
| nothing to run | 3 |

22 projects could be judged. Reading the 8 reports gives this picture:

| Project, README line | What happens | Review |
| --- | --- | --- |
| nvbn/thefuck, 171 | the installed release (3.32) crashes on Python 3.12, which removed the `distutils` and `imp` modules it imports; the README only asks for 3.5+ | real defect |
| borntyping/python-colorlog, 181 | the example uses `logging.config` but never imports it | real defect |
| google/python-fire, 48 | runs `hello.py`, but the README never says to save the example under that name | incomplete |
| simonw/sqlite-utils, 40 | reads `dogs.csv`, which the reader does not have | incomplete |
| Delgan/loguru, 122 | needs a newer Python, as the README says | false alarm |
| sqlfluff/sqlfluff, 111 | the linter reports problems on purpose and exits with status 1 | false alarm |
| astanin/python-tabulate, 874 | an earlier example gave the name `tabulate` another meaning | false alarm |
| prettytable/prettytable, 105 | alternative examples are run on the same table | false alarm |

So 2 of the 22 judged projects (9%) had a real defect, and 4 of 22 (18%) if incomplete examples are counted.
Half of the 8 reports were false alarms.

## RQ2: What causes the failures?

With only 2 real defects and 2 incomplete examples there is no meaningful distribution. The causes were a module
removed from a newer Python, a missing import, and two input files the reader does not have.

A more visible result is that 8 of 34 READMEs contain no install command the tool could run. They link to an
installation page, or show only an installer that a clean machine does not have, such as `uv`.

## RQ3: Would a static reference checker have found them?

| Set | Failures | Found by the static baseline |
| --- | --- | --- |
| Labelled dataset, planted defects | 8 | 2 |
| Real projects, real defects | 2 | 0 |
| Real projects, incomplete examples | 2 | 1 |

The baseline finds missing files and renamed functions. It cannot see removed options, changed arguments or
broken dependencies. It also raised one alarm of its own, on pallets/click. The baseline is simple, and a stronger static tool could
find more.

## What the first runs changed in the tool

| False alarm | Change |
| --- | --- |
| install command written inside a sentence was missed | such commands are now extracted |
| `uv add`, `conda install` and similar shown next to `pip` | skipped if the installer is not present |
| `%load_ext` in a Python block | skipped as notebook code |
| `{source_file}` as a placeholder | recognised |
| README without any install command | reported as blocked, not as a defect |
| example imported the unbuilt source folder, not the installed package | installed packages now come first |

## Limits

- The sample is small and hand-picked, and well-known projects probably have better READMEs than average.
- Only the first failure is reported, so later defects stay hidden until it is fixed.
- A "pass" means no step returned an error. The printed output is not compared with the README.
- Package indexes change, so running the study again later can give other results.
- A review by a second person would make the "real defect" and "false alarm" labels more reliable.
