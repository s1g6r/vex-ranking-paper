"""Post-hoc (added after the second outside review): strict timing for the next-event and
chronological checks, and parent-event grouping.

1. Next-event (E5). The frozen routine pairs each team-event with the team's next event by start date.
   It never checks that the source event ended before the target began, so a long league can be
   paired with a tournament held while the league was still running. Here the frozen pairs are kept
   only when source end date < target start date (a same-day end, or a missing date, is dropped).
   The frozen differences and team-bootstrap intervals (same function, same seed, same reps) are
   recomputed on the retained pairs. The frozen result is left as it was.
2. Chronological check for elimination prediction. Choose a date cutoff (the median start date of the
   season's target parent events). Train only on parent events that ENDED before the cutoff, test only
   on parent events that STARTED on or after it, discard events that cross the cutoff. All divisions
   of a parent event stay on the same side. The logistic model is fit on training rows only.
3. Parent-event grouping. Re-run the cross-validation with folds grouped by parent event (not
   event-division), and the paired gains with a parent-event cluster bootstrap.
Usage: python posthoc_timing.py SEASON...
"""
import os, sys, json
import numpy as np, pandas as pd

sys.path.insert(0, os.path.dirname(__file__))
from vexlib import load_events
from scipy.stats import rankdata


def boot_ci(df, fn_cols, by="team", reps=200, seed=0):
    """Same resampling as analyze.boot_ci (same seed, same group order, same draws), done on arrays
    so it runs in seconds. fn_cols = (x1, x2, y): statistic is spearman(x2, y) - spearman(x1, y)."""
    rng = np.random.default_rng(seed)
    groups = df[by].unique()
    pos = {g: i for i, g in enumerate(groups)}
    codes = df[by].map(pos).values
    order = np.argsort(codes, kind="stable"); bounds = np.searchsorted(codes[order], np.arange(len(groups) + 1))
    x1, x2, y = (df[c].values[order] for c in fn_cols)
    vals = []
    for _ in range(reps):
        pick = rng.choice(len(groups), len(groups), replace=True)
        ix = np.concatenate([np.arange(bounds[p], bounds[p + 1]) for p in pick])
        ry = rankdata(y[ix])
        vals.append(np.corrcoef(rankdata(x2[ix]), ry)[0, 1] - np.corrcoef(rankdata(x1[ix]), ry)[0, 1])
    return np.percentile(vals, [2.5, 97.5])

OUT = os.path.join(os.path.dirname(__file__), "..", "out")


def dates(season):
    ev = {str(e["id"]): e for e in load_events(season)}
    st = {k: (e.get("start") or "")[:10] or None for k, e in ev.items()}
    # no fallback to the start date: a missing end date stays missing and the pair is dropped
    en = {k: (e.get("end") or "")[:10] or None for k, e in ev.items()}
    return st, en


def diffs(D):
    d = D.dropna(subset=["pct", "ropr_z", "next_ropr_z"])
    f = lambda x: (x[["ropr_z", "next_ropr_z"]].corr(method="spearman").iloc[0, 1]
                   - x[["pct", "next_ropr_z"]].corr(method="spearman").iloc[0, 1])
    d2 = D.dropna(subset=["pct", "ropr_z", "next_pct"])
    g = lambda x: (x[["ropr_z", "next_pct"]].corr(method="spearman").iloc[0, 1]
                   - x[["pct", "next_pct"]].corr(method="spearman").iloc[0, 1])
    r = {"pairs": int(len(D)), "teams": int(D.team.nunique())}
    r["diff_ropr_vs_pct"] = float(f(d)); r["diff_ropr_vs_pct_ci"] = [float(x) for x in boot_ci(d, ("pct", "ropr_z", "next_ropr_z"))]
    r["diff_ropr_vs_pct_nextrank"] = float(g(d2))
    r["diff_ropr_vs_pct_nextrank_ci"] = [float(x) for x in boot_ci(d2, ("pct", "ropr_z", "next_pct"))]
    for tgt in ["next_ropr_z", "next_pct"]:
        for c in ["pct", "ropr_z"]:
            dd = D.dropna(subset=[c, tgt]); r[f"{c}->{tgt}"] = float(dd[[c, tgt]].corr(method="spearman").iloc[0, 1])
    return r


def next_event_strict(season):
    st, en = dates(season)
    D = pd.read_parquet(os.path.join(OUT, f"nextevent_{season}.parquet"))
    ev = lambda s: s.astype(str).str.split("_").str[0]
    D["src_end"] = ev(D.ed).map(en); D["tgt_start"] = ev(D.next_ed).map(st)
    known = D.src_end.notna() & D.tgt_start.notna()
    keep = known & (D.src_end < D.tgt_start)
    same_parent = ev(D.ed) == ev(D.next_ed)
    out = {"frozen": diffs(D), "strict": diffs(D[keep]),
           "removed_pairs": int((~keep).sum()), "removed_unknown_date": int((~known).sum()),
           "removed_same_day": int((known & (D.src_end == D.tgt_start)).sum()),
           "removed_overlap": int((known & (D.src_end > D.tgt_start)).sum()),
           "removed_same_parent_event": int(same_parent.sum()),
           "teams_lost": int(D.team.nunique() - D[keep].team.nunique()),
           "share_removed": float((~keep).mean())}
    return out


def ll(p, y):
    p = np.clip(p, 1e-6, 1 - 1e-6)
    return -(y * np.log(p) + (1 - y) * np.log(1 - p))


def chrono_strict(season, D, st, en):
    from sklearn.linear_model import LogisticRegression
    from posthoc_elims2 import MODELS
    parent = D.ed.astype(str).str.split("_").str[0]
    ps, pe = parent.map(st), parent.map(en)
    ok = ps.notna() & pe.notna()
    cutoff = np.sort(pd.Series(ps[ok].values, index=parent[ok].values).groupby(level=0).first().values)
    cutoff = cutoff[len(cutoff) // 2]
    tr = (ok & (pe < cutoff)).values
    te = (ok & (ps >= cutoff)).values
    y = D.red_won.values
    res = {"cutoff": str(cutoff), "latest_train_end": str(pe[tr].max()), "earliest_test_start": str(ps[te].min()),
           "train_n": int(tr.sum()), "test_n": int(te.sum()), "dropped_crossing_n": int((~tr & ~te).sum()),
           "train_parent_events": int(parent[tr].nunique()), "test_parent_events": int(parent[te].nunique()),
           "dropped_crossing_parent_events": int(parent[~tr & ~te].nunique())}
    assert res["latest_train_end"] < res["earliest_test_start"]
    P = {}
    for nm in ["rank", "ropr", "rank+ropr", "wmpr", "elo0s+ropr"]:
        cols = MODELS[nm]
        lr = LogisticRegression(fit_intercept=False, C=1e6, max_iter=1000).fit(D.loc[tr, cols].values, y[tr])
        P[nm] = lr.predict_proba(D.loc[te, cols].values)[:, 1]
        res[nm] = dict(logloss=float(ll(P[nm], y[te]).mean()), acc=float(np.mean((P[nm] > 0.5) == (y[te] == 1))))
    # paired cluster bootstrap over test parent events
    pt = parent[te].values; up = np.unique(pt); idx = {e: np.where(pt == e)[0] for e in up}
    rng = np.random.default_rng(5)
    boots = [np.concatenate([idx[e] for e in rng.choice(up, len(up))]) for _ in range(1000)]
    for a, b in [("rank", "ropr"), ("rank", "rank+ropr"), ("ropr", "elo0s+ropr")]:
        g = ll(P[a], y[te]) - ll(P[b], y[te])
        bs = [g[t].mean() for t in boots]
        res[f"gain_ll_{a}_to_{b}"] = [float(g.mean()), float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))]
    return res


def parent_grouped(D):
    """Cross-validation with folds grouped by parent event; paired gains with a parent-event cluster bootstrap."""
    from sklearn.linear_model import LogisticRegression
    from posthoc_elims2 import MODELS
    parent = D.ed.astype(str).str.split("_").str[0].values
    up = np.unique(parent)
    rng = np.random.default_rng(0)
    fold = dict(zip(up, rng.permutation(len(up)) % 5))
    f = np.array([fold[p] for p in parent]); y = D.red_won.values
    P = {}; res = {"parent_events": int(len(up)), "event_divisions": int(D.ed.nunique()),
                   "multi_division_parents": int((pd.Series(D.ed.values).groupby(parent).nunique() > 1).sum())}
    for nm in ["rank", "ropr", "rank+ropr", "wmpr", "elo0s+ropr"]:
        p = np.zeros(len(D))
        for k in range(5):
            lr = LogisticRegression(fit_intercept=False, C=1e6, max_iter=1000).fit(D.loc[f != k, MODELS[nm]].values, y[f != k])
            p[f == k] = lr.predict_proba(D.loc[f == k, MODELS[nm]].values)[:, 1]
        P[nm] = p; res[nm] = dict(logloss=float(ll(p, y).mean()))
    idx = {e: np.where(parent == e)[0] for e in up}
    rng = np.random.default_rng(3)
    boots = [np.concatenate([idx[e] for e in rng.choice(up, len(up))]) for _ in range(1000)]
    for a, b in [("rank", "ropr"), ("rank", "rank+ropr"), ("ropr", "elo0s+ropr")]:
        g = ll(P[a], y) - ll(P[b], y)
        bs = [g[t].mean() for t in boots]
        res[f"gain_ll_{a}_to_{b}"] = [float(g.mean()), float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))]
    return res


if __name__ == "__main__":
    out = {}
    for s in [int(x) for x in sys.argv[1:]]:
        st, en = dates(s)
        D = pd.read_parquet(os.path.join(OUT, f"posthoc_elims2_{s}.parquet")).reset_index(drop=True)
        out[str(s)] = {"next_event": next_event_strict(s), "chrono_strict": chrono_strict(s, D, st, en),
                       "parent_grouped": parent_grouped(D)}
        r = out[str(s)]
        print(s, "E5 removed", r["next_event"]["removed_pairs"], "of", r["next_event"]["frozen"]["pairs"],
              "diff frozen/strict", round(r["next_event"]["frozen"]["diff_ropr_vs_pct_nextrank"], 4),
              round(r["next_event"]["strict"]["diff_ropr_vs_pct_nextrank"], 4), r["next_event"]["strict"]["diff_ropr_vs_pct_nextrank_ci"],
              "| chrono", {k: round(v["logloss"], 4) for k, v in r["chrono_strict"].items() if isinstance(v, dict)},
              r["chrono_strict"]["train_n"], r["chrono_strict"]["test_n"], r["chrono_strict"]["dropped_crossing_n"],
              "| parent gain", np.round(r["parent_grouped"]["gain_ll_rank_to_ropr"], 4), flush=True)
    json.dump(out, open(os.path.join(OUT, "posthoc_timing.json"), "w"), indent=1)
