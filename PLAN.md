# Plan: how much of a VEX qualification ranking is the robot?

Status: FROZEN 2026-11-27 ~20:40 CT, after exploration on Push Back (197) and High Stakes (190) and
before any analysis of Over Under (181) or Spin Up (173). SHA-256 of this file is recorded in
RESULTS.md. Any later change gets a new version and says what had been seen.

## Question

In VEX V5RC qualification, partners and opponents are drawn at random and teams are ranked mainly by
average Win Points (rule T13). How well does that ranking identify the strongest teams, how much of it
is decided by who you were paired with, and does a score-based rating do better?

## Data

VEX Events API v2, every V5RC event in the season that published qualification matches.
Exploration: 197, 190. Confirmation: 181, 173 (analysed once, with the code as frozen here).
Qualification matches with a 0-0 score are dropped as placeholders. Ratings use every qualification
appearance; official rankings come from the API rankings table.

## Fixed analysis choices (chosen in exploration)

- Main comparator rating: ridge OPR, lambda = residual variance / noise-corrected true-strength
  variance, clipped to [0.25, 50]. (OPR and CCWM reported too; CCWM was weaker in both exploration seasons.)
- Target events for E2/E3: event-divisions with >= 24 ranked teams or level Signature/Regional/State/
  National/World, and >= 12 teams and >= 20 qualification matches.
- Season strength for E2: ridge team ratings on within-event z-scored alliance scores, fitted with the
  target event left out (damping 1.0). A team counts as "known" with >= 6 outside alliance appearances.
- Code: `code/` at the state hashed in RESULTS.md.

## Confirmatory hypotheses (each tested separately in 181 and 173)

| ID | Measure | Supported if | If not supported |
| --- | --- | --- | --- |
| H1 | E2 partner coefficient / own coefficient, event-cluster bootstrap 95% CI | CI lower bound > 0.5 | Report as non-replication; partner-luck claim limited to exploration seasons |
| H2 | E3 elimination accuracy, ridge OPR minus official rank, same matches, event-cluster bootstrap | CI lower bound > 0 | Paper claims only that rankings are noisy, not that ratings do better |
| H3 | E5 next-event rank: Spearman(ridge OPR now, rank pct next) minus Spearman(rank pct now, rank pct next), team bootstrap | CI lower bound > 0 | Same as H2 |
| H4 | E7 split-half: median full-event reliability of ridge OPR minus that of win rate | > 0, and ridge OPR more reproducible in > 50% of events | Report |
| H5 | Randomisation check: observed own-vs-partner correlation against relabelled schedules, pooled z | abs(z) < 3 | E2 is not a clean natural experiment for that season; report E2 as associational |

Descriptive (no hypothesis): E1 noise level; E4 simulated seeding accuracy at the direct and the
agreement-matched noise level; E6 simulated fixes.

## Known limits, stated in advance

- E4 depends on the simulator. Per-event twins failed the validity check in exploration (simulated and
  observed agreement did not track across events), so E4 is reported as a range, not a point estimate.
- E3 elimination alliances are chosen by teams, partly using the official ranking.
- Strength is treated as constant within an event and, for E2, within a season.
