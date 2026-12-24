#!/usr/bin/env bash
# Runs inside the container: executes every planned block in ONE bash process,
# so cd, export and an activated virtualenv carry over like in a real terminal.
#
# usage: driver.sh DIR NONCE PYTHON
#   DIR/plan holds "kind index" lines; DIR/0, DIR/1, ... hold the code blocks.
#
# Results are printed as marker lines that the host parses:
#   START index offset count | END exit-code | SKIP index offset count reason | DONE
# NONCE is random, so text printed by a README command cannot look like a marker.

RR_DIR=$1 RR_NONCE=$2 RR_PY=$3
RR_OPEN="" RR_PASSED=()
set --

rr_mark() { printf '\n@@RR %s %s\n' "$RR_NONCE" "$*"; }

# Also reached when a README command calls "exit" or turns on "set -e".
trap 'RR_RC=$?; [[ -n $RR_OPEN ]] && rr_mark END "$RR_RC"; rr_mark DONE' EXIT

while read -r RR_KIND RR_ID <&3; do
  mapfile -t RR_LINES < "$RR_DIR/$RR_ID"

  if [[ $RR_KIND == python ]]; then
    rr_mark START "$RR_ID" 0 "${#RR_LINES[@]}"
    RR_OPEN=1
    # "python" and not RR_PY: use whatever the reader would get, e.g. a virtualenv.
    python "$RR_DIR/pyrun.py" "${RR_PASSED[@]}" "$RR_DIR/$RR_ID" </dev/null 2>&1 3<&-
    RR_RC=$?
    RR_OPEN=""
    rr_mark END "$RR_RC"
    [[ $RR_RC -eq 0 ]] || exit 0
    RR_PASSED+=("$RR_DIR/$RR_ID")
    continue
  fi

  RR_CMD=""
  for RR_I in "${!RR_LINES[@]}"; do
    RR_TEXT=${RR_LINES[RR_I]}
    if [[ -z $RR_CMD ]]; then
      [[ $RR_TEXT =~ ^[[:space:]]*(#.*)?$ ]] && continue # blank line or comment
      RR_FROM=$RR_I
    fi
    RR_CMD+=$RR_TEXT$'\n'

    # Keep adding lines until bash accepts the text as a complete command.
    # An unfinished heredoc only gives a warning, so any message counts.
    if ((RR_I < ${#RR_LINES[@]} - 1)); then
      [[ $RR_TEXT == *\\ ]] && continue
      if RR_MSG=$(bash -n <<<"$RR_CMD" 2>&1) && [[ -z $RR_MSG ]]; then :; else continue; fi
    fi

    RR_AT="$RR_ID $RR_FROM $((RR_I - RR_FROM + 1))"
    RR_WHY=$("$RR_PY" -I "$RR_DIR/rules.py" <<<"$RR_CMD")
    if [[ -n $RR_WHY ]]; then
      rr_mark SKIP "$RR_AT" "$RR_WHY"
      RR_CMD=""
      continue
    fi

    rr_mark START "$RR_AT"
    RR_OPEN=1
    eval "$RR_CMD" </dev/null 2>&1 3<&-
    RR_RC=$?
    RR_OPEN=""
    rr_mark END "$RR_RC"
    [[ $RR_RC -eq 0 ]] || exit 0 # later steps depend on this one, so stop here
    RR_CMD=""
  done
done 3<"$RR_DIR/plan"

# Stop servers started with "&", which would otherwise keep the output open.
RR_JOBS=$(jobs -p)
[[ -z $RR_JOBS ]] || kill $RR_JOBS 2>/dev/null
exit 0
