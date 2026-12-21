#!/usr/bin/env bash
# Rerun the post-hoc analyses added after the freeze and check that each output file comes out
# byte-identical to the one used in the paper. The real-data steps (elims timing e2 strength league wmpr)
# need data/raw from the API download and are skipped without it; the simulation steps (sims twin) need
# only the repository. The long calibrated simulations (posthoc_sim.py twin, ~40 min on two cores) are
# skipped unless FULL=1. Writes logs/verify_posthoc.log.
# Optional arguments pick steps (elims timing e2 strength league wmpr sims twin); the log is appended to,
# so long runs can be done in parts: bash verify_posthoc.sh elims; bash verify_posthoc.sh timing e2 ...
set -u
cd "$(dirname "$0")"
S="197 190 181 173 154"
LOG=logs/verify_posthoc.log
mkdir -p logs
STEPS="${*:-elims timing e2 strength league wmpr sims twin}"
if [ ! -d data/raw ]; then
  for st in elims timing e2 strength league wmpr; do
    case " $STEPS " in *" $st "*) echo "skipping $st: needs data/raw (README part 2)";; esac
  done
  kept=""; for st in $STEPS; do case "$st" in elims|timing|e2|strength|league|wmpr) ;; *) kept="$kept $st";; esac; done
  STEPS="$kept"
fi
want () { case " $STEPS " in *" $1 "*) return 0;; *) return 1;; esac; }
{
echo; echo "verify_posthoc.sh $STEPS  $(date -Iseconds)  commit $(git rev-parse --short HEAD 2>/dev/null)"
fail=0
check () {  # check "<command>" file...
  local cmd="$1"; shift
  local tmp; tmp=$(mktemp -d)
  for f in "$@"; do cp "out/$f" "$tmp/"; done
  echo; echo "\$ $cmd"
  (cd code && eval "$cmd" > /dev/null 2>&1) || { echo "COMMAND FAILED"; fail=1; }
  for f in "$@"; do
    if cmp -s "$tmp/$f" "out/$f"; then echo "same  $f"; else echo "DIFF  $f"; fail=1; cp "$tmp/$f" "out/$f.paper"; fi
  done
  rm -rf "$tmp"
}
want elims && check "python posthoc_elims2.py build $S && python posthoc_elims2.py score $S" posthoc_elims2.json
want timing && check "python posthoc_timing.py $S" posthoc_timing.json
want e2 && check "python posthoc_e2_parent.py $S" posthoc_e2_parent.json
want strength && check "python posthoc_strength_common.py $S" posthoc_strength_common.json
want league && check "python posthoc_league_check.py $S" posthoc_league_check.json
want wmpr && check "python posthoc_wmpr_checks.py $S" posthoc_wmpr_checks.json posthoc_wmpr_checks_events.csv
want sims && check "python posthoc_sim.py decompose" posthoc_sim_decompose.csv
want sims && check "python posthoc_sim.py fixes" posthoc_sim_fixes.csv
want sims && check "python posthoc_sim.py grid" posthoc_sim_grid.csv
if ! want twin; then :
elif [ "${FULL:-0}" = 1 ]; then
  check "python posthoc_sim.py twin $S && python posthoc_sim.py twin_ext 197 2.2 2.7 3.3 4.0 && python posthoc_twin_summary.py" posthoc_twin_summary.json
else
  check "python posthoc_twin_summary.py" posthoc_twin_summary.json
  echo "(calibrated simulation rows not rerun; FULL=1 reruns them)"
fi
echo
if [ $fail -eq 0 ]; then echo "RESULT: every rerun output identical"; else echo "RESULT: DIFFERENCES ABOVE (paper versions saved as out/*.paper)"; fi
exit $fail
} 2>&1 | tee -a "$LOG"
exit "${PIPESTATUS[0]}"
