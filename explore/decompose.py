"""Exploratory: where does the ranking lose information? 32 teams, 8 matches, 400 events per noise level.
Compares win rate alone; win rate adjusted for the partner draw using TRUE strengths (an upper bound on any
draw adjustment); the official T13 order; margin adjusted with TRUE strengths; ridge OPR."""
import numpy as np, pandas as pd, os
from adjusted_wp import adjusted_wins
from sim import schedule, play, tabulate, official_order, metrics, opr_est
rng = np.random.default_rng(8); rows = []
for r in [0.7, 1.3]:
    for _ in range(400):
        n, m = 32, 8
        o = rng.normal(0, r, n); mt, fl = schedule(n, m, rng)
        rs, bs, ar, ab, au = play(o, mt, rng, -1.8, 0.8)
        wp, ap, sp, hi = tabulate(n, mt, fl, rs, bs, ar, ab, au)
        wins = np.zeros(n); c = np.zeros(n); mg = np.zeros(n)
        for j, g in enumerate(mt):
            for pos, t in enumerate(g):
                if not fl[j][pos]: continue
                red = pos < 2; partner = g[pos ^ 1]; opps = g[2:] if red else g[:2]
                won = (rs[j] > bs[j]) if red else (bs[j] > rs[j])
                margin = (rs[j] - bs[j]) if red else (bs[j] - rs[j])
                wins[t] += won; mg[t] += margin - o[partner] + o[opps].sum(); c[t] += 1
        est, _, _ = opr_est(n, mt, fl, rs, bs, 1 / r ** 2)
        adj = adjusted_wins(n, mt, fl, rs, bs, o, 1.0)
        k = lambda s: metrics(o, np.argsort(-(s + 1e-9 * rng.random(n))))["topk"] * 8
        rows.append(dict(snr=r, win_rate=k(wins / c), wins_true_adjusted=k(adj),
                         official=metrics(o, official_order(wp, ap, sp, hi, rng))["topk"] * 8,
                         margin_true_adjusted=k(mg / c), ridge_opr=k(est)))
D = pd.DataFrame(rows).groupby("snr").mean().round(2)
D.to_csv(os.path.join(os.path.dirname(__file__), "decompose.csv")); print(D.to_string())
