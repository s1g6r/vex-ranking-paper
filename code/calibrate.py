"""Measure the real-event quantities the simulation needs, per event division:
teams, matches per team, residual noise, true-strength spread (noise-corrected),
autonomous-win-point rates and how they relate to strength.
Usage: python calibrate.py SEASON [SEASON ...]  -> out/calib_<season>.csv
"""
import os, sys
import numpy as np
import pandas as pd
from vexlib import *

OUT = os.path.join(os.path.dirname(__file__), "..", "out")


def event_stats(season):
    rows = []
    for ev in load_events(season):
        for div in ev.get("divisions") or []:
            key = f"{ev['id']}_{div['id']}"
            m = load_json(os.path.join(RAW, f"m_{key}.json"))
            rk = load_json(os.path.join(RAW, f"r_{key}.json"))
            if not m or not rk:
                continue
            q = clean_quals(match_rows(m))
            if len(q) < 10:
                continue
            teams = sorted(set(sum(q.red.tolist() + q.blue.tolist(), [])))
            if len(teams) < 8:
                continue
            X, y, opp = design(q, teams)
            per_team = X.sum(0)
            if per_team.min() < 3:
                continue
            k = len(teams)
            n = len(y)
            if n <= k + 5:
                continue
            o = opr(X, y)
            resid = y - X @ o
            s2 = (resid ** 2).sum() / (n - k)
            try:
                cov = np.linalg.inv(X.T @ X)
            except np.linalg.LinAlgError:
                continue
            var_hat = o.var(ddof=1)
            var_true = max(var_hat - s2 * np.mean(np.diag(cov)), 1e-9)
            # offence + defence model: own alliance score = off_a + off_b - def_c - def_d
            Xo = X.copy()
            Xd = np.zeros_like(X)
            Xd[0::2] = -X[1::2]; Xd[1::2] = -X[0::2]
            XX = np.hstack([Xo, Xd])
            def_sd_true = np.nan
            if n > 2 * k + 5:
                bb = np.linalg.lstsq(XX, y - y.mean(), rcond=None)[0]
                res2 = y - y.mean() - XX @ bb
                s2b = (res2 ** 2).sum() / (n - 2 * k)
                try:
                    covb = np.linalg.pinv(XX.T @ XX)
                    dv = bb[k:].var(ddof=1) - s2b * np.mean(np.diag(covb)[k:])
                    def_sd_true = np.sqrt(max(dv, 0))
                except Exception:
                    pass
            r = pd.DataFrame([dict(team=x["team"]["name"], rank=x["rank"], wins=x["wins"], losses=x["losses"],
                                   ties=x["ties"], wp=x["wp"], ap=x["ap"], sp=x["sp"]) for x in rk])
            r = r[r.team.isin(teams)]
            played = pd.Series(per_team, index=teams)
            r["n"] = r.team.map(played)
            r["awp"] = r.wp - 2 * r.wins - r.ties
            r["awp_rate"] = r.awp / r.n
            r["opr"] = r.team.map(pd.Series(o, index=teams))
            lam = float(np.clip(s2 / var_true, 0.25, 50))
            r["ropr"] = r.team.map(pd.Series(opr(X, y, lam), index=teams))
            agree_rho = spearman(-r["rank"].values, r.ropr.values)
            top_off = set(r.sort_values("rank").team[:8]); top_r = set(r.sort_values("ropr", ascending=False).team[:8])
            agree_top8 = len(top_off & top_r) / 8 if k >= 16 else np.nan
            rows.append(dict(season=season, event=ev["id"], div=div["id"], level=ev["level"], name=ev["name"],
                             teams=k, matches=len(q), mpt=per_team.mean(), mean_score=y.mean(),
                             sd_score=y.std(), resid_sd=np.sqrt(s2), opr_sd_hat=np.sqrt(var_hat),
                             opr_sd_true=np.sqrt(var_true), snr=np.sqrt(var_true / s2),
                             awp_mean=r.awp_rate.mean(), awp_neg=(r.awp < 0).mean(),
                             awp_opr_corr=r[["awp_rate", "opr"]].corr().iloc[0, 1],
                             tie_rate=((q.rs == q.bs).mean()), agree_rho=agree_rho, agree_top8=agree_top8,
                             lam=lam, def_sd_true=def_sd_true))
    return pd.DataFrame(rows)


if __name__ == "__main__":
    for s in sys.argv[1:]:
        df = event_stats(int(s))
        df.to_csv(os.path.join(OUT, f"calib_{s}.csv"), index=False)
        print(s, len(df), "event divisions")
        print(df[["teams", "mpt", "mean_score", "resid_sd", "opr_sd_true", "snr", "awp_mean", "awp_neg",
                  "awp_opr_corr", "tie_rate"]].describe().round(2).to_string())
