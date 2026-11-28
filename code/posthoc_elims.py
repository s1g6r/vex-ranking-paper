"""Post-hoc (added after the plan was frozen, not a confirmatory test).

Elimination matches, predicted from what is known when qualification ends, scored with probabilities.
Two questions a referee asks of the frozen E3 result:
  (1) does ridge OPR still add information once the official rank is known?
  (2) how do season-long ratings, the kind an organizer could publish, compare?

Per elimination match (red minus blue), features:
  rank   sum of the two teams' rank percentiles at the event (1 = first, 0 = last)
  ropr   sum of in-event ridge OPR, divided by the event's ridge OPR spread
  prior  sum of leave-one-event-out season strengths (z units; the E2 measure; uses later events too)
  elo0   chronological Elo before the event (only matches from events that started earlier)
  elo1   the same Elo updated through this event's qualification matches
Models are logistic regressions without intercept (red/blue is arbitrary), scored by log-loss, Brier
score and accuracy under 5-fold cross-validation grouped by event. Rank + ropr is also fitted on all
data with event-clustered standard errors to test the ropr coefficient.
Elo's K is chosen on the exploration season (Push Back) only, by qualification-match log-loss, and then
used unchanged for the other seasons.
Usage: python posthoc_elims.py tuneK | python posthoc_elims.py build SEASON | python posthoc_elims.py score SEASON...
"""
import os, sys, json
import numpy as np, pandas as pd

sys.path.insert(0, os.path.dirname(__file__))
from real import load, quals, alliance_rows, season_ratings, in_event_ratings, BIG

OUT = os.path.join(os.path.dirname(__file__), "..", "out")
KGRID = [8, 16, 24, 32, 48, 64, 96]


def ordered_matches(M):
    M = M[~((M.rs == 0) & (M.bs == 0))].copy()
    M = M[M[["red1", "red2", "blue1", "blue2"]].notna().all(axis=1)]
    M["rord"] = np.where(M["round"] == 2, 0, 1)
    return M.sort_values(["start", "ed", "rord", "round", "instance", "matchnum"])


def elo_pass(M, K, targets=None, score_quals=False):
    """Run Elo through the season in time order. Returns snapshots for target events and, optionally,
    the log-loss of predicting each qualification match before it is used."""
    R = {}
    snap = {}
    ll, nll = 0.0, 0
    for ed, g in M.groupby("ed", sort=False):
        is_t = targets is not None and ed in targets
        teams = set(g[["red1", "red2", "blue1", "blue2"]].values.ravel())
        if is_t:
            snap[ed] = {"pre": {t: R.get(t, 1500.0) for t in teams}}
        for rnd_is_elim, gg in g.groupby("rord", sort=True):
            if rnd_is_elim == 1 and is_t:
                snap[ed]["post"] = {t: R.get(t, 1500.0) for t in teams}
            for r1, r2, b1, b2, rs, bs in gg[["red1", "red2", "blue1", "blue2", "rs", "bs"]].itertuples(index=False):
                ra = R.get(r1, 1500.0) + R.get(r2, 1500.0)
                rb = R.get(b1, 1500.0) + R.get(b2, 1500.0)
                e = 1.0 / (1.0 + 10 ** ((rb - ra) / 400.0))
                s = 1.0 if rs > bs else 0.5 if rs == bs else 0.0
                if score_quals and rnd_is_elim == 0 and s != 0.5:
                    p = min(max(e, 1e-6), 1 - 1e-6)
                    ll -= s * np.log(p) + (1 - s) * np.log(1 - p); nll += 1
                d = K * (s - e)
                for t in (r1, r2):
                    R[t] = R.get(t, 1500.0) + d
                for t in (b1, b2):
                    R[t] = R.get(t, 1500.0) - d
        if is_t and "post" not in snap[ed]:
            snap[ed]["post"] = {t: R.get(t, 1500.0) for t in teams}
    return snap, (ll / max(nll, 1))


def tuneK():
    M, _ = load(197)
    M = ordered_matches(M)
    res = {K: elo_pass(M, K, score_quals=True)[1] for K in KGRID}
    best = min(res, key=res.get)
    json.dump({"season": 197, "logloss_by_K": res, "K": best}, open(os.path.join(OUT, "posthoc_eloK.json"), "w"), indent=1)
    print(res, "best K", best)


def build(season):
    K = json.load(open(os.path.join(OUT, "posthoc_eloK.json")))["K"]
    M, R = load(season)
    q = quals(M)
    a = alliance_rows(q)
    all_teams = sorted(set(a.t1) | set(a.t2))
    tix = {t: i for i, t in enumerate(all_teams)}
    ev_meta = M.groupby("ed").agg(level=("level", "first")).reset_index()
    ev_meta["nteams"] = ev_meta.ed.map(R.groupby("ed").team.nunique())
    targets = ev_meta[(ev_meta.level.isin(BIG)) | (ev_meta.nteams >= 24)]
    targets = set(targets[targets.ed.isin(q.ed.unique())].ed)
    snap, _ = elo_pass(ordered_matches(M), K, targets=targets)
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
        ier, _ = in_event_ratings(qe, teams)
        ier = ier.set_index("team")
        rsd = ier.ropr.std() or 1.0
        loo, cnt = season_ratings(a, tix, drop_ed=ed)
        prior = pd.Series(loo, index=all_teams); pc = pd.Series(cnt, index=all_teams)
        nt = len(Re)
        for _, m in el.iterrows():
            red, blue = [m.red1, m.red2], [m.blue1, m.blue2]
            if not all(t in ier.index and t in Re.index for t in red + blue):
                continue
            pct = lambda t: 1 - (Re.loc[t, "rank"] - 1) / max(nt - 1, 1)
            known = lambda t: pc.get(t, 0) >= 6
            pv = lambda t: prior[t] if known(t) else 0.0
            S = snap.get(ed, {})
            rows.append(dict(season=season, ed=ed, red_won=float(m.rs > m.bs), teams=nt,
                             rank=sum(map(pct, red)) - sum(map(pct, blue)),
                             ropr=(ier.loc[red, "ropr"].sum() - ier.loc[blue, "ropr"].sum()) / rsd,
                             prior=sum(map(pv, red)) - sum(map(pv, blue)),
                             prior_known=all(known(t) for t in red + blue),
                             elo0=(sum(S["pre"][t] for t in red) - sum(S["pre"][t] for t in blue)) / 400 * np.log(10),
                             elo1=(sum(S["post"][t] for t in red) - sum(S["post"][t] for t in blue)) / 400 * np.log(10)))
    D = pd.DataFrame(rows)
    D.to_parquet(os.path.join(OUT, f"posthoc_elims_{season}.parquet"))
    print(season, "elim matches", len(D), "events", D.ed.nunique(), flush=True)


MODELS = {"rank": ["rank"], "ropr": ["ropr"], "rank+ropr": ["rank", "ropr"], "elo0": ["elo0"], "elo1": ["elo1"],
          "prior": ["prior"], "prior+ropr": ["prior", "ropr"], "elo0+ropr": ["elo0", "ropr"],
          "rank+elo1": ["rank", "elo1"], "rank+ropr+elo0": ["rank", "ropr", "elo0"]}


def cv_scores(D, cols, folds=5, seed=0):
    from sklearn.linear_model import LogisticRegression
    ev = D.ed.unique()
    rng = np.random.default_rng(seed)
    fold_of = dict(zip(ev, rng.permutation(len(ev)) % folds))
    f = D.ed.map(fold_of).values
    p = np.zeros(len(D))
    for k in range(folds):
        tr, te = f != k, f == k
        lr = LogisticRegression(fit_intercept=False, C=1e6, max_iter=1000).fit(D.loc[tr, cols].values, D.red_won.values[tr])
        p[te] = lr.predict_proba(D.loc[te, cols].values)[:, 1]
    y = D.red_won.values
    pc = np.clip(p, 1e-6, 1 - 1e-6)
    return p, dict(logloss=float(-np.mean(y * np.log(pc) + (1 - y) * np.log(1 - pc))),
                   brier=float(np.mean((p - y) ** 2)), acc=float(np.mean((p > 0.5) == (y == 1))))


def score(seasons):
    import statsmodels.api as sm
    out = {}
    for s in seasons:
        D = pd.read_parquet(os.path.join(OUT, f"posthoc_elims_{s}.parquet")).reset_index(drop=True)
        res = {"n": len(D), "events": int(D.ed.nunique())}
        preds = {}
        for name, cols in MODELS.items():
            preds[name], res[name] = cv_scores(D, cols)
        # event-cluster bootstrap of the log-loss gain of rank+ropr over rank, and of elo1 over rank
        y = D.red_won.values
        ll = lambda p: -(y * np.log(np.clip(p, 1e-6, 1)) + (1 - y) * np.log(np.clip(1 - p, 1e-6, 1)))
        gains = {k: ll(preds["rank"]) - ll(preds[k]) for k in ["rank+ropr", "ropr", "elo1", "rank+ropr+elo0"]}
        ev = D.ed.values; uev = np.unique(ev); idx = {e: np.where(ev == e)[0] for e in uev}
        rng = np.random.default_rng(1)
        boots = {k: [] for k in gains}
        for _ in range(1000):
            take = np.concatenate([idx[e] for e in rng.choice(uev, len(uev))])
            for k in gains:
                boots[k].append(gains[k][take].mean())
        for k in gains:
            res[f"gain_{k}"] = [float(gains[k].mean()), float(np.percentile(boots[k], 2.5)), float(np.percentile(boots[k], 97.5))]
        # in-sample test of the ropr coefficient given rank, event-clustered
        g = sm.GLM(D.red_won, D[["rank", "ropr"]], family=sm.families.Binomial()).fit(
            cov_type="cluster", cov_kwds={"groups": pd.factorize(D.ed)[0]})
        res["glm_rank_ropr"] = {"coef": g.params.to_dict(), "z": g.tvalues.to_dict(), "p": g.pvalues.to_dict()}
        # restricted to matches where all four teams have a season prior
        K = D[D.prior_known].reset_index(drop=True)
        res["known_only"] = {"n": len(K), **{n: cv_scores(K, MODELS[n])[1] for n in ["rank", "ropr", "prior", "prior+ropr", "elo1"]}}
        out[str(s)] = res
        print(s, len(D), {k: round(res[k]["logloss"], 4) for k in MODELS}, "gain rank+ropr", np.round(res["gain_rank+ropr"], 4),
              "z ropr", round(res["glm_rank_ropr"]["z"]["ropr"], 1), flush=True)
    json.dump(out, open(os.path.join(OUT, "posthoc_elims.json"), "w"), indent=1)


if __name__ == "__main__":
    if sys.argv[1] == "tuneK":
        tuneK()
    elif sys.argv[1] == "build":
        for s in sys.argv[2:]:
            build(int(s))
    else:
        score([int(x) for x in sys.argv[2:]])
