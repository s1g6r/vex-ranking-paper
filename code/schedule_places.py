"""Post-hoc, descriptive (added after the plan was frozen): how many ranking places does the partner and
opponent draw move a team, in a typical event? Uses the E2 coefficients: expected win rate with the team's
actual schedule versus with an average schedule (partner and opponent strength at the event mean), and
compares the two orders within each event.
Usage: python schedule_places.py SEASON [SEASON ...] -> out/schedule_places.csv"""
import os, sys
import numpy as np, pandas as pd
import statsmodels.formula.api as smf

OUT = os.path.join(os.path.dirname(__file__), "..", "out")
rows = []
for s in sys.argv[1:]:
    P = pd.read_parquet(os.path.join(OUT, f"perteam_{s}.parquet"))
    d = P[P.has_own].copy()
    for c in ["own", "partner", "opponent", "win_rate"]:
        d[c + "_dm"] = d[c] - d.groupby("ed")[c].transform("mean")
    b = smf.ols("win_rate_dm ~ own_dm + partner_dm + opponent_dm - 1", data=d).fit().params
    d["exp_actual"] = b["own_dm"] * d.own_dm + b["partner_dm"] * d.partner_dm + b["opponent_dm"] * d.opponent_dm
    d["exp_neutral"] = b["own_dm"] * d.own_dm
    d["r_actual"] = d.groupby("ed").exp_actual.rank(ascending=False)
    d["r_neutral"] = d.groupby("ed").exp_neutral.rank(ascending=False)
    d["shift"] = (d.r_actual - d.r_neutral).abs()
    g = d.groupby("ed").agg(nteams=("team", "size"), mean_shift=("shift", "mean"), p90=("shift", lambda x: x.quantile(0.9)))
    big = g[g.nteams >= 24]
    # top-8 by expected-with-schedule vs by own strength only
    def top8_overlap(x):
        a = set(x.nsmallest(8, "r_actual").team); n = set(x.nsmallest(8, "r_neutral").team)
        return len(a & n) / 8
    t8 = d[d.groupby("ed").team.transform("size") >= 24].groupby("ed").apply(top8_overlap)
    rows.append(dict(season=s, events=len(big), median_teams=big.nteams.median(), mean_shift=big.mean_shift.median(),
                     p90_shift=big.p90.median(), top8_kept=t8.mean()))
D = pd.DataFrame(rows); D.to_csv(os.path.join(OUT, "schedule_places.csv"), index=False)
print(D.round(2).to_string())
