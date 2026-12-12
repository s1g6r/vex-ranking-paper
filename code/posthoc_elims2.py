"""Post-hoc (added after an outside review): elimination prediction, tightened.

Rebuilds the same elimination rows as posthoc_elims.py (same targets, same order, same exclusions) and adds:
  elo0s  chronological Elo using only events that had ENDED before the target event started, so no
         overlapping event can leak later matches into a "pre-event" rating
  wmpr   in-event signed winning-margin rating (Lim et al.'s WMPR), ridge with the estimated penalty
Then scores, with event-grouped 5-fold cross-validation and paired event-bootstrap intervals:
  every increment the paper reports, and a chronological check (fit on the first half of the season's
  events by date, test on the second half).
Usage: python posthoc_elims2.py build SEASON... | python posthoc_elims2.py score SEASON...
"""
import os, sys, json
import numpy as np, pandas as pd

sys.path.insert(0, os.path.dirname(__file__))
from real import load, quals, in_event_ratings, BIG
from vexlib import load_events
from posthoc_decompose import margin_fit
from posthoc_elims import ordered_matches, cv_scores

OUT = os.path.join(os.path.dirname(__file__), "..", "out")


def elo_strict(M, K, targets, start_of, end_of):
    """Pre-event Elo for each target using only events whose end date is before the target's start."""
    Mo = ordered_matches(M)
    groups = {ed: g for ed, g in Mo.groupby("ed", sort=False)}
    by_end = sorted(groups, key=lambda e: (end_of[e], start_of[e], e))
    R = {}; i = 0; snap = {}
    for ed in sorted(targets, key=lambda e: (start_of[e], e)):
        while i < len(by_end) and end_of[by_end[i]] < start_of[ed]:
            for r1, r2, b1, b2, rs, bs in groups[by_end[i]][["red1", "red2", "blue1", "blue2", "rs", "bs"]].itertuples(index=False):
                ra = R.get(r1, 1500.0) + R.get(r2, 1500.0); rb = R.get(b1, 1500.0) + R.get(b2, 1500.0)
                e = 1.0 / (1.0 + 10 ** ((rb - ra) / 400.0)); s = 1.0 if rs > bs else 0.5 if rs == bs else 0.0
                d = K * (s - e)
                for t in (r1, r2): R[t] = R.get(t, 1500.0) + d
                for t in (b1, b2): R[t] = R.get(t, 1500.0) - d
            i += 1
        teams = set(groups[ed][["red1", "red2", "blue1", "blue2"]].values.ravel()) if ed in groups else set()
        snap[ed] = {t: R.get(t, 1500.0) for t in teams}
    return snap


def build(season):
    K = json.load(open(os.path.join(OUT, "posthoc_eloK.json")))["K"]
    M, R = load(season)
    q = quals(M)
    ev = {e["id"]: e for e in load_events(season)}
    ed_event = M.groupby("ed").event.first()
    start_of = {ed: (ev[e].get("start") or "")[:10] for ed, e in ed_event.items()}
    # no fallback to the start date; posthoc_date_check.py confirms no event in the five seasons lacks an end date
    missing = [ed for ed, e in ed_event.items() if not ev[e].get("end")]
    assert not missing, f"events without an end date: {missing[:5]}"
    end_of = {ed: ev[e]["end"][:10] for ed, e in ed_event.items()}
    ev_meta = M.groupby("ed").agg(level=("level", "first")).reset_index()
    ev_meta["nteams"] = ev_meta.ed.map(R.groupby("ed").team.nunique())
    targets = ev_meta[(ev_meta.level.isin(BIG)) | (ev_meta.nteams >= 24)]
    targets = set(targets[targets.ed.isin(q.ed.unique())].ed)
    snap = elo_strict(M, K, targets, start_of, end_of)
    rows = []
    for ed in sorted(targets):
        qe = q[q.ed == ed]
        teams = sorted(set(qe[["red1", "red2", "blue1", "blue2"]].values.ravel()))
        if len(teams) < 12 or len(qe) < 20:
            continue
        el = M[(M.ed == ed) & (M["round"].isin([3, 4, 5, 6, 7])) & (M.rs != M.bs)]
        if el.empty:
            continue
        Re = R[R.ed == ed].set_index("team")
        ier, _ = in_event_ratings(qe, teams); ier = ier.set_index("team")
        ix = {t: i for i, t in enumerate(teams)}
        mt = qe[["red1", "red2", "blue1", "blue2"]].apply(lambda c: c.map(ix)).values
        c, sig, _, _ = margin_fit(mt, qe.rs.values.astype(float), qe.bs.values.astype(float), len(teams))
        wm = pd.Series(c, index=teams); wsd = wm.std() or 1.0
        for _, m in el.iterrows():
            red, blue = [m.red1, m.red2], [m.blue1, m.blue2]
            if not all(t in ier.index and t in Re.index for t in red + blue):
                continue
            S = snap.get(ed, {})
            g = lambda t: S.get(t, 1500.0)
            rows.append(dict(ed=ed, start=start_of[ed],
                             elo0s=(g(red[0]) + g(red[1]) - g(blue[0]) - g(blue[1])) / 400 * np.log(10),
                             wmpr=(wm[red].sum() - wm[blue].sum()) / wsd))
    A = pd.DataFrame(rows)
    B = pd.read_parquet(os.path.join(OUT, f"posthoc_elims_{season}.parquet")).reset_index(drop=True)
    assert len(A) == len(B) and (A.ed.values == B.ed.values).all(), (len(A), len(B))
    B["elo0s"] = A.elo0s.values; B["wmpr"] = A.wmpr.values; B["start"] = A.start.values
    B.to_parquet(os.path.join(OUT, f"posthoc_elims2_{season}.parquet"))
    changed = (np.abs(B.elo0s - B.elo0) > 1e-9).mean()
    print(season, len(B), "rows; share of rows whose pre-event Elo changed under the strict rule", round(changed, 3), flush=True)


MODELS = {"rank": ["rank"], "ropr": ["ropr"], "wmpr": ["wmpr"], "rank+ropr": ["rank", "ropr"],
          "elo0": ["elo0"], "elo0s": ["elo0s"], "elo0+ropr": ["elo0", "ropr"], "elo0s+ropr": ["elo0s", "ropr"]}
PAIRS = [("rank", "rank+ropr"), ("rank", "ropr"), ("ropr", "elo0s+ropr"), ("rank", "wmpr"), ("wmpr", "ropr"),
         ("ropr", "rank+ropr")]


def score(seasons):
    from sklearn.linear_model import LogisticRegression
    out = {}
    for s in seasons:
        D = pd.read_parquet(os.path.join(OUT, f"posthoc_elims2_{s}.parquet")).reset_index(drop=True)
        y = D.red_won.values
        res = {"n": int(len(D)), "events": int(D.ed.nunique()), "elo_changed_share": float((np.abs(D.elo0s - D.elo0) > 1e-9).mean())}
        P = {}
        for nm, cols in MODELS.items():
            P[nm], res[nm] = cv_scores(D, cols)
        ll = lambda p: -(y * np.log(np.clip(p, 1e-6, 1)) + (1 - y) * np.log(np.clip(1 - p, 1e-6, 1)))
        br = lambda p: (p - y) ** 2
        ev = D.ed.values; uev = np.unique(ev); idx = {e: np.where(ev == e)[0] for e in uev}
        rng = np.random.default_rng(3)
        boots = [np.concatenate([idx[e] for e in rng.choice(uev, len(uev))]) for _ in range(1000)]
        for a, b in PAIRS:
            for nm, f in (("ll", ll), ("brier", br)):
                g = f(P[a]) - f(P[b])
                bs = [g[t].mean() for t in boots]
                res[f"gain_{nm}_{a}_to_{b}"] = [float(g.mean()), float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))]
        # chronological: fit on the earlier half of events by start date, test on the later half
        evs = D.groupby("ed").start.first().sort_values()
        cut = set(evs.index[: len(evs) // 2])
        tr = D.ed.isin(cut).values
        chrono = {}
        for nm in ["rank", "ropr", "rank+ropr", "elo0s+ropr"]:
            cols = MODELS[nm]
            lr = LogisticRegression(fit_intercept=False, C=1e6, max_iter=1000).fit(D.loc[tr, cols].values, y[tr])
            p = lr.predict_proba(D.loc[~tr, cols].values)[:, 1]
            chrono[nm] = dict(logloss=float(ll_np(p, y[~tr])), acc=float(np.mean((p > 0.5) == (y[~tr] == 1))))
        res["chrono"] = chrono; res["chrono_test_n"] = int((~tr).sum())
        out[str(s)] = res
        print(s, {k: round(res[k]["logloss"], 4) for k in MODELS}, "chrono", {k: round(v["logloss"], 4) for k, v in chrono.items()},
              "elo0s+ropr vs ropr", np.round(res["gain_ll_ropr_to_elo0s+ropr"], 4), flush=True)
    json.dump(out, open(os.path.join(OUT, "posthoc_elims2.json"), "w"), indent=1)


def ll_np(p, y):
    p = np.clip(p, 1e-6, 1 - 1e-6)
    return -np.mean(y * np.log(p) + (1 - y) * np.log(1 - p))


if __name__ == "__main__":
    if sys.argv[1] == "build":
        for s in sys.argv[2:]:
            build(int(s))
    else:
        score([int(x) for x in sys.argv[2:]])
