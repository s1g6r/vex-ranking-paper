# Exploratory side work (not part of the frozen study)

## 2026-11-27: adaptive scheduling for a bigger (ML-venue) contribution, negative

Question: could an adaptive schedule plus a Bayesian rating find the true top 8 with the same matches,
which would make an active-ranking / experimental-design paper?

Test (`adaptive.py`, 150 simulated 32-team events per cell): after two random rounds, pair the teams whose
top-8 membership is most uncertain with the best-measured partners; rank by posterior mean.

| SNR | matches | random schedule + posterior mean | targeted schedule + posterior mean |
| --- | --- | --- | --- |
| 0.7 | 6 | 5.63 | 5.78 |
| 0.7 | 8 | 5.80 | 5.93 |
| 1.3 | 6 | 6.52 | 6.46 |
| 1.3 | 8 | 6.79 | 6.73 |

Reading: within simulation noise, no gain. With alliance scores as the outcome, each match gives about
the same information whoever the partners are, so the schedule is not the lever; the outcome measure
(wins versus scores) is. Combined with the Swiss-style result in the main study, adaptive scheduling is
not a promising route to a bigger paper. Not pursued further.
