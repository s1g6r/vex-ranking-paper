# Restart record

State on 28 Nov 2026 (overnight session):

- Data: all four seasons downloaded (raw API responses in `data/raw`, not in git).
- Exploration (Push Back, High Stakes): done. Plan frozen and hashed (`out/freeze_hashes.txt`).
- Confirmation: Over Under and Spin Up, all five hypotheses supported in both. Replication: Tipping Point,
  H1-H5 supported; the added defence prediction P6 failed (see RESULTS.md).
- Paper: `paper/main.tex` builds to `paper/main.pdf`; every number comes from `out/summary.json`
  through `paper/make_numbers.py`.
- Side work in `explore/` (not part of the frozen study): adaptive scheduling does not help; adjusting wins
  for the draw recovers little; most of the loss is in reducing scores to wins.

- Post-hoc checks after self-review (28 Nov, daytime): record decomposition, elimination log-loss with
  season Elo, validation of the season strength measure, official-style split-half, data appendix with
  grade mixing. All in `code/posthoc_*.py`, summarized in `out/posthoc_summary.json`, written into the
  paper (Section 5.2, Table 3, Appendices B-C). Rebuild: `cd code && python3 posthoc_summary.py && cd
  ../paper && python3 make_numbers.py && python3 make_figs.py`, then pdflatex/bibtex.

- Revision after Sathvik's review (29-30 Nov): paper reframed around prediction, decomposition demoted,
  simulator rerun with the deployable penalty, all wording fixes; see RESPONSE_TO_REVIEW.md. Rebuild the
  submission folder with `paper/make_submission.sh`.

- Second review from Sathvik (30 Nov): strict-timing E5, separated chronological split, parent-event
  grouping, AWP calibration fix, WMPR pseudo-inverse fix, sample/bootstrap wording, strength-check labels,
  reproduction path (README, analyze5.py, DATA_MANIFEST.tsv, requirements.txt, logs/), Figure 3 interval,
  decomposition figure removed. See RESPONSE_TO_REVIEW.md. Not done: parent-event clustering for E2.

Held for Sagar (not done by Claude):

1. Write the "Use of AI tools" section in your own words, fill in your email, affiliation and the
   repository URL, and check the competing-interests line (it says you compete in V5RC).
2. Create the GitHub repository and push (only the files tracked here are vital; data and logs stay out).
3. Re-implement or at least step through the core analysis yourself (`code/real.py`, `code/vexlib.py`)
   so you can explain every choice; the paper is only yours if you can defend it.
4. Pick the journal (main target: Journal of Quantitative Analysis in Sports) and check its format,
   fees and AI policy.
5. Ask a statistics professor to read it before submission. If the email asks them a question, it goes to
   Sathvik first.

Next scientific step if wanted: hold out Tipping Point (2021-22, season 154) as a third confirmation
season for any new rule proposed after the freeze.
