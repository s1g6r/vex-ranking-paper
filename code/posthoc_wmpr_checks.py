"""Post-hoc (third outside review): numerical checks for the WMPR / margin-model pseudo-inverse fix.

The signed design D (+1 for both red teams, -1 for both blue) has G = D'D singular: the constant vector
is always in its null space, and an event whose match graph splits into several disconnected groups of
teams has one null direction per group. posthoc_decompose.margin_fit and posthoc_sim.wmpr use
pinv(G, rcond=1e-10, hermitian=True). For every real target event and for simulated events this script
records:
  - the number of connected groups of teams (expected null-space dimension)
  - the effective rank at the chosen cutoff, and whether rank = n - groups
  - the largest "null" eigenvalue and the smallest non-null eigenvalue, relative to the largest, which
    show how wide the safe range of cutoffs is
  - the estimated penalty and the ratings at cutoffs 1e-6, 1e-8, 1e-10 (used) and 1e-12, and with NumPy's
    default cutoff, and whether the top-8 set and the rating order change
Usage: python posthoc_wmpr_checks.py SEASON... -> out/posthoc_wmpr_checks.json, out/posthoc_wmpr_checks_events.csv
"""
import os, sys, json
import numpy as np, pandas as pd
from scipy.sparse.csgraph import connected_components
from scipy.sparse import csr_matrix
from scipy.stats import spearmanr

sys.path.insert(0, os.path.dirname(__file__))
OUT = os.path.join(os.path.dirname(__file__), "..", "out")
TOLS = [1e-6, 1e-8, 1e-10, 1e-12, None]  # None = NumPy default


def design(mt, n):
    k = len(mt); D = np.zeros((k, n))
    np.add.at(D, (np.arange(k), mt[:, 0]), 1); np.add.at(D, (np.arange(k), mt[:, 1]), 1)
    np.add.at(D, (np.arange(k), mt[:, 2]), -1); np.add.at(D, (np.arange(k), mt[:, 3]), -1)
    return D


def fit(D, y, tol):
    n = D.shape[1]; k = len(y); G = D.T @ D
    Gp = np.linalg.pinv(G) if tol is None else np.linalg.pinv(G, rcond=tol, hermitian=True)
    c_ls = Gp @ D.T @ y
    s2 = ((y - D @ c_ls) ** 2).sum() / max(k - (n - 1), 1)
    vt = max(c_ls.var(ddof=1) - s2 * np.mean(np.diag(Gp)), 1e-6 * s2)
    lam = float(np.clip(s2 / vt, 0.25, 50))
    c = np.linalg.solve(G + lam * np.eye(n), D.T @ y)
    return lam, c - c.mean()


def check(mt, y, n):
    D = design(mt, n); G = D.T @ D
    # adjacency: teams that appear in the same match are linked
    rows, cols = [], []
    for a in range(4):
        for b in range(4):
            if a != b:
                rows.append(mt[:, a]); cols.append(mt[:, b])
    A = csr_matrix((np.ones(sum(len(r) for r in rows)), (np.concatenate(rows), np.concatenate(cols))), shape=(n, n))
    groups = connected_components(A, directed=False)[0]
    ev = np.sort(np.abs(np.linalg.eigvalsh(G))); top = ev[-1]
    null = ev[:groups]; nonnull = ev[groups:]
    r = dict(n=n, matches=len(mt), groups=int(groups), null_max_rel=float(null.max() / top),
             nonnull_min_rel=float(nonnull.min() / top) if len(nonnull) else np.nan,
             rank_at_1e10=int((ev > 1e-10 * top).sum()))
    fits = {str(t): fit(D, y, t) for t in TOLS}
    lam0, c0 = fits["1e-10"]
    r["lam_1e10"] = lam0
    top8 = set(np.argsort(-c0)[:8])
    for t in TOLS:
        lam, c = fits[str(t)]
        key = "default" if t is None else f"{t:.0e}"
        r[f"lam_{key}"] = lam
        r[f"same_top8_{key}"] = set(np.argsort(-c)[:8]) == top8
        r[f"rho_{key}"] = float(spearmanr(c, c0)[0])
    return r


def real(season):
    from posthoc_elims2 import load, quals
    M, R = load(season)
    q = quals(M)
    rows = []
    for ed, qe in q.groupby("ed"):
        teams = sorted(set(qe[["red1", "red2", "blue1", "blue2"]].values.ravel()))
        if len(teams) < 12 or len(qe) < 20:
            continue
        ix = {t: i for i, t in enumerate(teams)}
        mt = qe[["red1", "red2", "blue1", "blue2"]].apply(lambda c: c.map(ix)).values
        r = check(mt, (qe.rs - qe.bs).values.astype(float), len(teams))
        r.update(season=season, ed=ed); rows.append(r)
    return rows


def simulated(reps=200):
    from posthoc_sim import schedule
    from sim import play
    rng = np.random.default_rng(11); rows = []
    for snr in [0.7, 1.3]:
        for _ in range(reps):
            n = 32; mt, _ = schedule(n, 8, rng); o = rng.normal(0, snr, n)
            rs, bs, *_ = play(o, mt, rng, -1.8, 0.8)
            r = check(mt, (rs - bs).astype(float), n); r.update(season=f"sim_snr{snr}", ed=""); rows.append(r)
    return rows


if __name__ == "__main__":
    rows = simulated()
    for s in [int(x) for x in sys.argv[1:]]:
        rows += real(s); print(s, flush=True)
    E = pd.DataFrame(rows)
    E.to_csv(os.path.join(OUT, "posthoc_wmpr_checks_events.csv"), index=False)
    summ = {}
    for s, g in E.groupby("season"):
        d = dict(events=int(len(g)), share_rank_equals_n_minus_groups=float((g.rank_at_1e10 == g.n - g.groups).mean()),
                 events_disconnected=int((g.groups > 1).sum()), null_max_rel_max=float(g.null_max_rel.max()),
                 nonnull_min_rel_min=float(g.nonnull_min_rel.min()), lam_1e10_median=float(g.lam_1e10.median()),
                 # events whose extra zero directions come from fewer matches than teams or teams that
                 # always share an alliance: those directions are exactly zero too (below 1e-15)
                 events_extra_null=int((g.rank_at_1e10 != g.n - g.groups).sum()),
                 extra_null_max_rel=float(g[g.rank_at_1e10 != g.n - g.groups].nonnull_min_rel.max()) if (g.rank_at_1e10 != g.n - g.groups).any() else 0.0,
                 nonnull_min_rel_regular=float(g[g.rank_at_1e10 == g.n - g.groups].nonnull_min_rel.min()))
        for t in ["1e-06", "1e-08", "1e-12", "default"]:
            d[f"share_same_top8_{t}"] = float(g[f"same_top8_{t}"].mean())
            d[f"min_rho_{t}"] = float(g[f"rho_{t}"].min())
            d[f"share_lam_equal_{t}"] = float(np.isclose(g[f"lam_{t}"], g.lam_1e10).mean())
        d["share_default_lam_at_floor"] = float((g["lam_default"] <= 0.25 + 1e-12).mean())
        summ[str(s)] = d
        print(s, {k: (round(v, 4) if isinstance(v, float) else v) for k, v in d.items()})
    json.dump(summ, open(os.path.join(OUT, "posthoc_wmpr_checks.json"), "w"), indent=1)
