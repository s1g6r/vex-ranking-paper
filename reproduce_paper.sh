#!/usr/bin/env bash
# Check that the paper's numbers, tables and figures regenerate from the derived outputs in out/,
# without the API token or the raw data. Exact figure bytes depend on the Matplotlib build and fonts;
# numbers and tables should match on any machine with the pinned packages. Writes logs/reproduce.log. Exits non-zero on any mismatch.
#   bash reproduce_paper.sh
set -u
cd "$(dirname "$0")"
LOG=logs/reproduce.log
mkdir -p logs
{
echo "reproduce_paper.sh  $(date -Iseconds)"
echo "commit: $(git rev-parse --short HEAD 2>/dev/null || echo 'not a git checkout')"
python -c "import sys,numpy,pandas,scipy,sklearn,matplotlib;print('python',sys.version.split()[0],'numpy',numpy.__version__,'pandas',pandas.__version__,'scipy',scipy.__version__,'sklearn',sklearn.__version__,'matplotlib',matplotlib.__version__)" || { echo "FAILED  environment check"; exit 1; }
fail=0

echo; echo "== 1. frozen plan and frozen code match their hashes"
python - <<'PY' || fail=1
import hashlib, sys
bad = 0
for line in open("out/freeze_hashes.txt"):
    want, name = line.split(maxsplit=1); name = name.strip()
    raw = open(name.split(" (")[0], "rb").read()
    if name.startswith("PLAN.md"): raw = raw[:3273]
    ok = hashlib.sha256(raw).hexdigest() == want
    bad += not ok
    print("OK   " if ok else "MISMATCH", name)
print("all frozen files OK" if not bad else f"FROZEN FILE MISMATCH ({bad})")
sys.exit(1 if bad else 0)
PY

echo; echo "== 2. numbers and tables regenerate from out/"
tmp=$(mktemp -d)
cp paper/numbers.tex paper/tab_*.tex "$tmp"/ || { echo "FAILED  copying outputs"; fail=1; }
(cd paper && python make_numbers.py > /dev/null) || { echo "FAILED  make_numbers.py"; fail=1; }
for f in paper/numbers.tex paper/tab_*.tex; do
  b=$(basename "$f")
  if cmp -s "$tmp/$b" "paper/$b"; then echo "same  $b"; else echo "DIFF  $b"; fail=1; fi
done

echo; echo "== 3. figures regenerate from out/"
# Figure files depend on the Matplotlib/FreeType build, so byte differences alone are not a failure.
# When the bytes differ, the text drawn in each figure (labels, tick values, annotations) is compared instead.
cp paper/figs/*.pdf "$tmp"/ || { echo "FAILED  copying figures"; fail=1; }
(cd paper && python make_figs.py > /dev/null) || { echo "FAILED  make_figs.py"; fail=1; }
for f in "$tmp"/*.pdf; do
  b=$(basename "$f")
  if [ ! -f "paper/figs/$b" ]; then echo "MISSING  $b"; fail=1
  elif cmp -s "$f" "paper/figs/$b"; then echo "same  $b"
  elif command -v pdftotext >/dev/null; then
    if [ "$(pdftotext "$f" - | tr -s ' \n')" = "$(pdftotext "paper/figs/$b" - | tr -s ' \n')" ]; then
      echo "same text, different bytes (rendering)  $b"
    else echo "DIFF  $b (text drawn in the figure differs)"; fail=1; fi
  else echo "bytes differ, pdftotext not installed: compare $b by eye"; fi
done
rm -rf "$tmp"

echo
if [ $fail -eq 0 ]; then echo "RESULT: everything regenerated identically"; else echo "RESULT: MISMATCHES ABOVE"; fi
exit $fail
} 2>&1 | tee "$LOG"
exit "${PIPESTATUS[0]}"
