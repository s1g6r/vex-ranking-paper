"""Post-hoc data audit (added after an outside review; not part of the frozen plan).

  1. League events (run over weeks, uneven participation): count them and recompute the main results
     with league event-divisions removed from the targets.
  2. Matches recorded 0-0: how many have a start time (were probably played) versus none.
  3. Published records vs records rebuilt from match scores (penalties and disqualifications can make
     them differ).
  4. Elimination matches: from those downloaded to those scored in Table 2.
  5. Event-level balance: the distribution of per-event randomization z-scores; own vs opponent strength;
     whether missing strength is related to partner strength.
Usage: python posthoc_audit.py  -> out/posthoc_audit.json
"""
import os, sys, json
import numpy as np, pandas as pd

sys.path.insert(0, os.path.dirname(__file__))
from analyze import next_ev
from posthoc_strength import ratio as fast_ratio, boot_ratio


def elim_diff(E, reps=300, seed=0):
    """Accuracy of ridge OPR minus published rank on the common matches, with an event bootstrap."""
    c = E[(E[["rank", "avg_wp", "opr", "ropr", "ccwm"]] != 0).all(axis=1)]
    hit = lambda x, col: ((x[col] > 0) == (x.red_won == 1)).values
    d = hit(c, "ropr").astype(float) - hit(c, "rank").astype(float)
    ev = c.ed.values; u = np.unique(ev); idx = {e: np.where(ev == e)[0] for e in u}
    rng = np.random.default_rng(seed)
    bs = [d[np.concatenate([idx[e] for e in rng.choice(u, len(u))])].mean() for _ in range(reps)]
    return float(d.mean()), [float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))], int(len(c))
from vexlib import load_events

OUT = os.path.join(os.path.dirname(__file__), "..", "out")
SEASONS = [197, 190, 181, 173, 154]


def ed_of(df):
    return df.event.astype(str) + "_" + df["div"].astype(str)


def leagues(season):
    ev = load_events(season)
    return {e["id"] for e in ev if "league" in e["name"].lower()}


def run():
    out = {}
    for s in SEASONS:
        r = {}
        L = leagues(s)
        M = pd.read_parquet(os.path.join(OUT, f"matches_{s}.parquet")); M["ed"] = ed_of(M)
        R = pd.read_parquet(os.path.join(OUT, f"rankings_{s}.parquet")); R["ed"] = ed_of(R)
        lg_ed = set(M[M.event.isin(L)].ed)
        r["league_events"] = len(L)
        P = pd.read_parquet(os.path.join(OUT, f"perteam_{s}.parquet"))
        E = pd.read_parquet(os.path.join(OUT, f"elims_{s}.parquet"))
        H = pd.read_parquet(os.path.join(OUT, f"splithalf_{s}.parquet"))
        N = pd.read_parquet(os.path.join(OUT, f"nextevent_{s}.parquet"))
        r["league_share_e2_targets"] = float(P.ed.isin(lg_ed).groupby(P.ed).first().mean())
        # 1. results without league targets
        Pn = P[~P.ed.isin(lg_ed) & P.has_own & (P.own_count >= 6)]
        r["nolg_ratio"] = float(fast_ratio(Pn)[0]); r["nolg_ratio_ci"] = boot_ratio(Pn, B=200)
        r["nolg_elim_diff"], r["nolg_elim_diff_ci"], r["nolg_elim_n"] = elim_diff(E[~E.ed.isin(lg_ed)])
        r["league_e2_teams"] = int(P.ed.isin(lg_ed).sum()); r["league_el_matches"] = int(E.ed.isin(lg_ed).sum())
        Hn = H[~H.ed.isin(lg_ed)]
        r["nolg_sh_win"] = float(Hn.half_win.median()); r["nolg_sh_ropr"] = float(Hn.half_ropr.median())
        Nn = N[~N.ed.isin(lg_ed) & ~N.next_ed.isin(lg_ed)]
        nx = next_ev(Nn)
        r["nolg_next_pct"] = nx.get("pct->next_pct"); r["nolg_next_ropr"] = nx.get("ropr_z->next_pct")
        # 2. 0-0 matches
        q00 = M[(M["round"] == 2) & (M.rs == 0) & (M.bs == 0)]
        r["zero_zero"] = int(len(q00)); r["zero_zero_started"] = int(q00.started.notna().sum())
        r["quals_started_share"] = float(M[M["round"] == 2].started.notna().mean())
        # 3. published vs rebuilt records (all qualification appearances, ties as ties)
        q = M[(M["round"] == 2) & ~((M.rs == 0) & (M.bs == 0))]
        rows = []
        for side, own, opp in (("red", "rs", "bs"), ("blue", "bs", "rs")):
            for pos in (1, 2):
                t = q[["ed", f"{side}{pos}", own, opp]].copy(); t.columns = ["ed", "team", "own", "opp"]
                rows.append(t)
        A = pd.concat(rows)
        A["w"] = (A.own > A.opp).astype(int); A["l"] = (A.own < A.opp).astype(int); A["t"] = (A.own == A.opp).astype(int)
        G = A.groupby(["ed", "team"])[["w", "l", "t"]].sum().reset_index()
        J = R.merge(G, on=["ed", "team"], how="inner")
        exact = (J.wins == J.w) & (J.losses == J.l) & (J.ties == J.t)
        r["records_compared"] = int(len(J)); r["records_exact"] = float(exact.mean())
        r["records_within_one"] = float(((J.wins - J.w).abs() + (J.losses - J.l).abs() + (J.ties - J.t).abs() <= 1).mean())
        # 4. elimination waterfall
        el = M[M["round"].isin([3, 4, 5, 6, 7]) & ~((M.rs == 0) & (M.bs == 0))]
        el = el[el[["red1", "red2", "blue1", "blue2"]].notna().all(axis=1)]
        tg = set(P.ed)
        r["el_kept"] = int(len(el)); r["el_in_targets"] = int(el.ed.isin(tg).sum())
        r["el_in_targets_nontie"] = int((el.ed.isin(tg) & (el.rs != el.bs)).sum())
        r["el_rows"] = int(len(E))
        r["el_common"] = int((E[["rank", "avg_wp", "opr", "ropr", "ccwm"]] != 0).all(axis=1).sum())
        # 5. event-level balance
        RC = pd.read_parquet(os.path.join(OUT, f"randcheck_loeo_{s}.parquet"))
        z = (RC.rc_obs - RC.rc_null_mean) / RC.rc_null_sd
        z = z[np.isfinite(z)]
        r["rc_events"] = int(len(z)); r["rc_z_mean"] = float(z.mean()); r["rc_z_sd"] = float(z.std())
        r["rc_z_abs_gt2"] = float((z.abs() > 2).mean())
        K = P[P.has_own & (P.own_count >= 6)].copy()
        for c in ["own", "partner", "opponent"]:
            K[c + "_dm"] = K[c] - K.groupby("ed")[c].transform("mean")
        r["corr_own_partner"] = float(K[["own_dm", "partner_dm"]].corr().iloc[0, 1])
        r["corr_own_opponent"] = float(K[["own_dm", "opponent_dm"]].corr().iloc[0, 1])
        P2 = P.copy(); P2["partner_dm"] = P2.partner - P2.groupby("ed").partner.transform("mean")
        known = P2.has_own & (P2.own_count >= 6)
        r["partner_dm_known"] = float(P2[known].partner_dm.mean()); r["partner_dm_unknown"] = float(P2[~known].partner_dm.mean())
        r["unknown_share"] = float((~known).mean())
        out[str(s)] = r
        print(s, {k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items()}, flush=True)
    json.dump(out, open(os.path.join(OUT, "posthoc_audit.json"), "w"), indent=1, default=float)


if __name__ == "__main__":
    run()
