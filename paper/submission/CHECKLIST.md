# JQAS submission checklist

Submit at ScholarOne: mc.manuscriptcentral.com/dgjqas

## Files in this folder
- `manuscript_anonymous.pdf`: blind-review manuscript (12 pt, double-spaced, letter, 1-inch margins,
  figures after the text, about 220-word abstract, 6 keywords not in the title, author-year citations).
- `latex_anonymous/`: LaTeX source of the same manuscript (no names inside).
- `figures/Figure1.eps` to `Figure5.eps`: figures as separate files, in order of appearance.
- `title_page.pdf`: names, contact, funding, competing interests, data link, AI-use statement.
- `cover_letter.txt`: paste into the cover letter box.

## Do before submitting (only you can), in this order
1. **ORCID and address:** put them in `paper/config.tex` (`\authorORCID`, `\authorAddress`), or send
   them to Claude to fill in.
2. **Anonymous copy of the repo:** anonymous.4open.science, log in with GitHub, anonymize
   `s1g6r/vex-ranking-paper`. Terms to hide: Sagar, Raut, s1g6r, rs1g6r, sagarraut1024, Naperville,
   Arachnid, Sathvik, Loke. Expiry at least 6 months. Put the link in `\anonRepoURL`, then run
   `paper/make_submission.sh` (the anonymous manuscript prints a placeholder until then).
3. **Optional DOI:** connect the repo to Zenodo (zenodo.org, log in with GitHub, switch the repo on, make a
   GitHub release). Add the DOI to the data availability statement.
4. **Your read-through** of `paper/review.pdf`; if you rewrite or check things yourself, update the AI
   statement to say so (it is in `paper/ai_statement.tex`, the Methods line in `paper/main.tex`, and
   `declarations_draft.md`).
5. **Sathvik's final look.**
6. **Declarations template:** download it from the JQAS journal page, fill it from
   `declarations_draft.md`, keep it identical to the manuscript.
7. **Email the Editor-in-Chief about AI use** (draft in the chat) and wait for a response; follow up
   after about a week if needed. No reply is not a yes. The small fixes can be done while waiting.
8. **Submit** at https://mc.manuscriptcentral.com/dgjqas: upload the manuscript LaTeX source
   (`latex_anonymous/`) and its PDF (`manuscript_anonymous.pdf`), the title page, Figures 1-5 (EPS),
   the cover letter and the declarations form. Enter JEL codes Z20, C52, C15 and MSC codes 62F07, 62J07,
   62P99. Suggesting up to four reviewers is optional.

Already done to match the instructions: double-anonymized manuscript; sentence-case title and headings;
running head under 75 characters; abstract under 250 words in one paragraph; 6 lowercase keywords;
appendices before the references with tables numbered B.1; table footnotes lettered; no "above/below"
location phrases; no issue numbers in references; ethics and informed-consent sentence in the Data
section; figures as separate EPS files named by number; word, table and figure counts on the title page.

## Rebuild after edits
    cd paper
    pdflatex manuscript && bibtex manuscript && pdflatex manuscript && pdflatex manuscript
    pdflatex titlepage
    cp manuscript.pdf submission/manuscript_anonymous.pdf; cp titlepage.pdf submission/title_page.pdf
