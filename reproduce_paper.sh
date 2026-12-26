#!/usr/bin/env bash
# Check that the paper's numbers, tables and figures regenerate from the derived outputs in out/,
# without the API token or the raw data. Numbers and tables must match byte for byte. Figure files depend
# on the Matplotlib/FreeType build, so when their bytes differ the text each figure draws is compared
# instead; if the reference figures are absent (the anonymous download leaves out PDFs) they are generated
# and the comparison is reported as skipped. Writes logs/reproduce.log. Exits non-zero on any mismatch.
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
FIGS="fig_partner fig_splithalf fig_elims fig_sim fig_fixes"
mkdir -p "$tmp/figs"
have_ref=1
for n in $FIGS; do [ -f "paper/figs/$n.pdf" ] || have_ref=0; done
if [ $have_ref = 1 ]; then cp paper/figs/*.pdf "$tmp/figs/" || { echo "FAILED  copying figures"; fail=1; }
else echo "reference figures not found in paper/figs (the anonymous download leaves out PDFs): generating only"; fi
mkdir -p paper/figs
(cd paper && python make_figs.py > /dev/null) || { echo "FAILED  make_figs.py"; fail=1; }
text_only=0; skipped=0
for n in $FIGS; do
  f="paper/figs/$n.pdf"; r="$tmp/figs/$n.pdf"
  if [ ! -f "$f" ]; then echo "MISSING  $n.pdf (not generated)"; fail=1
  elif [ $have_ref = 0 ]; then echo "generated, not compared  $n.pdf"; skipped=1
  elif cmp -s "$r" "$f"; then echo "same  $n.pdf"
  elif command -v pdftotext >/dev/null; then
    ta=$(pdftotext "$r" - 2>/dev/null) && tb=$(pdftotext "$f" - 2>/dev/null) \
      || { echo "FAILED  pdftotext on $n.pdf"; fail=1; continue; }
    if [ "$(echo "$ta" | tr -s ' \n')" = "$(echo "$tb" | tr -s ' \n')" ]; then
      echo "same text, different bytes (rendering only)  $n.pdf"; text_only=1
    else echo "DIFF  $n.pdf (text drawn in the figure differs)"; fail=1; fi
  else echo "bytes differ and pdftotext is not installed: not compared  $n.pdf"; skipped=1; fi
done
rm -rf "$tmp"

echo
if [ $fail -ne 0 ]; then echo "RESULT: MISMATCHES ABOVE"
elif [ $skipped = 1 ]; then echo "RESULT: hashes, numbers and tables match; figures generated but not compared"
elif [ $text_only = 1 ]; then echo "RESULT: hashes, numbers and tables match byte for byte; figures match by their text"
else echo "RESULT: everything regenerated identically"; fi
exit $fail
} 2>&1 | tee "$LOG"
exit "${PIPESTATUS[0]}"
