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
0. **Ask the editor first** (Sathvik's advice): De Gruyter requires AI disclosure but excludes
   AI-generated papers, so send the Editor-in-Chief the accurate contribution description and ask how
   the policy applies before submitting.
1. **AI disclosure, in your own words, in three places that must agree:** `paper/ai_statement.tex`
   (title page), one or two sentences in the Methods (JQAS: if AI was used in design or methodology,
   name the tool and its purpose in Methods), and the declarations template. Every sentence must be true.
2. **Repository:** create the GitHub repo and push. Put its URL in `paper/config.tex` (`\repoURL`).
   Optional but good: connect it to Zenodo to get a DOI (JQAS asks for a persistent identifier for data).
3. **Anonymized mirror** (for example anonymous.4open.science) and put its URL in `\anonRepoURL` in
   `paper/config.tex`. Then run `paper/make_submission.sh`.
4. **Title page:** fill in `\authorAddress` (JQAS wants street, city, postal code and country for the
   corresponding author) and, if you have one, `\authorORCID` in `paper/config.tex`.
5. **Declarations template:** download "Template for Ethical and Legal Declarations JQAS" from the
   journal page, fill it from `declarations_draft.md`, and upload it.
6. **ScholarOne form fields:** JEL and MSC codes are required. Suggested: JEL Z20 (sports economics),
   C52 (model evaluation and selection), C15 (simulation methods); MSC 62F07 (ranking and selection),
   62J07 (ridge regression), 62P99 (applications of statistics). You may also suggest up to four
   reviewers from other institutions, and name any to exclude.
7. **Email:** JQAS prefers an institutional email; a personal one is allowed (it only affects open-access
   discounts, and there is no fee unless you choose open access after acceptance).
8. Read the Instructions for Authors PDF once yourself:
   degruyterbrill.com/publication/journal_key/JQAS/downloadAsset/JQAS_Instructions%20for%20Authors.pdf
9. Be able to explain every method and number in the paper; reviewers will ask, and you are the only author.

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
