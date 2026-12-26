#!/bin/sh
# Rebuild the JQAS submission folder from the current sources.
set -e
cd "$(dirname "$0")"
# start from clean auxiliary files so cross-references and figure numbers settle from scratch
rm -f manuscript.aux manuscript.bbl manuscript.blg manuscript.log manuscript.out manuscript.fff manuscript.lof manuscript.ttt manuscript.lot titlepage.aux titlepage.log
for f in manuscript titlepage; do
  pdflatex -interaction=nonstopmode $f.tex >/dev/null; [ $f = manuscript ] && bibtex $f >/dev/null || true
  # rerun until LaTeX stops asking (at most 5 more passes)
  for k in 1 2 3 4 5; do
    pdflatex -interaction=nonstopmode $f.tex >/dev/null
    grep -q "Rerun to get" $f.log || break
  done
done
if grep -q "There were undefined references\|Rerun to get" manuscript.log; then echo "manuscript has unresolved references"; exit 1; fi
cp manuscript.pdf submission/manuscript_anonymous.pdf; cp titlepage.pdf submission/title_page.pdf
rm -f submission/figures/*.eps
i=1
for f in $(grep -o 'figs/fig_[a-z]*\.pdf' main.tex); do pdftops -eps $f submission/figures/Figure$i.eps; i=$((i+1)); done

# anonymous LaTeX source: same text, but its config carries only the anonymous repository link
L=submission/latex_anonymous
mkdir -p "$L/figs"
cp main.tex manuscript.tex numbers.tex tab_*.tex refs.bib manuscript.bbl ai_statement.tex $L/
rm -f $L/figs/*; cp figs/*.pdf $L/figs/
anon=$(sed -n 's/^\\newcommand{\\anonRepoURL}{\(.*\)}$/\1/p' config.tex)
cat > $L/config.tex <<CFG
% Anonymous-review config: no author details.
\\newcommand{\\authorName}{}
\\newcommand{\\authorPlace}{}
\\newcommand{\\authorEmail}{}
\\newcommand{\\repoURL}{}
\\newcommand{\\anonRepoURL}{$anon}
CFG

# compile the bundled source on its own and check it shows the same text as the submitted PDF
tmp=$(mktemp -d); cp -r $L/. "$tmp"/
(cd "$tmp" && for k in 1 2; do pdflatex -interaction=nonstopmode manuscript.tex >/dev/null || true; done)
pdftotext submission/manuscript_anonymous.pdf "$tmp/a.txt"; pdftotext "$tmp/manuscript.pdf" "$tmp/b.txt"
if cmp -s "$tmp/a.txt" "$tmp/b.txt"; then echo "bundled anonymous source builds the same text"; else echo "BUNDLED SOURCE TEXT DIFFERS"; rm -rf "$tmp"; exit 1; fi
rm -rf "$tmp"
(cd submission && rm -f latex_anonymous.zip && zip -qr latex_anonymous.zip latex_anonymous)
case "$anon" in \[*) echo "NOTE: anonymous repository link is still a placeholder";; esac
echo "submission rebuilt: $(ls submission/figures | wc -l) figures"
