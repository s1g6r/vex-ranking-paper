# JQAS submission checklist

Submit at ScholarOne: mc.manuscriptcentral.com/dgjqas

## Files in this folder
- `manuscript_anonymous.pdf`: blind-review manuscript (12 pt, double-spaced, letter, 1-inch margins,
  figures after the text, about 220-word abstract, 6 keywords not in the title, author-year citations).
- `latex_anonymous/`: LaTeX source of the same manuscript (no names inside).
- `figures/Figure1.eps` to `Figure5.eps`: figures as separate files, in order of appearance.
- `title_page.pdf`: names, contact, funding, competing interests, data link, AI-use statement.
- `cover_letter.txt`: paste into the cover letter box.

## Do before submitting (only you can)
1. Rewrite `paper/ai_statement.tex` in your own words. Every sentence must be true. Then rebuild
   `title_page.pdf` (`pdflatex titlepage.tex`).
2. Create the GitHub repo and push. Put its URL in `paper/config.tex` (`\repoURL`).
3. Make an anonymized mirror (for example anonymous.4open.science) and put its URL in `\anonRepoURL`
   in both `paper/config.tex` and `latex_anonymous/config.tex`. Then rebuild the manuscript.
4. Check `\authorPlace` and `\authorEmail` in `paper/config.tex`.
5. Read the journal's Instructions for Authors PDF yourself (linked on the JQAS page) for anything this
   checklist misses.
6. Be able to explain every method and number in the paper; reviewers will ask, and you are the only author.

## Rebuild after edits
    cd paper
    pdflatex manuscript && bibtex manuscript && pdflatex manuscript && pdflatex manuscript
    pdflatex titlepage
    cp manuscript.pdf submission/manuscript_anonymous.pdf; cp titlepage.pdf submission/title_page.pdf
