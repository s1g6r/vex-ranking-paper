"""Post-hoc: does restricting the E2 regression to teams with 20+ outside alliance appearances lower the
partner/own ratio even when the true ratio is one? Simulated seasons as in posthoc_strength.py ("regions"
setting), 250 target events each. Run as: python posthoc_precise.py SEED REPS [OUT.csv]. Each replicate is
printed and, with OUT.csv, appended to it with its seed and replicate number. Seeds 1 and 2 with 2 reps and
seeds 11 and 12 with 4 reps make out/posthoc_precise_sim.csv. (The first version only printed, and the CSV
was assembled by hand; replicate 0 of seeds 1 and 2 was swapped there and has been corrected.)"""
import os, sys, numpy as np, pandas as pd
sys.path.insert(0, __import__('os').path.dirname(__file__))
from posthoc_strength import simulate_season, per_team, ratio
from real import alliance_rows, season_ratings
rng = np.random.default_rng(int(sys.argv[1]))
res = []
for rep in range(int(sys.argv[2])):
    q = simulate_season(rng, region_sd=0.5)
    a = alliance_rows(q)
    teams = sorted(set(a.t1) | set(a.t2)); tix = {t: i for i, t in enumerate(teams)}
    out = []
    for ed in rng.choice(q.ed.unique(), 250, replace=False):
        qe = q[q.ed == ed]
        sol, cnt = season_ratings(a, tix, drop_ed=ed)
        prior = pd.Series(sol, index=teams); pc = pd.Series(cnt, index=teams)
        ts = set(qe[["red1", "red2", "blue1", "blue2"]].values.ravel())
        d = per_team(qe, prior, {t: pc.get(t, 0) >= 6 for t in ts})
        d["own_count"] = d.team.map(pc).fillna(0); d["ed"] = ed
        out.append(d)
    D = pd.concat(out)
    b = D[D.has_own]
    res.append((ratio(b)[0], ratio(b[b.own_count >= 20])[0], (b.own_count >= 20).mean()))
    print(res[-1], flush=True)
    if len(sys.argv) > 3:
        path = sys.argv[3]; new = not os.path.exists(path)
        with open(path, "a") as f:
            if new: f.write("seed,rep,ratio_all,ratio_20plus,share_20plus\n")
            f.write(f"{int(sys.argv[1])},{rep},{float(res[-1][0])!r},{float(res[-1][1])!r},{float(res[-1][2])!r}\n")
