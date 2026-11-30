"""Post-hoc (added after an outside review): the partner regression reported in plain units.

For each season: the three within-event coefficients (win rate per standard deviation of season
strength), their event-clustered standard errors, the spread of each predictor, and the effect on win rate
of moving each predictor from its 25th to its 75th percentile within events. The same for the subset of
teams with 20+ outside appearances, with sample sizes.
Usage: python posthoc_partner.py -> out/posthoc_partner.json
"""
import os, json
import numpy as np, pandas as pd
import statsmodels.formula.api as smf

OUT = os.path.join(os.path.dirname(__file__), "..", "out")
SEASONS = [197, 190, 181, 173, 154]


def fit(d):
    d = d.copy()
    for c in ["own", "partner", "opponent", "win_rate"]:
        d[c + "_dm"] = d[c] - d.groupby("ed")[c].transform("mean")
    m = smf.ols("win_rate_dm ~ own_dm + partner_dm + opponent_dm - 1", data=d).fit(
        cov_type="cluster", cov_kwds={"groups": pd.factorize(d.ed)[0]})
    r = dict(n_teams=int(len(d)), n_events=int(d.ed.nunique()))
    for c in ["own", "partner", "opponent"]:
        x = d[c + "_dm"]
        iqr = float(x.quantile(.75) - x.quantile(.25))
        r[c] = dict(coef=float(m.params[c + "_dm"]), se=float(m.bse[c + "_dm"]), sd=float(x.std()), iqr=iqr,
                    iqr_effect_pts=float(100 * m.params[c + "_dm"] * iqr))
    sched = m.params["partner_dm"] * d.partner_dm + m.params["opponent_dm"] * d.opponent_dm
    r["sched_sd_over_own_sd"] = float(sched.std() / (m.params["own_dm"] * d.own_dm).std())
    return r


res = {}
for s in SEASONS:
    P = pd.read_parquet(os.path.join(OUT, f"perteam_{s}.parquet"))
    base = P[P.has_own & (P.own_count >= 6)]
    res[str(s)] = {"main": fit(base), "twenty_plus": fit(base[base.own_count >= 20])}
    m = res[str(s)]["main"]
    print(s, m["n_teams"], {c: (round(m[c]["coef"], 3), round(m[c]["se"], 3), round(m[c]["sd"], 2), round(m[c]["iqr_effect_pts"], 1))
                            for c in ["own", "partner", "opponent"]}, "20+", res[str(s)]["twenty_plus"]["n_teams"], "sched/own sd", round(m["sched_sd_over_own_sd"], 2), flush=True)
json.dump(res, open(os.path.join(OUT, "posthoc_partner.json"), "w"), indent=1)
