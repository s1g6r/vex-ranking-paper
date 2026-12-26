# Results ledger

Every number here comes from `out/summary.json` (real data) or the named `out/sim_*.csv` (simulation).
Newest entries first.

## 2026-12-25: outside reproduction on a second machine

An outside rerun on a Mac (fresh clone, Python 3.13) matched the frozen hashes, numbers and all six tables
byte for byte, the figures pixel for pixel, all 194 simulation rows, and the calibrated summary; across the
206,176 calibrated rows only the fitted penalty `lam_hat` differed, by at most 2.6e-12. It found that
`out/posthoc_precise_sim.csv` had replicate 0 of seeds 1 and 2 swapped (the file had been assembled by hand
from printed output). `posthoc_precise.py` now writes each row with its seed and replicate, the file was
regenerated from it, and the pooled figures used in the paper (mean 0.91, range 0.56-1.32) are unchanged.

## 2026-11-28: replication season, Tipping Point (154), frozen code

Prediction P6 and the replication were added to PLAN.md (addendum v1.1) and committed before the data were
downloaded. Code hashes checked before the run (`out/freeze_check_154.txt`, 13 of 13 OK; PLAN.md differs from
its frozen hash only by the appended addendum, and its first part still hashes to 519ca133...7fd56).
847 event-divisions, 43,702 qualification matches; median 28 teams, 6.1 matches per team; median
signal-to-noise 0.47, the noisiest of the five seasons.

| Test | Result | Verdict |
| --- | --- | --- |
| H1 partner / own effect | 0.99 (0.89-1.09); 553 events, 18,462 teams | supported |
| H2 ridge OPR minus rank on eliminations | 72.8% vs 70.9%, +1.9 pts (1.0-2.9), 6,973 matches | supported |
| H3 next-event rank | 0.323 vs 0.283, difference 0.041 (0.032-0.050) | supported |
| H4 reproducibility | reliability 0.54 vs 0.40; 79% of events | supported |
| H5 schedule random | z = -1.24 | supported |
| P6 CCWM at least as good as ridge OPR | 71.7% vs 72.8% (CCWM 1.1 pts behind) | not supported |

P6 failing means the defense explanation for CCWM's weaker showing is not supported; the paper now says
CCWM was never more accurate than ridge OPR in any season, including this defense-heavy game, and offers
the extra-noise explanation as the alternative. Teams with >= 20 outside appearances: 0.82 (0.69-0.95).

## 2026-11-28: confirmation season 2, Spin Up (173), frozen code

Freeze hashes checked before the run (`out/freeze_check_173.txt`, all 14 OK). 1,172 event-divisions,
59,718 qualification matches; median 28 teams, 6.1 matches per team.

| Hypothesis | Result | Verdict |
| --- | --- | --- |
| H1 partner / own effect, CI lower bound > 0.5 | 1.05 (0.98-1.12); 800 events, 27,668 teams | supported |
| H2 ridge OPR minus rank on eliminations, CI > 0 | 76.5% vs 73.0%, +3.5 pts (2.8-4.2), 9,886 matches | supported |
| H3 ridge OPR beats rank pct at predicting next-event rank | 0.374 vs 0.290, difference 0.084 (0.077-0.092) | supported |
| H4 ridge OPR more reproducible | reliability 0.69 vs 0.43, median difference 0.25; 91% of events | supported |
| H5 schedule random, abs(z) < 3 | z = -0.11 | supported |

All ten confirmation tests (five hypotheses, two seasons) passed. Teams with >= 20 outside appearances:
0.99 (0.91-1.06). Simulated true top 8 seeded top 8: official 4.9-5.1, ridge OPR 6.0-6.2.

Post-hoc (after freeze, descriptive, `out/schedule_places.csv`): in events of 24+ teams the draw alone
moves a team's expected rank by about 4.5-4.7 places (median team), 10 places for one team in ten; 5.7 of
the 8 teams expected top 8 on own strength stay expected top 8 once the draw is included.

## 2026-11-27: confirmation season 1, Over Under (181), frozen code

Run once with the code and plan hashed at freeze (`sha256sum -c out/freeze_hashes.txt` passed before the
run). 1,355 event-divisions, 78,669 qualification matches; median 31 teams, 6.1 matches per team.

| Hypothesis | Result | Verdict |
| --- | --- | --- |
| H1 partner / own effect, CI lower bound > 0.5 | 0.97 (0.92-1.03); 991 events, 35,790 teams | supported |
| H2 ridge OPR minus rank on eliminations, CI > 0 | 76.7% vs 75.0%, +1.7 pts (0.9-2.4), 12,544 matches | supported |
| H3 ridge OPR beats rank pct at predicting next-event rank | 0.376 vs 0.332, difference 0.044 (0.038-0.051) | supported |
| H4 ridge OPR more reproducible | reliability 0.64 vs 0.45, median difference 0.19; 84% of events | supported |
| H5 schedule random, abs(z) < 3 | z = 0.01 | supported |

Also: teams with >= 20 outside appearances, ratio 0.89 (0.82-0.96); CCWM equal to ridge OPR on
eliminations (76.7%); simulated true top 8 seeded top 8, official 4.7, ridge OPR 5.5 (direct and matched
noise level coincide, 0.61); best team misses the top 8 in 17% of simulated events.

## 2026-11-27: plan frozen

`PLAN.md` frozen before any analysis of seasons 181 and 173. Hashes of the plan and every script at
freeze time: `out/freeze_hashes.txt` (PLAN.md sha256 519ca133...7fd56).

Seen before freezing: everything below, plus a look at 15 Push Back events earlier the same day.
Seasons 181 and 173 were downloaded (raw API responses only) but not parsed or analyzed.

## 2026-11-27: exploration, Push Back (197) and High Stakes (190)

Data: 1,539 and 1,462 event-divisions with usable qualification data; 90,980 and 84,192 qualification
matches; median event 29 teams, 7 matches per team.

| Exp | Measure | Push Back | High Stakes |
| --- | --- | --- | --- |
| E1 | Noise-corrected signal-to-noise (median, IQR) | 0.66 (0.52-0.82) | 0.78 (0.61-0.93) |
| E1 | Share of win-rate spread above pure match noise (median event) | 0.44 | 0.39 |
| E2 | Partner effect / own effect on win rate (95% CI); 1,084 and 1,040 events | 1.00 (0.96-1.05) | 0.96 (0.91-1.02) |
| E2 | Same, teams with >= 20 outside appearances | 0.94 (0.89-1.00) | 0.90 (0.83-0.96) |
| E2 | Mean-opponent effect / own effect | -2.04 | -2.12 |
| E2 | Randomisation check z (observed vs relabelled schedules) | -0.45 | -0.51 |
| E3 | Elimination matches called right: official rank / ridge OPR (n) | 79.0% / 81.0% (13,888) | 75.6% / 78.5% (13,115) |
| E3 | Ridge OPR minus rank (95% CI) | +2.0 pts (1.4-2.6) | +2.9 pts (2.3-3.6) |
| E3 | CCWM minus rank | +1.7 pts | +1.5 pts |
| E5 | Predicting next-event ridge OPR: rank pct / ridge OPR (Spearman) | 0.40 / 0.49 | 0.41 / 0.52 |
| E5 | Predicting next-event rank: rank pct / ridge OPR | 0.35 / 0.41 | 0.34 / 0.42 |
| E7 | Half-vs-half Spearman: win rate / ridge OPR (median event) | 0.31 / 0.47 | 0.30 / 0.53 |
| E7 | Full-event reliability: win rate / ridge OPR | 0.48 / 0.64 | 0.46 / 0.69 |
| E7 | Events where ridge OPR is more reproducible | 82% | 91% |
| E3b | Official top 8 vs ridge OPR top 8, mean overlap (events >= 24 teams) | 5.8 of 8 | 5.5 of 8 |
| E4 | Simulated true top 8 seeded top 8, official (direct / matched noise) | 4.8 / 5.7 | 5.1 / 5.2 |
| E4 | Same, ridge OPR | 5.7 / 6.9 | 6.0 / 6.2 |
| E4 | Chance the best team is not seeded top 8 (direct / matched) | 15% / 4% | 10% / 10% |

Retained failures and corrections:

- Per-event simulated twins failed their validity check: across events, simulated and observed
  rank-vs-OPR agreement were uncorrelated (r = -0.04, Push Back partial data), and observed agreement
  fell as estimated noise level rose. Per-event noise estimates are too noisy to drive event-level
  twins. Replaced by one season-level calibration matched to observed agreement (`twin_matched.py`).
  E4 is reported as a range between the direct and the matched noise level.
- First randomisation check used full-season ratings and showed partners more alike than chance
  (z = 7.5). Cause: ratings that include the event share that event's match noise between partners.
  Redone with leave-one-event-out ratings: z = -0.45 and -0.51.
- Simulated fix "pair strong with weak" made the ranking worse (4.5 to 3.1 of the true top 8 at
  SNR 0.55, 8 matches): equal alliances turn every match into a coin flip. Kept in the record.
- A simulated defense component removes most of ridge OPR's advantage over CCWM and the ranking
  (`out/sim_defense.csv`); in real data OPR still beat CCWM in both seasons.

Simulated fixes (32 teams, 8 matches; `out/sim_fixes.csv`), true top 8 seeded top 8, at noise 0.7 / 1.3:
today's rule 5.1 / 5.6; Swiss-style second half 5.1 / 5.8; win points with OPR tiebreak 5.2 / 5.7;
rank by ridge OPR 5.9 / 6.8; pair strong with weak 3.3 / 4.2. Each extra 2 matches adds about 0.2.

## Post-hoc checks after self-review (28 Nov 2026)

Added after a referee-style read of the draft. None of these were in the frozen plan; the frozen
results stay the headline. Every check run is listed. Code: `code/posthoc_*.py`; numbers in
`out/posthoc_summary.json`.

1. What a record is made of (`posthoc_decompose.py`). Share of the spread in win rate at an event
   (mean over events with 24+ teams): own strength 46 / 44 / 41 / 39 / 34 %, partners and opponents
   21 / 20 / 20 / 20 / 19 %, match noise 33 / 36 / 39 / 40 / 47 % (PB / HS / OU / SU / TP).
   Own share = split-half reliability of win rate; draw share from a margin model; noise = remainder.
   Checked on 1,200 simulated events: own share understated by about 5 points, draw share within 1.
   First version took the noise share from the model too; it understated own strength by about 7-8
   points (ridge ratings are shrunk), so it was replaced. A moment-matched rescaling was also tried
   and did not help.
2. Eliminations with probabilities (`posthoc_elims.py`). Cross-validated log-loss, folds grouped by
   event. Adding ridge OPR to the rank lowers log-loss by 0.034-0.063 per match (z 20-35, event
   clustered). Adding the rank to ridge OPR changes little. Chronological Elo (K = 64, chosen on Push
   Back quals only): before the event it is worse than the rank; after the event's quals it is about
   as good as ridge OPR; pre-event Elo plus in-event ridge OPR beats ridge OPR alone in every season.
3. Season strength measure (`posthoc_strength.py`). Simulated seasons with a true ratio of 1 (24
   seasons: plain, regions, strong regions with little travel, regions plus improvement): the E2
   pipeline recovered 1.00-1.01 on average in every setting. Real data, sample of up to 300 events per
   season: event-intercept model, earlier-events-only strength, and unknown teams dropped all give
   ratios near 1. On the same 300-event samples the original measure gives 0.95-1.16 (Push Back's sample
   happens to run high: 1.16 against 1.00 on all events); event-intercept model 0.99-1.07; earlier events only
   0.91-1.12; unknown teams dropped 0.82-1.18 across the three measures.
4. Fairer split-half (`posthoc_splithalf.py`). Official-style order per half (win points, then losing
   alliance score, then high score; AWP and autonomous bonus not recoverable): median half-vs-half
   Spearman 0.25-0.33, barely above raw win rate; ridge OPR 0.37-0.53 and more reproducible in 77-89%
   of events.
5. Data appendix (`posthoc_datacount.py`, `fetch_teams.py`). Filter counts per season. About 27-31%
   of teams are listed as middle school and 41-45% of E2 events mix grades. On single-grade events the
   partner ratio is 0.94-1.00 and the record split is close to the full result.

## Second review pass (28 Nov 2026, afternoon)

- References checked against publisher or arXiv pages: Devriesere et al. (EJOR 324(1):1-21, 2025),
  Holzmeister and Johannesson (J. Sports Econ. 26(8):953-975, 2025), Lim et al. (arXiv:1810.05763, 2018
  FRC Houston and Detroit championships). Added Teng, Chiang and Lim (arXiv:2207.12956).
- Replaced the Wikipedia citation: the Guinness record (2018) is for the VEX World Championship event,
  now cited to Guinness directly. T13 now cites the Push Back manual (a data season); the order
  is the same in the Override manual. The unsourced "minimum of six matches" claim was removed.
- Table 1 and the cleaning table now connect (rows for the 8+ team, 10+ match event-divisions).
- Explained why the simulation figures use 0.7 and 1.2-1.3 (direct estimates 0.47-0.78; agreement-
  matched 0.61-1.67).
- Why restricting to teams with 20+ outside appearances lowers the ratio (0.82-0.99): in 12 simulated
  seasons with a true ratio of one, the same restriction gave 0.91 on average (0.56-1.32), so the drop
  comes from the restriction itself (`code/posthoc_precise.py`, `out/posthoc_precise_sim.csv`; the
  seed labels of the first four rows may be swapped between seeds 1 and 2, as two runs shared a log).
- Abstract cut to under 250 words.

## Revision after outside review (29-30 Nov 2026)

Main numbers:

- Simulator with the deployable penalty (`posthoc_sim.py`): official 4.6-5.7 of the true top 8, ridge OPR
  5.3-6.9; oracle penalty differs by at most 0.01. Win-only tuned rating 4.7 / 5.2 vs official 5.0 / 5.6
  vs ridge OPR 5.9 / 6.7 (SNR 0.7 / 1.3). Pair strong with weak: -1.5 to -1.6 teams.
- Partner regression in win-rate units (`posthoc_partner.py`): IQR effects own 11-16 pts, partner 4-5,
  opponent 5-7; draw SD / own SD 0.62-0.68. 20+ appearance subset keeps 68-76% of teams.
- Strictly prior strength (`posthoc_strength.py`, VARIANTS=past_strict): ratio 0.92-1.10.
- Elimination prediction (`posthoc_elims2.py`): strict pre-event Elo changed log-loss by < 0.006;
  Elo + ridge beats ridge by 0.010-0.032 (paired lower bound 0.007); chronological split keeps the
  ordering; WMPR log-loss 0.416-0.561 (about ridge OPR in two seasons, worse in three).
- Audit (`posthoc_audit.py`): leagues 67-105 events per season, 1-4% of E2 targets; without them ratio
  0.96-1.05, elimination gain 1.6-3.6 pts. 0-0 matches: 0-6% have a start time (89-97% of all quals do).
  Published records equal rebuilt in 81-88% of team-events; aligned-only E2 ratio 0.95-1.05
  (`posthoc_aligned.py`). Per-event randomization z: mean -0.04 to 0.01, SD 1.06-1.09.
- Decomposition demoted to exploratory (Section 5.8): its simulation "truth" used the estimator's own
  component definitions, so the check could not validate the partition.

## Second outside review (30 Nov 2026)

Main numbers:

- E5 with source end < target start (`posthoc_timing.py`): removes 0.8-3.9% of pairs; ridge-minus-rank
  difference for next-event rank 0.041-0.085 (frozen 0.041-0.084), lowest interval bound 0.031.
- Separated chronological split (cutoff at median start; train ends before, test starts after, crossing
  events dropped, 1-3% of matches): rank 0.473-0.575 vs ridge OPR 0.424-0.544 log-loss; gain 0.025-0.063.
  Parent-event grouped CV and bootstrap: gain 0.029-0.062 (lower bound 0.022).
- AWP intercept corrected in the calibrated simulations; rates match observed within 0.04 points. Official
  4.4-5.2, ridge OPR 5.1-6.5, gain 0.7-1.4; oracle within 0.01. Agreement-matched scenario has no solution
  for Push Back (observed 0.81, model maximum 0.80 at r = 4.0); matched r 0.64-1.23 in the other four.
- WMPR pseudo-inverse used NumPy's default cutoff on a singular matrix (BLAS-dependent). Fixed with an
  explicit cutoff; simulation now gives 5.213 / 6.072 (as the reviewer's machine did). Real-data WMPR
  log-loss 0.403-0.553: better than ridge OPR in Push Back and Over Under, worse in three. Exploratory split
  draw share now 13-25%.
- Strength checks: outcome definition alone moves the ratio by at most 0.04; common eligible rows give
  0.86-1.13 (original) and 0.92-1.10 (strictly earlier).

## Third outside review (1 Dec 2026)

- E2 with parent-event bootstrap: SE changes by a factor of 0.97-1.07; lowest bound 0.89 -> 0.86. Inference
  unchanged.
- WMPR cutoff checks on 6,084 real events: null eigenvalues <= 3e-15, smallest genuine >= 2e-7; cutoffs
  1e-12 to 1e-8 identical; NumPy default floored the penalty in 20-26% of events.
- League screen: event_type empty in the API; 83-96% of name-screened events span more than a week;
  removing either screen gives 0.96-1.05.
- Push Back agreement: simulated 0.800 (MC SE 0.001) at r = 4.0 vs observed 0.810 (SE 0.002).
- Every post-hoc output reruns byte for byte (logs/verify_posthoc.log); the paper regenerates byte for
  byte from out/ (logs/reproduce.log).
