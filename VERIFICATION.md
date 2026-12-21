# What has been verified, and how

Three kinds of check, which verify different things. The frozen-analysis reproduction (A) does not by
itself verify the post-hoc analyses (B); each needs its own rerun.

## A. Frozen analysis (E2, E3, E5, E7, schedule check)

- `out/freeze_hashes.txt`: SHA-256 of the frozen plan and the 13 frozen files. `reproduce_paper.sh`
  checks them; none of those files has changed since the freeze.
- `code/analyze5.py` reruns the frozen `analyze.py` on all five seasons from the per-team and per-match
  outputs. The rerun reproduced `out/summary.json` byte for byte (`logs/analyze5.log`, commit 081d06b).
- Not rerun from the raw API download in this check: `real.py`, `build_dataset.py`, `calibrate.py`.
  Their outputs are the frozen inputs above.

## B. Post-hoc analyses (added after the freeze; labeled post hoc in the paper)

`verify_posthoc.sh` reruns each from the raw data or the simulation code and compares the output file
byte for byte with the one the paper uses. Log: `logs/verify_posthoc.log`.

| Analysis | Script | Output |
|---|---|---|
| Probability models, WMPR, strict Elo | `posthoc_elims2.py` | `posthoc_elims2.json` |
| Strict-timing E5, separated chronological split, parent-event grouping | `posthoc_timing.py` | `posthoc_timing.json` |
| E2 with parent-event bootstrap | `posthoc_e2_parent.py` | `posthoc_e2_parent.json` |
| Strength checks: outcome only, common rows | `posthoc_strength_common.py` | `posthoc_strength_common.json` |
| League screen vs duration | `posthoc_league_check.py` | `posthoc_league_check.json` |
| WMPR pseudo-inverse checks | `posthoc_wmpr_checks.py` | `posthoc_wmpr_checks.json`, `_events.csv` |
| Simulations: decomposition, rule changes, grid | `posthoc_sim.py` | `posthoc_sim_*.csv` |
| Calibrated simulations (AWP corrected) | `posthoc_sim.py twin`, `posthoc_twin_summary.py` | `posthoc_twin_summary.json` |

`posthoc_e2_parent.py` also checks itself against the frozen result: its event-division bootstrap
reproduces the frozen E2 interval exactly (same seed, same draws) before switching to parent events.

These reruns are on the author's machine. An outside rerun in the second review reproduced 14 of 16
simulation rows; the other two were the WMPR rows, traced to the pseudo-inverse cutoff and fixed. A later
outside rerun (fourth review) reproduced all 194 simulation rows exactly, WMPR included, and regenerated
the numbers and tables byte for byte. It did not rerun the real-data analyses, which need the raw download.

## C. The paper regenerates from the derived outputs

`reproduce_paper.sh` needs no token and no raw data. It checks the frozen hashes, then regenerates
`paper/numbers.tex`, every table and every figure from `out/` and compares them with the committed
versions. Numbers and tables must match byte for byte. The committed figures were made in a fresh virtual
environment installed from `requirements.txt`, and match byte for byte there; under a different Matplotlib
or FreeType build the figure files can differ in rendering only, so the script then compares the text each
figure draws (labels, tick values, annotations) instead. Log: `logs/reproduce.log`.

## Environment

`requirements.txt` and `logs/sim_env.txt`: Python 3.13.18, NumPy 2.5.3, pandas 3.0.5, SciPy 1.18.1,
scikit-learn 1.9.1, statsmodels 0.15.0, matplotlib 3.11.2, pyarrow 26.0.1. The WMPR cutoff is now
explicit, so it no longer depends on the BLAS build; `posthoc_wmpr_checks.py` shows that cutoffs from
1e-12 to 1e-8 give identical results on every real event.
