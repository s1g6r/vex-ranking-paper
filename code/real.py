"""Real-data analyses on VEX V5RC seasons.

A. Partner/opponent luck: at each sizeable event, regress a team's average Win Points on its own
   strength and its scheduled partners'/opponents' strength, where strength comes from all OTHER
   events that season (leave-one-event-out), so it is not built from the outcome being explained.
B. Elimination prediction: ratings computed from qualification matches only, used to predict
   elimination match winners at the same event.
C. Next-event prediction: which qualification measure at one event best predicts the team's
   strength at its next event.
D. Top-8 disagreement between the official ranking and score-based ratings.
Usage: python real.py SEASON [SEASON ...]
"""
import os, sys, zlib
import numpy as np
import pandas as pd
import scipy.sparse as sp
from scipy.sparse.linalg import lsqr
from vexlib import opr, ccwm

OUT = os.path.join(os.path.dirname(__file__), "..", "out")
BIG = {"Signature", "Regional", "State", "National", "World"}


def load(season):
    M = pd.read_parquet(os.path.join(OUT, f"matches_{season}.parquet"))
    R = pd.read_parquet(os.path.join(OUT, f"rankings_{season}.parquet"))
    M["ed"] = M.event.astype(str) + "_" + M["div"].astype(str)
    R["ed"] = R.event.astype(str) + "_" + R["div"].astype(str)
    return M, R


def quals(M):
    q = M[(M["round"] == 2) & ~((M.rs == 0) & (M.bs == 0))].copy()
    return q


def alliance_rows(q):
    """One row per alliance appearance, with scores z-scored within each event-division."""
    a = pd.DataFrame({"ed": np.r_[q.ed, q.ed], "t1": np.r_[q.red1, q.blue1], "t2": np.r_[q.red2, q.blue2],
                      "s": np.r_[q.rs, q.bs].astype(float), "o": np.r_[q.bs, q.rs].astype(float)})
    g = a.groupby("ed").s
    a["z"] = (a.s - g.transform("mean")) / g.transform("std").replace(0, np.nan)
    a = a.dropna(subset=["z"])
    return a


def season_ratings(a, teams_index, drop_ed=None, damp=1.0):
    """Ridge team ratings (z units) from all alliance rows except one event-division."""
    if drop_ed is not None:
        a = a[a.ed != drop_ed]
    i1 = a.t1.map(teams_index).values
    i2 = a.t2.map(teams_index).values
    n = len(a)
    rows = np.r_[np.arange(n), np.arange(n)]
    X = sp.csr_matrix((np.ones(2 * n), (rows, np.r_[i1, i2])), shape=(n, len(teams_index)))
    sol = lsqr(X, a.z.values, damp=damp, atol=1e-6, btol=1e-6, iter_lim=500)[0]
    # appearances per team, to know who has enough outside data
    cnt = np.bincount(np.r_[i1, i2], minlength=len(teams_index))
    return sol, cnt


def event_tables(q, R, ed):
    qe = q[q.ed == ed]
    teams = sorted(set(qe[["red1", "red2", "blue1", "blue2"]].values.ravel()))
    return qe, teams


def in_event_ratings(qe, teams):
    from vexlib import design
    qq = pd.DataFrame({"red": list(zip(qe.red1, qe.red2)), "blue": list(zip(qe.blue1, qe.blue2)),
                       "rs": qe.rs.values, "bs": qe.bs.values})
    X, y, opp = design(qq, teams)
    k = len(teams); n = len(y)
    o_ls = opr(X, y, 1e-6)
    resid = y - X @ o_ls
    s2 = (resid ** 2).sum() / max(n - k, 1)
    try:
        cov = np.linalg.inv(X.T @ X + 1e-9 * np.eye(k))
        var_true = max(o_ls.var(ddof=1) - s2 * np.mean(np.diag(cov)), 1e-6)
    except np.linalg.LinAlgError:
        var_true = o_ls.var(ddof=1)
    lam = float(np.clip(s2 / var_true, 0.25, 50))
    o_r = opr(X, y, lam)
    c = ccwm(X, y, opp, lam)
    return pd.DataFrame({"team": teams, "opr": o_ls, "ropr": o_r, "ccwm": c}), lam


def analysis(season, max_targets=None):
    M, R = load(season)
    q = quals(M)
    a = alliance_rows(q)
    all_teams = sorted(set(a.t1) | set(a.t2))
    tix = {t: i for i, t in enumerate(all_teams)}
    full, cnt_full = season_ratings(a, tix)
    ev_meta = M.groupby("ed").agg(level=("level", "first"), start=("start", "first"), event=("event", "first"),
                                  name=("event_name", "first")).reset_index()
    nteams = R.groupby("ed").team.nunique()
    ev_meta["nteams"] = ev_meta.ed.map(nteams)
    targets = ev_meta[(ev_meta.level.isin(BIG)) | (ev_meta.nteams >= 24)]
    targets = targets[targets.ed.isin(q.ed.unique())]
    if max_targets:
        targets = targets.head(max_targets)

    luckrows, elimrows, toprows, perteam = [], [], [], []
    for _, ev in targets.iterrows():
        ed = ev.ed
        qe, teams = event_tables(q, R, ed)
        if len(teams) < 12 or len(qe) < 20:
            continue
        loo, cnt = season_ratings(a, tix, drop_ed=ed)
        prior = pd.Series(loo, index=all_teams)
        pcount = pd.Series(cnt, index=all_teams)
        has = {t: pcount.get(t, 0) >= 6 for t in teams}
        pr = {t: (prior[t] if has[t] else 0.0) for t in teams}
        Re = R[R.ed == ed].set_index("team")
        ier, lam = in_event_ratings(qe, teams)
        ier = ier.set_index("team")
        # --- A: partner / opponent luck
        part = {t: [] for t in teams}; opp = {t: [] for t in teams}
        for _, m in qe.iterrows():
            for mine, other in (((m.red1, m.red2), (m.blue1, m.blue2)), ((m.blue1, m.blue2), (m.red1, m.red2))):
                for j, t in enumerate(mine):
                    part[t].append(pr[mine[1 - j]])
                    opp[t].append(np.mean([pr[x] for x in other]))
        for t in teams:
            if t not in Re.index:
                continue
            r = Re.loc[t]
            n = r.wins + r.losses + r.ties
            if n == 0:
                continue
            perteam.append(dict(season=season, ed=ed, level=ev.level, team=t, n=n, rank=r["rank"],
                                nteams=len(teams), avg_wp=r.wp / n, win_rate=(r.wins + 0.5 * r.ties) / n,
                                awp_rate=(r.wp - 2 * r.wins - r.ties) / n,
                                own=pr[t], has_own=has[t], own_count=int(pcount.get(t, 0)), partner=np.mean(part[t]), opponent=np.mean(opp[t]),
                                opr=ier.loc[t, "opr"], ropr=ier.loc[t, "ropr"], ccwm=ier.loc[t, "ccwm"],
                                start=ev.start))
        # --- D: top-8 overlap
        if len(teams) >= 24:
            off = Re.sort_values("rank").index[:8]
            rop = ier.sort_values("ropr", ascending=False).index[:8]
            known = [t for t in teams if has[t]]
            pri = sorted(known, key=lambda t: -pr[t])[:8]
            toprows.append(dict(season=season, ed=ed, level=ev.level, nteams=len(teams),
                                overlap_ropr=len(set(off) & set(rop)) / 8,
                                overlap_prior=len(set(off) & set(pri)) / 8 if len(known) >= 16 else np.nan,
                                overlap_ropr_prior=len(set(rop) & set(pri)) / 8 if len(known) >= 16 else np.nan))
        # --- B: eliminations
        el = M[(M.ed == ed) & (M["round"].isin([3, 4, 5, 6, 7]))]
        for _, m in el.iterrows():
            if m.rs == m.bs:
                continue
            red, blue = (m.red1, m.red2), (m.blue1, m.blue2)
            if not all(t in ier.index and t in Re.index for t in red + blue):
                continue
            row = dict(season=season, ed=ed, level=ev.level, red_won=float(m.rs > m.bs))
            for col in ["opr", "ropr", "ccwm"]:
                row[col] = ier.loc[list(red), col].sum() - ier.loc[list(blue), col].sum()
            wpn = lambda t: Re.loc[t, "wp"] / max(Re.loc[t, "wins"] + Re.loc[t, "losses"] + Re.loc[t, "ties"], 1)
            row["avg_wp"] = sum(wpn(t) for t in red) - sum(wpn(t) for t in blue)
            # better official rank = smaller number, so flip sign
            row["rank"] = -(Re.loc[list(red), "rank"].sum() - Re.loc[list(blue), "rank"].sum())
            row["prior"] = sum(pr[t] for t in red) - sum(pr[t] for t in blue)
            row["prior_known"] = all(has[t] for t in red + blue)
            elimrows.append(row)
        # randomisation check on leave-one-event-out ratings (see randcheck.py for the method)
        from randcheck import corr_for
        rc_teams = [t for t in teams]
        obs_c = corr_for(qe, pr)
        vals = np.array([pr[t] for t in rc_teams]); rng_rc = np.random.default_rng(zlib.crc32(ed.encode()))
        null_c = [corr_for(qe, dict(zip(rc_teams, rng_rc.permutation(vals)))) for _ in range(30)]
        luckrows.append(dict(ed=ed, lam=lam, rc_obs=obs_c, rc_null_mean=np.mean(null_c), rc_null_sd=np.std(null_c)))
    P = pd.DataFrame(perteam)
    E = pd.DataFrame(elimrows)
    T = pd.DataFrame(toprows)
    pd.DataFrame(luckrows).to_parquet(os.path.join(OUT, f"randcheck_loeo_{season}.parquet"))
    P.to_parquet(os.path.join(OUT, f"perteam_{season}.parquet"))
    E.to_parquet(os.path.join(OUT, f"elims_{season}.parquet"))
    T.to_parquet(os.path.join(OUT, f"top8_{season}.parquet"))
    # season-wide ratings for every team (used by the next-event analysis)
    pd.DataFrame({"team": all_teams, "rating": full, "appearances": cnt_full}).to_parquet(
        os.path.join(OUT, f"season_ratings_{season}.parquet"))
    print(season, "targets", len(targets), "team-rows", len(P), "elims", len(E), "top8 events", len(T), flush=True)


def next_event(season):
    """C: compare measures at an event as predictors of the team's strength at its next event."""
    M, R = load(season)
    q = quals(M)
    starts = M.groupby("ed").start.first()
    rows = []
    for ed, qe in q.groupby("ed"):
        teams = sorted(set(qe[["red1", "red2", "blue1", "blue2"]].values.ravel()))
        if len(teams) < 8 or len(qe) < 10:
            continue
        ier, _ = in_event_ratings(qe, teams)
        Re = R[R.ed == ed].set_index("team")
        sd = ier.ropr.std() or 1.0
        for _, x in ier.iterrows():
            if x.team not in Re.index:
                continue
            r = Re.loc[x.team]
            n = r.wins + r.losses + r.ties
            if n == 0:
                continue
            rows.append(dict(team=x.team, ed=ed, start=starts[ed], nteams=len(teams),
                             pct=1 - (r["rank"] - 1) / max(len(teams) - 1, 1), avg_wp=r.wp / n,
                             ropr_z=(x.ropr - ier.ropr.mean()) / sd, opr_z=(x.opr - ier.opr.mean()) / (ier.opr.std() or 1)))
    D = pd.DataFrame(rows).sort_values(["team", "start"])
    D["next_ropr_z"] = D.groupby("team").ropr_z.shift(-1)
    D["next_pct"] = D.groupby("team").pct.shift(-1)
    D["next_avg_wp"] = D.groupby("team").avg_wp.shift(-1)
    D["next_ed"] = D.groupby("team").ed.shift(-1)
    D = D.dropna(subset=["next_ed"])
    D.to_parquet(os.path.join(OUT, f"nextevent_{season}.parquet"))
    print(season, "next-event pairs", len(D), flush=True)


def split_half(season):
    """E7: how reproducible is each measure within an event? Split qualification matches into odd and
    even schedule positions, compute each team's measure in each half, correlate across teams, and
    step the correlation up to full length with Spearman-Brown."""
    M, R = load(season)
    q = quals(M)
    rows = []
    for ed, qe in q.groupby("ed"):
        qe = qe.sort_values("matchnum").reset_index(drop=True)
        teams = sorted(set(qe[["red1", "red2", "blue1", "blue2"]].values.ravel()))
        if len(teams) < 24 or len(qe) < 40:
            continue
        halves = [qe.iloc[0::2], qe.iloc[1::2]]
        meas = []
        for h in halves:
            wins = {t: [] for t in teams}
            for _, m in h.iterrows():
                for mine, s, o_ in (((m.red1, m.red2), m.rs, m.bs), ((m.blue1, m.blue2), m.bs, m.rs)):
                    for t in mine:
                        wins[t].append(1.0 if s > o_ else 0.5 if s == o_ else 0.0)
            ok = [t for t in teams if len(wins[t]) >= 2]
            ier, _ = in_event_ratings(h, sorted(set(h[["red1", "red2", "blue1", "blue2"]].values.ravel())))
            ier = ier.set_index("team")
            meas.append(pd.DataFrame({"win": {t: np.mean(wins[t]) for t in ok},
                                      "ropr": {t: ier.ropr.get(t, np.nan) for t in ok}}))
        J = meas[0].join(meas[1], lsuffix="_a", rsuffix="_b", how="inner").dropna()
        if len(J) < 20:
            continue
        r_w = J[["win_a", "win_b"]].corr(method="spearman").iloc[0, 1]
        r_o = J[["ropr_a", "ropr_b"]].corr(method="spearman").iloc[0, 1]
        sb = lambda r: 2 * r / (1 + r) if r > -1 else np.nan
        rows.append(dict(season=season, ed=ed, teams=len(teams), mpt=4 * len(qe) / len(teams),
                         half_win=r_w, half_ropr=r_o, rel_win=sb(r_w), rel_ropr=sb(r_o)))
    D = pd.DataFrame(rows)
    D.to_parquet(os.path.join(OUT, f"splithalf_{season}.parquet"))
    print(season, "split-half events", len(D), D[["half_win", "half_ropr", "rel_win", "rel_ropr"]].median().round(3).to_dict(),
          flush=True)


if __name__ == "__main__":
    mode = sys.argv[1]
    for s in sys.argv[2:]:
        if mode == "main":
            analysis(int(s))
        elif mode == "next":
            next_event(int(s))
        elif mode == "split":
            split_half(int(s))
        elif mode == "test":
            analysis(int(s), max_targets=15)
