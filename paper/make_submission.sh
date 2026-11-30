#!/bin/sh
# Rebuild the JQAS submission folder from the current sources.
set -e
cd "$(dirname "$0")"
for f in manuscript titlepage; do
  pdflatex -interaction=nonstopmode $f.tex >/dev/null; [ $f = manuscript ] && bibtex $f >/dev/null || true
  pdflatex -interaction=nonstopmode $f.tex >/dev/null; pdflatex -interaction=nonstopmode $f.tex >/dev/null
done
cp manuscript.pdf submission/manuscript_anonymous.pdf; cp titlepage.pdf submission/title_page.pdf
rm -f submission/figures/*.eps
i=1
for f in $(grep -o 'figs/fig_[a-z]*\.pdf' main.tex); do pdftops -eps $f submission/figures/Figure$i.eps; i=$((i+1)); done
L=submission/latex_anonymous
cp main.tex manuscript.tex numbers.tex tab_*.tex refs.bib manuscript.bbl $L/
rm -f $L/figs/*; cp figs/*.pdf $L/figs/
echo "submission rebuilt: $(ls submission/figures | wc -l) figures"
