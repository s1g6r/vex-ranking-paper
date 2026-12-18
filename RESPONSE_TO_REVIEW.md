# Response to the third review (1 Dec 2026)

**Push Back wording and uncertainty.** The paper now says no ratio "on the tested grid, extended through
4.0" reproduces the observed agreement, and that we do not claim none exists beyond it. Uncertainty:
- Simulated agreement at r = 4.0 is 0.800 with a Monte Carlo SE of 0.001, still rising slowly.
- Observed agreement is 0.810 with an SE of 0.002 over events.
- The gap is about four standard errors.

**WMPR framing.** Results now say that no single score-based rating was best in every season. What holds
in every season is that score-based ratings add information the rank lacks.

**1. Partner-regression uncertainty** (`code/posthoc_e2_parent.py`). Same rows, outcome, demeaning and
regression as frozen E2.
- The event-division bootstrap is computed from summed X'X and X'y per resampled unit. With the same seed
  and draws it reproduces the frozen intervals exactly; the script asserts this.
- Resampling parent events instead (all divisions kept together):
  - 17-32 parents per season have several divisions, holding 9-13% of rows.
  - The bootstrap SE changes by a factor of 0.97-1.07.
  - The lowest interval bound moves from 0.89 to 0.86 (Tipping Point: 0.887-1.092 becomes 0.864-1.100
    at 400 reps).
- Every interval stays far above 0.5, so the inference does not change. The paper reports this and
  names repeated-team dependence as a separate, unaddressed issue.

**2. Reviewed version and history.**
- Attached is a git bundle with the full history: commit 4974ef9 and everything after it. Use
  `git clone vex-ranking-paper.bundle`.
- `VERIFICATION.md` separates three things:
  - the frozen-analysis reproduction (`logs/analyze5.log`);
  - byte-for-byte reruns of every post-hoc analysis from raw data or simulation code
    (`verify_posthoc.sh`, `logs/verify_posthoc.log`), including the calibrated simulations;
  - regeneration of all numbers, tables and figures from the derived outputs, with no token
    (`reproduce_paper.sh`, `logs/reproduce.log`).
- Figure PDFs are now written without timestamps, so they compare byte for byte.
- The public repository is still to come.

**3. WMPR numerical checks** (`code/posthoc_wmpr_checks.py`, all 6,084 real events with 12+ teams and
20+ matches, plus 400 simulated events).
- Every match graph was connected (one group of teams).
- At the 1e-10 cutoff, the effective rank equals n - 1 except in 10 events. Those have extra
  exactly-zero directions (fewer matches than teams, or two teams always on the same alliance), all below
  1e-16 relative.
- Zero eigenvalues are at most 3e-15 of the largest. The smallest genuine eigenvalue is at least 2e-7.
- Cutoffs of 1e-8 and 1e-12 give identical penalties and ratings in every event; 1e-6 differs in one
  Tipping Point event, whose smallest real eigenvalue is about 2e-7.
- With NumPy's default cutoff, the penalty hit its 0.25 floor in 20-26% of real events and the top eight
  changed in 33-40%.
- Per-event tolerance, rank, eigenvalues and penalties are in `out/posthoc_wmpr_checks_events.csv`.

**4. Leagues** (`code/posthoc_league_check.py`).
- The API's event_type field is empty for every event in all five seasons, so there is no league flag
  to check against.
- As a proxy: 83-96% of name-screened events span more than a week. Most disagreements are one-day
  league finals, skills-only events or cancelled events.
- Removing targets flagged by either screen gives a partner/own ratio of 0.96-1.05.
- The paper keeps "name-based screen" and says it may miss or misclassify a few events.
- The data manifest and timeline stay with the release.

---

# Response to the second review (30 Nov 2026)

Thanks for running the code. Everything below was done on the full data in the workspace, not only the
snapshot. New outputs: `out/posthoc_timing.json`, `out/posthoc_strength_common.json`, rerun
`out/posthoc_twin_summary.json`, `out/posthoc_sim_*.csv`, `out/posthoc_elims2.json`. Run logs and package
versions are in `logs/`. All 13 frozen files still match their hashes; nothing frozen was edited.

**1. Strict timing for next-event prediction.** Done (`code/posthoc_timing.py`). Frozen E5 pairs are kept
only when source end date < target start date; same-day ends and unknown dates are dropped. This removes
0.8-3.9% of pairs per season (at most 1,340 pairs and 119 teams; almost all are overlaps, no unknown dates,
no same-parent pairs). The ridge-minus-rank difference for next-event rank is 0.041-0.085 on the strict
sample against 0.041-0.084 frozen, every team-bootstrap interval above zero (lowest bound 0.031). The frozen
result stays in Table 3 as run; the strict rows are added and marked post hoc, and the text now says only the
strict version supports a prospective reading.

**2. Separated chronological split.** Done. Each season is cut at the median start date of its target
parent events; training uses only events that ended before the cutoff, testing only events that started on
or after it, crossing events are dropped (1-3% of matches), and all divisions of a parent event stay on one
side. The code asserts latest training end < earliest test start (e.g. Push Back: train ends 2026-01-16,
test starts 2026-01-17). Logistic models are fit on training rows only. Rank 0.473-0.575 vs ridge OPR
0.424-0.544 log-loss; gain 0.025-0.063, parent-event bootstrap lower bound at least 0.014. Also added:
folds and bootstrap grouped by parent event instead of event-division: gain 0.029-0.062 (lower bound
0.022).

**3. AWP calibration.** You were right. Fixed with alpha = Phi^-1(p) sqrt(1 + 2 beta^2 r^2)
(`posthoc_sim.awp_alpha`); p = 0 now gives no AWP at all instead of clipping to 0.5%, and there is no upper
clip. Simulated AWP rates now match each season's observed mean within 0.04 percentage points. The grid
now runs 0.3-1.8, so Tipping Point's direct r (0.470) is inside it, and the summary code
(`code/posthoc_twin_summary.py`, the missing writer) raises an error instead of clipping. Results: official
4.4-5.2 of the true top eight, ridge OPR 5.1-6.5, gain 0.7-1.4 teams, oracle vs estimated at most 0.01.
One real change: with the corrected rate, the agreement-matched scenario has no solution for Push Back.
Its observed agreement is 0.81, and the model never gets above 0.80 even when the grid is extended to
r = 4.0. The old match only worked because the inflated, strength-linked AWP rate made the simulated
official order agree more with ridge OPR. The paper now says Push Back has only the direct scenario and
treats this as another sign that the simulated levels are scenario results. The fixed-alpha illustrative
runs are now described with their actual rates (about 8% at r = 0.7, 16% at r = 1.3). The frozen twin
scripts had the same error; their outputs are not used in the paper and are left as frozen.

**4. WMPR mismatch.** Found the cause. The signed design has a null space (adding a constant to every team
changes nothing), so D'D is singular, and WMPR's penalty estimate used `np.linalg.pinv` with NumPy's
default cutoff (1e-15 relative). The zero eigenvalue comes out around 1e-14 in floating point, so whether
it is cut depends on the BLAS build. On my machine it was kept, which made the estimated strength variance
negative and clipped the penalty to 0.25; on yours it was cut. My rerun reproduced my CSV exactly, which is
why I had not seen it. With an explicit cutoff (rcond 1e-10, hermitian), my rerun now gives your numbers
exactly: 5.213333 and 6.071667. The same pseudo-inverse was in the real-data margin model
(`posthoc_decompose.margin_fit`), used for real-data WMPR and the exploratory split, so both were rerun:
- Real-data WMPR now beats ridge OPR in Push Back and Over Under and is worse in the other three seasons,
  each difference 0.007-0.015 log-loss with an interval excluding zero. The paper says that instead of
  "about as good in two seasons".
- The exploratory split's draw share moved from 19-21% to 13-25%. It is now Appendix C text only.
Ridge OPR, CCWM and the frozen analyses do not use this pseudo-inverse; your parity and reproduction
checks on them stand.

**5. Samples and bootstraps.** Section 4.4 now states the two rules: accuracy comparisons drop tied
matches and tied predictions (6,973-13,888 matches); probability models drop tied matches but keep tied
predictions (7,373-14,707). Table 4 has the probability-model N. E5 intervals are described as team
bootstraps, as the plan specifies; Table 3's caption says so. The frozen procedure is unchanged.

**6. Strength sensitivities.** Text and Table 4 now say these fits use win rate rebuilt from scores, and
separate the three changes (`code/posthoc_strength_common.py`):
- Outcome only (original strength, same rows, published vs rebuilt win rate): moves the ratio by at
  most 0.04.
- Estimator only (rows eligible under both measures, same outcome): original 0.86-1.13, strictly earlier
  0.92-1.10.
The aligned check is now called a count-reconciled subset, with your caveat. The table also has a block
with the frozen published-record outcome: all targets, leagues removed, count-reconciled.

**7. Reproduction path.**
- README rewritten. It separates "rebuild the paper from derived outputs" (no token) from "download and
  reanalyze", and has a command table mapping every output to its script and its place in the paper.
- `code/analyze5.py` runs the frozen `analyze.py` on five seasons without its four-season diagnostic PNGs
  (none are used in the paper); `analyze.py` itself is unchanged.
- `code/posthoc_twin_summary.py` is the writer for the twin summary. Run on the old rows, it reproduces the
  old JSON exactly.
- The split-half parquet files the figures need are now included.
- `DATA_MANIFEST.tsv` lists all 16,448 raw API files with size, SHA-256 and save time.
- `requirements.txt` and `logs/sim_env.txt` record versions.
- The per-event simulation rows (23 MB) are not in the zip; they regenerate exactly from fixed seeds, and
  the per-grid-point means are in the summary JSON.
- The manifest's save times also let me state the timeline more exactly in Section 4.6. The plan was
  committed at 20:33 while the Over Under download (19:54-21:44) was still running, before any held-out
  analysis. The Tipping Point addendum was committed 8 seconds before that season's first file was saved.
- Public history: the GitHub repo will carry the full history. I have to create it myself; I have not
  done that yet.

**8. Figures.** Figure 3 now draws the ridge OPR interval. The stacked decomposition figure is removed, and
the exploratory split moved out of Results into Appendix C as text only. The paper has five figures; the
blind manuscript is 34 pages.

**Remaining scope.** Parent-event grouping is now done for the elimination models. Not done: parent-event
clustering for the E2 partner regression, and verifying leagues against metadata. The paper calls the
league screen name-based.

---

# Response to the pre-submission review (29 Nov 2026)

Thanks for the detailed review. Every point below was acted on or answered. New analyses are labeled in
the paper as added after the plan was frozen. Code for each is in `code/posthoc_*.py`; outputs in `out/`.
Page and section numbers refer to the new review copy (`paper/review.pdf`, 20 pages).

## Summary of what changed

- The paper now leads with the predictive result. New title: "What the Ranking Misses: Partner Luck and
  Score-Based Ratings in VEX Robotics Qualification". The abstract and conclusion use your suggested
  framing, adapted.
- The variance decomposition is out of the abstract, introduction and conclusion. It is now a short
  exploratory subsection (5.8) that says what is wrong with it and draws no conclusion from it.
- The simulator now uses the deployable penalty estimator. Results barely move (at most 0.01 teams).
- New checks: leagues, strictly prior strength and Elo, a tuned win-only baseline, WMPR, chronological
  validation, paired intervals, coefficients in win-rate units, aligned-record E2, event-level balance.

## Point by point

**1. Variance decomposition.** Agreed on all three problems. In particular, my simulation check used the
same component definitions as the estimator, so it could not test whether the definitions form a
partition. The numbers are removed from the headline. Section 5.8 and Appendix C now state the average-
strength baseline issue, the covariance problem, the Spearman-Brown assumption, and the proper estimand
(g_i = E_S E[W_i | i, S] with the law of total variance), which we have not implemented.

**2. Partner analysis.**
- Coefficients now reported in win-rate units with event-clustered SEs, predictor SDs and IQR effects
  (new Table 2). Own strength: 11-16 points per IQR; mean partner: 4-5; mean opponent: 5-7. The draw's
  SD is 0.62-0.68 of the own-strength SD. So "per unit equal" no longer reads as "equal in practice".
- Causal language narrowed: the partner coefficient is the association of assigned measured partner
  strength, read causally only as far as the schedule is unrelated to strength; the own coefficient is
  not causal (Section 4.2).
- H1 is described as "above 0.5", explicitly not an equivalence test (Section 5.2, Figure 1 caption).
- Schedule check: now "did not detect a strength-related draw". Per-event z: mean -0.04 to 0.01, SD
  1.06-1.09, |z| > 2 in 5.4-7.0% of events. Opponent and missing-strength balance reported (Appendix B).
- Equal-attenuation argument now states its conditions. The 20+ appearance restriction (68-76% of
  teams) is described as selection or measurement error, with no stronger claim (Appendix D).
- Outcome/exposure alignment: E2 restricted to team-events whose published record equals the record
  rebuilt from scores (81-89%) gives a ratio of 0.95-1.05.

**3. Time and preregistration.**
- "Known before the event's results" replaced by "estimated without using the target event's scores";
  the text says the measure is not prospective.
- Strictly prior strength (source events ended before the target started): ratio 0.92-1.10 on the
  300-event samples. Elo now uses the same strict rule; log-loss changed by under 0.006.
- Conclusion rewritten so only the frozen endpoints get confirmatory status. "All fifteen tests passed"
  replaced: H1-H4 passed in all three held-out seasons; H5 is a non-rejection diagnostic; P6 failed.
- Section 4.6 now says this is an internal freeze, not a public preregistration, on past seasons, and
  gives the commit timeline (US Central): exploration seasons downloaded 17:50-17:52 on 27 Nov; Over
  Under downloaded 19:54; plan committed 20:33; Spin Up downloaded 21:45; results committed 23:06 and
  00:44; Tipping Point addendum committed 00:45 on 28 Nov before its download. The contaminated
  randomization check was found and fixed during exploration, before the freeze (it is in the first
  committed ledger).

**4. Simulation.**
- Deployable penalty: rerun everything (`code/posthoc_sim.py`). Official ranking seeds 4.6-5.7 of the true
  top 8; ridge OPR 5.3-6.9; the oracle penalty changes this by at most 0.01.
- Two calibrations are now called sensitivity scenarios, not an interval; the failed event-level validity
  check is in Section 4.5 and Appendix A.
- Paired Monte Carlo SEs on Figures 4-5 and in the text.
- Information-loss claim: added a win-only logistic rating on the signed design, with its penalty tuned in
  its favor, plus WMPR. The win-only rating does worse than the official order (4.7 / 5.2 vs 5.0 / 5.6);
  ridge OPR adds 1.0 / 1.1 teams (SE about 0.05). The claim is now explicitly limited to the simulated
  setting.
- Top-16 reported for 32-team events. Policy language softened ("leaves the seeding formula unchanged,
  although a rating that selectors use could still change behavior"; balanced partners and Swiss limited
  to the variants tested).

**5. Prediction comparisons.**
- Published rank, average Win Points, raw win rate and the official-style order are named separately; the
  official-style order is described as an approximation that omits AWP, AP and the second-high-score tiebreak.
- Tied predicted sums: excluded, stated in Section 4.4.
- Paired event-bootstrap CIs for log-loss and Brier increments, including Elo + ridge (Table 4).
- Chronological check (first half of season's events to fit, second half to test): same ordering.
- Next-event difference CIs now in Table 3.
- Split-half ridge re-estimates its penalty in each half (it did already; now stated).

**6. Data and implementation.**
- Coverage wording: "we queried every V5RC event listed ... the analyses use event-divisions with usable
  match records"; API base URL and download dates given.
- Full flow table (Table 6) including the elimination waterfall: downloaded -> at target events -> not tied ->
  all four rated -> no method gives equal sums.
- 0-0 matches: 0-6% have a start time versus 89-97% of all qualification matches; described as an
  exclusion rule.
- Records: 81-88% of published records equal those rebuilt from scores; see the aligned E2 check above.
- Leagues: 67-105 per season, 1-4% of E2 targets. Without them: ratio 0.96-1.05, elimination gain 1.6-3.6.
- Ridge objective written out, including the shrinkage target, residual df, and the rule when the
  corrected variance is not positive. CCWM and WMPR written as different designs.
- Grade is labeled a download-time proxy.

**7. JQAS fit and presentation.** Literature claim narrowed to extending Lim et al. to VEX with this
evaluation design. E-codes defined in Section 3. Figure 1 caption states 0.5 is the frozen threshold and 1 a
reference; Figure 3 caption describes its interval. The blinded manuscript is 33 pages double-spaced; the
review copy is 20.

## Not done

- A properly defined variance decomposition (left as exploratory instead).
- Parent-event or league-level clustering beyond event-level bootstrap; a repeated-team dependence analysis.
- Season-specific registration grades (only download-time grade is available).
- Uncertainty for the "in ranking places" counterfactual (it is labeled exploratory).


## Fourth review (Sathvik with Codex, 12 Dec 2026, commit 99f85fc)

Reviewer found the 194 simulation rows and all six tables reproduce exactly. Changes made:

1. Figure numbers in the anonymous PDF read D.1-D.5 because endfloat placed them after Appendix D,
   where the figure counter had been redefined. Removed the figure counter change (there are no appendix
   figures); appendix tables keep A.1/B.1 numbering. The anonymous PDF now shows Figures 1-5.
2. `make_submission.sh` now writes the anonymous bundle's own `config.tex` (anonymous link only, every
   author macro empty), starts from clean auxiliary files, reruns LaTeX until references settle, stops on
   unresolved references, and compiles the bundled source on its own to check it gives the same text.
3. `reproduce_paper.sh` now compares the plan hash (Python hashlib, no `sha256sum --quiet`), and fails
   when a generator, copy or the environment check fails. Tested in a throwaway copy: a changed first byte
   of PLAN.md and a deliberately failing generator both give exit 1; a clean run gives exit 0. The script
   notes that exact figure bytes depend on the Matplotlib build and fonts.
4. Gardner reference now cites the linked PDF's own version: V4.0, 5 June 2015.
5. Missing end dates: the strict-timing code no longer falls back to the start date. New
   `code/posthoc_date_check.py` (out/posthoc_date_check.json) shows no event in any of the five seasons
   is missing a start or end date, and none ends before it starts, so the fallback was never used.
   posthoc_timing.json and posthoc_elims2.json rerun byte for byte after the change.
6. Cleanup: stray brace in refs.bib removed; review copy now gives the public repo link; Figure 1's
   right-side label and axis label no longer clip; title page fits on one page.

AI-use wording: the author chose a brief statement over the reviewer's fuller version (commit 3e5c92d).
Length (18 Dec): the exploratory split in Appendix C is cut to a two-sentence note pointing to its code in
the repository, so the paper no longer reports its numbers. The WMPR numerical checks that shared that
paragraph are kept as their own paragraph.
