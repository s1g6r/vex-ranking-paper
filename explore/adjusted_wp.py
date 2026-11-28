"""Exploratory: a win-based ranking that discounts the partner draw.

Partner-adjusted wins for team i = sum over its matches of
    win - P(win | partners' and opponents' estimated strength, team i at the event average)
where strengths are ridge OPR estimates from the same event and P uses a normal model of the score
difference. Teams still gain only by winning, but a win with a weak partner against strong opponents is
worth more than a win carried by a strong partner.
"""
import sys, os
import numpy as np
from scipy.stats import norm
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "code"))
from sim import schedule, play, tabulate, official_order, opr_est, metrics


def adjusted_wins(n, matches, flags, rs, bs, est, resid_sd):
    adj = np.zeros(n); cnt = np.zeros(n)
    mean = est.mean()
    for j, g in enumerate(matches):
        red_won = rs[j] > bs[j]
        for pos, t in enumerate(g):
            if not flags[j][pos]:
                continue
            is_red = pos < 2
            partner = g[pos ^ 1]
            opps = g[2:] if is_red else g[:2]
            mine = mean + est[partner]           # team i counted at the event average
            theirs = est[opps].sum()
            p = norm.cdf((mine - theirs) / (np.sqrt(2) * resid_sd))
            won = red_won if is_red else not red_won
            adj[t] += won - p; cnt[t] += 1
    return adj / cnt


def run(n, m, r, rng):
    o = rng.normal(0, r, n)
    mt, fl = schedule(n, m, rng)
    rs, bs, ar, ab, au = play(o, mt, rng, -1.8, 0.8)
    wp, ap, sp, hi = tabulate(n, mt, fl, rs, bs, ar, ab, au)
    est, X, y = opr_est(n, mt, fl, rs, bs, 1.0 / r ** 2)
    a = adjusted_wins(n, mt, fl, rs, bs, est, 1.0)
    return (metrics(o, official_order(wp, ap, sp, hi, rng))["topk"] * 8, metrics(o, np.argsort(-a))["topk"] * 8,
            metrics(o, np.argsort(-est))["topk"] * 8)


if __name__ == "__main__":
    rng = np.random.default_rng(3)
    for r in [0.7, 1.3]:
        for m in [6, 8, 10]:
            R = np.array([run(32, m, r, rng) for _ in range(300)])
            print(r, m, "official %.2f  partner-adjusted wins %.2f  ridge OPR %.2f" % tuple(R.mean(0)), flush=True)
