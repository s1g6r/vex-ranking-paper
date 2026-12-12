"""Post-hoc (added after the plan was frozen, not a confirmatory test).

Checks on the season strength measure behind the E2 partner/own ratio.

mode 'sim'  : simulated seasons where the true partner/own ratio is 1 by construction, with the things a
              referee worries about built in: regions of different strength, teams that improve during
              the season, uneven travel between regions. The E2 pipeline is run unchanged on each
              simulated season to see whether it recovers a ratio near 1.
mode 'real' : on a fixed random sample of target events per season, the ratio is recomputed with
              (a) the original leave-one-event-out measure (as a reproduction check),
              (b) a season model on raw scores with a separate intercept for every event, so a team's
                  strength is no longer measured only relative to the fields it faced,
              (c) strength from earlier events only (no information from later in the season),
              and for each, with every team whose own, partner or opponent strength is unknown dropped
              instead of filled in at the average.
Usage: python posthoc_strength.py sim | python posthoc_strength.py real SEASON [SEASON ...]
"""
import os, sys, json
import numpy as np, pandas as pd
import scipy.sparse as sp
from scipy.sparse.linalg import lsqr

sys.path.insert(0, os.path.dirname(__file__))
from real import load, quals, alliance_rows, season_ratings, BIG

OUT = os.path.join(os.path.dirname(__file__), "..", "out")
NSAMPLE = 300


def event_effect_ratings(a, tix, eix, drop_ed=None, damp=1.0, ev_scale=30.0):
    """Raw alliance score = event intercept + team1 + team2. Event columns are scaled up so the uniform
    lsqr damping barely shrinks them. Returns team ratings in points per alliance appearance share."""
    if drop_ed is not None:
        a = a[a.ed != drop_ed]
    n = len(a)
    i1 = a.t1.map(tix).values; i2 = a.t2.map(tix).values; ie = a.ed.map(eix).values
    nt = len(tix)
    rows = np.r_[np.arange(n), np.arange(n), np.arange(n)]
    cols = np.r_[i1, i2, nt + ie]
    vals = np.r_[np.ones(2 * n), np.full(n, ev_scale)]
    X = sp.csr_matrix((vals, (rows, cols)), shape=(n, nt + len(eix)))
    # put scores on a season-wide scale (one sd of all alliance scores) so damp means the same as for z
    sd = a.s.std()
    sol = lsqr(X, a.s.values / sd, damp=damp, atol=1e-6, btol=1e-6, iter_lim=1000)[0]
    cnt = np.bincount(np.r_[i1, i2], minlength=nt)
    return sol[:nt], cnt


def per_team(qe, prior, known):
    """Own, mean partner and mean opponent strength, win rate, and whether everything was known."""
    teams = sorted(set(qe[["red1", "red2", "blue1", "blue2"]].values.ravel()))
    pr = {t: (prior[t] if known[t] else 0.0) for t in teams}
    part = {t: [] for t in teams}; opp = {t: [] for t in teams}; w = {t: [] for t in teams}; allk = {t: known[t] for t in teams}
    for m in qe[["red1", "red2", "blue1", "blue2", "rs", "bs"]].itertuples(index=False):
        r1, r2, b1, b2, rs, bs = m
        for mine, other, s, o_ in (((r1, r2), (b1, b2), rs, bs), ((b1, b2), (r1, r2), bs, rs)):
            for j, t in enumerate(mine):
                p = mine[1 - j]
                part[t].append(pr[p]); opp[t].append((pr[other[0]] + pr[other[1]]) / 2)
                w[t].append(1.0 if s > o_ else 0.5 if s == o_ else 0.0)
                allk[t] = allk[t] and known[p] and known[other[0]] and known[other[1]]
    return pd.DataFrame({"team": teams, "own": [pr[t] for t in teams], "has_own": [known[t] for t in teams],
                         "partner": [np.mean(part[t]) for t in teams], "opponent": [np.mean(opp[t]) for t in teams],
                         "win_rate": [np.mean(w[t]) for t in teams], "all_known": [allk[t] for t in teams]})


def ratio(d):
    d = d.copy()
    for c in ["own", "partner", "opponent", "win_rate"]:
        d[c + "_dm"] = d[c] - d.groupby("ed")[c].transform("mean")
    X = d[["own_dm", "partner_dm", "opponent_dm"]].values
    b = np.linalg.lstsq(X, d.win_rate_dm.values, rcond=None)[0]
    return b[1] / b[0], b[2] / b[0]


def boot_ratio(d, B=300, seed=0):
    ev = d.ed.unique(); rng = np.random.default_rng(seed)
    g = {e: x for e, x in d.groupby("ed")}
    vals = []
    for _ in range(B):
        take = rng.choice(ev, len(ev))
        dd = pd.concat([g[e].assign(ed=f"{e}#{k}") for k, e in enumerate(take)])
        vals.append(ratio(dd)[0])
    return [float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))]


# ----------------------------------------------------------------------------------------------------
def simulate_season(rng, n_teams=3000, n_regions=30, region_sd=0.5, grow_sd=0.0, travel=0.1, snr=0.65):
    """Returns a match table shaped like the real one. Team strength (in units of the per-alliance noise
    sd) = snr * (region effect + individual) / sqrt(1 + region_sd^2) + growth * season time."""
    from sim import schedule
    region = rng.integers(0, n_regions, n_teams)
    reff = rng.normal(0, region_sd, n_regions)
    base = snr * (reff[region] + rng.normal(0, 1, n_teams)) / np.sqrt(1 + region_sd ** 2)
    grow = rng.normal(0, grow_sd * snr, n_teams)           # change over the whole season
    n_events_team = 1 + rng.poisson(2.5, n_teams)
    # each team's event slots: (time, region it travels to)
    slots = []
    for t in range(n_teams):
        times = np.sort(rng.random(n_events_team[t]))
        for tm in times:
            reg = region[t] if rng.random() > travel else rng.integers(0, n_regions)
            slots.append((t, tm, reg))
    S = pd.DataFrame(slots, columns=["team", "time", "reg"])
    S["bucket"] = (S.time * 20).astype(int)               # 20 event windows across the season
    rows = []
    eid = 0
    for (reg, bk), g in S.groupby(["reg", "bucket"]):
        members = g.team.unique()
        rng.shuffle(members)
        # split the region-window pool into events of 24-48 teams
        k = max(1, len(members) // 36)
        for chunk in np.array_split(members, k):
            n = len(chunk)
            if n < 16:
                continue
            tm = (bk + 0.5) / 20
            o = base[chunk] + grow[chunk] * tm
            mt, flags = schedule(n, 6, rng)
            rs = o[mt[:, 0]] + o[mt[:, 1]] + rng.normal(0, 1, len(mt))
            bs = o[mt[:, 2]] + o[mt[:, 3]] + rng.normal(0, 1, len(mt))
            # scores on a points-like scale, with a scoring level that rises through the season
            lvl = 20 + 30 * tm
            rows.append(pd.DataFrame({"ed": f"e{eid}", "start": tm, "nteams": n,
                                      "red1": chunk[mt[:, 0]].astype(str), "red2": chunk[mt[:, 1]].astype(str),
                                      "blue1": chunk[mt[:, 2]].astype(str), "blue2": chunk[mt[:, 3]].astype(str),
                                      "rs": lvl + 10 * rs, "bs": lvl + 10 * bs}))
            eid += 1
    return pd.concat(rows, ignore_index=True)


def e2_on_matches(q, targets, variants=("z",), min_count=6, past_only_starts=None, ends=None):
    a = alliance_rows(q)
    all_teams = sorted(set(a.t1) | set(a.t2)); tix = {t: i for i, t in enumerate(all_teams)}
    eds = sorted(a.ed.unique()); eix = {e: i for i, e in enumerate(eds)}
    starts = q.groupby("ed").start.first()
    out = {v: [] for v in variants}
    for ed in targets:
        qe = q[q.ed == ed]
        for v in variants:
            if v == "z":
                sol, cnt = season_ratings(a, tix, drop_ed=ed)
            elif v == "event":
                sol, cnt = event_effect_ratings(a, tix, eix, drop_ed=ed)
            elif v == "past":
                ap = a[a.ed.map(starts) < starts[ed]]
                if len(ap) < 100:
                    continue
                sol, cnt = season_ratings(ap, tix)
            elif v == "past_strict":
                # only events that had ENDED before the target event started (no overlapping events)
                ap = a[a.ed.map(ends) < starts[ed]]
                if len(ap) < 100:
                    continue
                sol, cnt = season_ratings(ap, tix)
            prior = pd.Series(sol, index=all_teams); pc = pd.Series(cnt, index=all_teams)
            teams = set(qe[["red1", "red2", "blue1", "blue2"]].values.ravel())
            known = {t: pc.get(t, 0) >= min_count for t in teams}
            d = per_team(qe, prior, known)
            d["ed"] = ed
            out[v].append(d)
    return {v: pd.concat(out[v], ignore_index=True) for v in variants if out[v]}


def summarize(d):
    base = d[d.has_own]
    full = d[d.all_known]
    r_base = ratio(base); r_full = ratio(full) if full.ed.nunique() > 20 else (np.nan, np.nan)
    return dict(ratio=float(r_base[0]), opp_ratio=float(r_base[1]), n=int(len(base)), events=int(base.ed.nunique()),
                ratio_all_known=float(r_full[0]), n_all_known=int(len(full)))


def sim_mode():
    rng = np.random.default_rng(23)
    settings = [dict(name="plain", region_sd=0.0, grow_sd=0.0, travel=0.1),
                dict(name="regions", region_sd=0.5, grow_sd=0.0, travel=0.1),
                dict(name="regions_strong", region_sd=1.0, grow_sd=0.0, travel=0.05),
                dict(name="growth", region_sd=0.5, grow_sd=0.6, travel=0.1)]
    res = []
    for st in settings:
        for rep in range(6):
            q = simulate_season(rng, region_sd=st["region_sd"], grow_sd=st["grow_sd"], travel=st["travel"])
            eds = q.ed.unique()
            targets = rng.choice(eds, min(250, len(eds)), replace=False)
            D = e2_on_matches(q, targets, variants=("z", "event"))
            for v, d in D.items():
                s = summarize(d)
                res.append(dict(setting=st["name"], rep=rep, variant=v, **s))
                print(st["name"], rep, v, {k: round(x, 3) if isinstance(x, float) else x for k, x in s.items()}, flush=True)
    R = pd.DataFrame(res)
    R.to_csv(os.path.join(OUT, "posthoc_strength_sim.csv"), index=False)
    print(R.groupby(["setting", "variant"])[["ratio", "ratio_all_known", "opp_ratio"]].mean().round(3).to_string())


def real_mode(season):
    M, R = load(season)
    q = quals(M)
    ev_meta = M.groupby("ed").agg(level=("level", "first")).reset_index()
    ev_meta["nteams"] = ev_meta.ed.map(R.groupby("ed").team.nunique())
    tg = ev_meta[((ev_meta.level.isin(BIG)) | (ev_meta.nteams >= 24)) & ev_meta.ed.isin(q.ed.unique())]
    sizes = q.groupby("ed").size()
    tg = tg[tg.ed.map(sizes) >= 20]
    rng = np.random.default_rng(season)
    targets = sorted(rng.choice(tg.ed.values, min(NSAMPLE, len(tg)), replace=False))
    q = q.copy(); q["start"] = q.ed.map(M.groupby("ed").start.first())
    variants = tuple(os.environ.get("VARIANTS", "z,event,past").split(","))
    ends = None
    if "past_strict" in variants:
        from vexlib import load_events
        evs = load_events(season)
        assert all(e.get("end") for e in evs), "event without an end date"  # see posthoc_date_check.py
        end_by_event = {e["id"]: e["end"][:10] for e in evs}
        ends = M.groupby("ed").event.first().map(end_by_event)
        q["start"] = q.start.astype(str).str[:10]
    D = e2_on_matches(q, targets, variants=variants, ends=ends)
    out = {}
    for v, d in D.items():
        d.to_parquet(os.path.join(OUT, f"posthoc_strength_{season}_{v}.parquet"))
        s = summarize(d)
        s["ci"] = boot_ratio(d[d.has_own])
        s["ci_all_known"] = boot_ratio(d[d.all_known]) if d.all_known.sum() > 200 else [np.nan, np.nan]
        out[v] = s
        print(season, v, s, flush=True)
    path = os.path.join(OUT, f"posthoc_strength_{season}.json")
    old = json.load(open(path)) if os.path.exists(path) else {}
    old.update(out)
    json.dump(old, open(path, "w"), indent=1)


if __name__ == "__main__":
    if sys.argv[1] == "sim":
        sim_mode()
    else:
        for s in sys.argv[2:]:
            real_mode(int(s))
