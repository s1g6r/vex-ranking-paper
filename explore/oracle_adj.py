"""Exploratory: upper bound for any partner adjustment of wins, using the TRUE strengths of partners and
opponents (impossible in practice). Separates 'wins are binary' from 'wins depend on the partner'."""
import numpy as np
from adjusted_wp import adjusted_wins
from sim import schedule, play, tabulate, official_order, metrics
rng = np.random.default_rng(4)
for r in [0.7, 1.3]:
    for m in [8]:
        out = []
        for _ in range(300):
            o = rng.normal(0, r, 32); mt, fl = schedule(32, m, rng)
            rs, bs, ar, ab, au = play(o, mt, rng, -1.8, 0.8)
            wp, ap, sp, hi = tabulate(32, mt, fl, rs, bs, ar, ab, au)
            a = adjusted_wins(32, mt, fl, rs, bs, o, 1.0)
            # margin-based with true partner/opponent strengths removed
            mg = np.zeros(32); c = np.zeros(32)
            for j, g in enumerate(mt):
                for pos, t in enumerate(g):
                    if not fl[j][pos]: continue
                    red = pos < 2; partner = g[pos ^ 1]; opps = g[2:] if red else g[:2]
                    margin = (rs[j] - bs[j]) if red else (bs[j] - rs[j])
                    mg[t] += margin - o[partner] + o[opps].sum(); c[t] += 1
            out.append((metrics(o, official_order(wp, ap, sp, hi, rng))["topk"] * 8, metrics(o, np.argsort(-a))["topk"] * 8,
                        metrics(o, np.argsort(-(mg / c)))["topk"] * 8))
        print(r, m, "official %.2f | wins adjusted with TRUE partner strengths %.2f | margin adjusted with TRUE strengths %.2f" % tuple(np.mean(out, 0)))
