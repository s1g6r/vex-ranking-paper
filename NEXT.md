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

Held for Sagar (not done by Claude):

1. Write the "Use of AI tools" section in your own words, and fill in your email and affiliation.
2. Create the GitHub repository and push (only the files tracked here are vital; data and logs stay out).
3. Re-implement or at least step through the core analysis yourself (`code/real.py`, `code/vexlib.py`)
   so you can explain every choice; the paper is only yours if you can defend it.
4. Pick the journal (main target: Journal of Quantitative Analysis in Sports) and check its format,
   fees and AI policy.
5. Ask a statistics professor to read it before submission. If the email asks them a question, it goes to
   Sathvik first.

Next scientific step if wanted: hold out Tipping Point (2021-22, season 154) as a third confirmation
season for any new rule proposed after the freeze.
