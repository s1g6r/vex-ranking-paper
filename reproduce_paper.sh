#!/usr/bin/env bash
# Check that the paper's numbers, tables and figures regenerate from the derived outputs in out/,
# without the API token or the raw data. Writes logs/reproduce.log. Exits non-zero on any mismatch.
#   bash reproduce_paper.sh
set -u
cd "$(dirname "$0")"
LOG=logs/reproduce.log
mkdir -p logs
{
echo "reproduce_paper.sh  $(date -Iseconds)"
echo "commit: $(git rev-parse --short HEAD 2>/dev/null || echo 'not a git checkout')"
python -c "import sys,numpy,pandas,scipy,sklearn,matplotlib;print('python',sys.version.split()[0],'numpy',numpy.__version__,'pandas',pandas.__version__,'scipy',scipy.__version__,'sklearn',sklearn.__version__,'matplotlib',matplotlib.__version__)"
fail=0

echo; echo "== 1. frozen plan and frozen code match their hashes"
head -c 3273 PLAN.md | sha256sum | awk '{print $1"  PLAN.md (first 3,273 bytes)"}'
head -1 out/freeze_hashes.txt
tail -n +2 out/freeze_hashes.txt | sha256sum -c --quiet && echo "all frozen files OK" || { echo "FROZEN FILE MISMATCH"; fail=1; }

echo; echo "== 2. numbers and tables regenerate from out/"
tmp=$(mktemp -d)
cp paper/numbers.tex paper/tab_*.tex "$tmp"/
(cd paper && python make_numbers.py > /dev/null)
for f in paper/numbers.tex paper/tab_*.tex; do
  b=$(basename "$f")
  if cmp -s "$tmp/$b" "paper/$b"; then echo "same  $b"; else echo "DIFF  $b"; fail=1; fi
done

echo; echo "== 3. figures regenerate from out/"
cp paper/figs/*.pdf "$tmp"/
(cd paper && python make_figs.py > /dev/null)
for f in paper/figs/*.pdf; do
  b=$(basename "$f")
  if cmp -s "$tmp/$b" "$f"; then echo "same  $b"; else echo "DIFF  $b"; fail=1; fi
done
rm -rf "$tmp"

echo
if [ $fail -eq 0 ]; then echo "RESULT: everything regenerated identically"; else echo "RESULT: MISMATCHES ABOVE"; fi
exit $fail
} 2>&1 | tee "$LOG"
exit "${PIPESTATUS[0]}"
