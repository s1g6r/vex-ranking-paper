"""Post-hoc (added after an outside review; not part of the frozen plan).

The original simulator gave ridge OPR the true penalty (lambda = 1/snr^2), which no organizer knows. This
script reruns every simulation the paper reports with the estimator actually used on real data: the
penalty is estimated from each simulated event's own scores (residual variance over noise-corrected
strength variance, clipped to [0.25, 50]), exactly as in real.in_event_ratings. The oracle-penalty version
is kept as a separate, idealized benchmark. Every method is scored on the same simulated events, so
comparisons are paired, and Monte Carlo standard errors are reported for each mean and each difference.

Extra baselines asked for in review:
  winonly  a regularized win-only rating: logistic regression of the match result on the signed team
           design (+1 red, -1 blue), no scores used. Its penalty is tuned on separate simulated events to
           maximize top-eight recovery, which favors it.
  wmpr     the signed winning-margin rating (Lim et al.'s WMPR) with the estimated ridge penalty.

Modes:
  tuneC              choose the win-only penalty            -> out/posthoc_sim_winonly_C.json
  twin SEASON        agreement-matched calibration per season -> out/posthoc_twin_SEASON.csv
  grid               seeding vs matches per team (32 teams)  -> out/posthoc_sim_grid.csv
  fixes              rule changes at both noise levels       -> out/posthoc_sim_fixes.csv
  decompose          where information is lost                -> out/posthoc_sim_decompose.csv
"""
import os, sys, json
import numpy as np, pandas as pd
from scipy.stats import norm, spearmanr

sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "explore"))
from sim import schedule, play, tabulate, official_order, metrics, run_event_swiss

OUT = os.path.join(os.path.dirname(__file__), "..", "out")
ALPHA, BETA = -1.8, 0.8
REPS_TWIN = int(os.environ.get("REPS_TWIN", "4"))


def design(n, matches):
    k = len(matches)
    X = np.zeros((2 * k, n))
    for j, g in enumerate(matches):
        X[2 * j, g[0]] = 1; X[2 * j, g[1]] = 1
        X[2 * j + 1, g[2]] = 1; X[2 * j + 1, g[3]] = 1
    return X


def ridge_fit(X, y, lam):
    n = X.shape[1]
    mu = y.mean() / 2
    return mu + np.linalg.lstsq(X.T @ X + lam * np.eye(n), X.T @ (y - X @ np.full(n, mu)), rcond=None)[0]


def est_lambda(X, y):
    """As real.in_event_ratings: s2 / noise-corrected strength variance, clipped to [0.25, 50]."""
    n = X.shape[1]
    o_ls = ridge_fit(X, y, 1e-6)
    s2 = ((y - X @ o_ls) ** 2).sum() / max(len(y) - n, 1)
    try:
        cov = np.linalg.inv(X.T @ X + 1e-9 * np.eye(n))
        vt = max(o_ls.var(ddof=1) - s2 * np.mean(np.diag(cov)), 1e-6)
    except np.linalg.LinAlgError:
        vt = o_ls.var(ddof=1)
    return float(np.clip(s2 / vt, 0.25, 50))


def signed(n, matches):
    D = np.zeros((len(matches), n))
    for j, g in enumerate(matches):
        D[j, g[0]] += 1; D[j, g[1]] += 1; D[j, g[2]] -= 1; D[j, g[3]] -= 1
    return D


def wmpr(n, matches, rs, bs):
    D = signed(n, matches); y = rs - bs
    # The signed design has a null space (adding a constant to every team changes nothing), so G is singular.
    # An explicit cutoff is needed: with NumPy's default (1e-15 x largest singular value) the zero eigenvalue
    # (~1e-14 in floating point) is sometimes kept, depending on the BLAS build, which wrecks the penalty
    # estimate. Found when the second review could not reproduce the WMPR rows on another machine.
    G = D.T @ D; Gp = np.linalg.pinv(G, rcond=1e-10, hermitian=True)
    c_ls = Gp @ D.T @ y
    s2 = ((y - D @ c_ls) ** 2).sum() / max(len(y) - (n - 1), 1)
    vt = max(c_ls.var(ddof=1) - s2 * np.mean(np.diag(Gp)), 1e-6 * s2)
    lam = float(np.clip(s2 / vt, 0.25, 50))
    return np.linalg.solve(G + lam * np.eye(n), D.T @ y)


def winonly(n, matches, rs, bs, C):
    from sklearn.linear_model import LogisticRegression
    D = signed(n, matches); keep = rs != bs
    yv = (rs > bs).astype(int)[keep]
    if len(np.unique(yv)) < 2:
        return np.zeros(n)
    # symmetric data: add each match from blue's side so the fit has no intercept issue
    Dk = np.vstack([D[keep], -D[keep]]); yk = np.r_[yv, 1 - yv]
    lr = LogisticRegression(C=C, fit_intercept=False, max_iter=500).fit(Dk, yk)
    return lr.coef_[0]


def topk(truth, score, rng, k=8):
    s = score + 1e-9 * rng.random(len(score))
    return metrics(truth, np.argsort(-s), k=k)


def one_event(n, m, snr, alpha, beta, rng, C=None, balance=False, prior_noise=None, want=("base",)):
    o = rng.normal(0, snr, n)
    prior = o + rng.normal(0, prior_noise, n) if balance else None
    mt, fl = schedule(n, m, rng, prior=prior, balance=balance)
    rs, bs, ar, ab, au = play(o, mt, rng, alpha, beta)
    awp_rate = float((ar.mean() + ab.mean()) / 2)
    wp, ap, sp, hi = tabulate(n, mt, fl, rs, bs, ar, ab, au)
    X = design(n, mt); y = np.empty(2 * len(mt)); y[0::2] = rs; y[1::2] = bs
    lam_hat = est_lambda(X, y)
    r_est = ridge_fit(X, y, lam_hat)
    off = official_order(wp, ap, sp, hi, rng)
    res = {"lam_hat": lam_hat, "lam_true": 1 / snr ** 2, "awp_rate": awp_rate}
    res["official"] = metrics(o, off)
    res["official16"] = metrics(o, off, k=16) if n >= 32 else None
    res["ridge_est"] = topk(o, r_est, rng)
    res["ridge_est16"] = topk(o, r_est, rng, k=16) if n >= 32 else None
    res["ridge_oracle"] = topk(o, ridge_fit(X, y, 1 / snr ** 2), rng)
    rank_off = np.empty(n); rank_off[off] = np.arange(n)
    res["agree_rho"] = spearmanr(-rank_off, r_est).correlation
    if "full" in want:
        res["wp_then_ropr"] = metrics(o, np.lexsort((-r_est, -wp)))
        res["wmpr"] = topk(o, wmpr(n, mt, rs, bs), rng)
        if C is not None:
            res["winonly"] = topk(o, winonly(n, mt, rs, bs, C), rng)
    if "decomp" in want:
        from adjusted_wp import adjusted_wins
        wins = np.zeros(n); c = np.zeros(n); mg = np.zeros(n)
        for j, g in enumerate(mt):
            for pos, t in enumerate(g):
                if not fl[j][pos]:
                    continue
                red = pos < 2; partner = g[pos ^ 1]; opps = g[2:] if red else g[:2]
                wins[t] += (rs[j] > bs[j]) if red else (bs[j] > rs[j])
                mg[t] += ((rs[j] - bs[j]) if red else (bs[j] - rs[j])) - o[partner] + o[opps].sum(); c[t] += 1
        res["win_rate"] = topk(o, wins / c, rng)
        res["wins_true_adjusted"] = topk(o, adjusted_wins(n, mt, fl, rs, bs, o, 1.0), rng)
        res["margin_true_adjusted"] = topk(o, mg / c, rng)
    return res


def summarize(results, names, keys, ref="official"):
    """Mean top-8 count per method with Monte Carlo SE, and paired difference vs ref with SE."""
    rows = []
    for nm in names:
        v = np.array([8 * r[nm]["topk"] if not nm.endswith("16") else 16 * r[nm]["topk"] for r in results if r.get(nm)])
        b = np.array([r[nm]["best_in_topk"] for r in results if r.get(nm)])
        d = dict(keys, ranker=nm, mean=v.mean(), se=v.std(ddof=1) / np.sqrt(len(v)), best_missed=1 - b.mean(), reps=len(v))
        if nm != ref and not nm.endswith("16"):
            rv = np.array([8 * r[ref]["topk"] for r in results])
            dd = v - rv
            d["diff_vs_official"] = dd.mean(); d["diff_se"] = dd.std(ddof=1) / np.sqrt(len(dd))
        rows.append(d)
    return rows


def tuneC():
    rng = np.random.default_rng(99)
    res = {}
    for C in [0.05, 0.1, 0.2, 0.5, 1.0, 2.0, 5.0]:
        v = []
        for snr in [0.7, 1.3]:
            for _ in range(150):
                o = rng.normal(0, snr, 32); mt, fl = schedule(32, 8, rng)
                rs, bs, *_ = play(o, mt, rng, ALPHA, BETA)
                v.append(8 * topk(o, winonly(32, mt, rs, bs, C), rng)["topk"])
        res[C] = float(np.mean(v)); print(C, res[C], flush=True)
    best = max(res, key=res.get)
    json.dump({"by_C": res, "C": best}, open(os.path.join(OUT, "posthoc_sim_winonly_C.json"), "w"), indent=1)


def awp_alpha(p, snr, beta=None):
    """Intercept that makes the simulated AWP rate equal p on average.
    The simulator draws AWP with probability Phi(alpha + beta*(o1 + o2)), team strengths o ~ N(0, snr^2).
    Averaged over teams, that probability is Phi(alpha / sqrt(1 + 2 beta^2 snr^2)), so
    alpha = Phi^-1(p) * sqrt(1 + 2 beta^2 snr^2). (The first post-hoc version, like the frozen twin
    scripts, used alpha = Phi^-1(p), which gives a higher rate than p; pointed out in the second review.)
    p = 0 gives alpha = -inf (no AWP at all); p = 1 gives +inf. No clipping."""
    beta = BETA if beta is None else beta
    return float(norm.ppf(p) * np.sqrt(1 + 2 * beta ** 2 * snr ** 2))


TWIN_GRID = [0.3, 0.4, 0.5, 0.7, 0.9, 1.1, 1.4, 1.8]


def twin(season, grid=None, suffix=""):
    """grid/suffix: an extension of the grid is written to posthoc_twin_<s><suffix>.csv with its own seed."""
    C = pd.read_csv(os.path.join(OUT, f"calib_{season}.csv"))
    C = C[C.teams >= 16].reset_index(drop=True)
    rng = np.random.default_rng(5000 + season + (1000 if suffix else 0))
    rows = []
    for snr in (grid or TWIN_GRID):
        for _, ev in C.iterrows():
            n = int(ev.teams); m = max(3, int(round(ev.mpt)))
            alpha = awp_alpha(float(ev.awp_mean), snr)
            for _ in range(REPS_TWIN):
                r = one_event(n, m, snr, alpha, BETA, rng)
                rows.append(dict(snr=snr, teams=n, m=m, awp_target=float(ev.awp_mean), awp_rate=r["awp_rate"],
                                 agree_rho=r["agree_rho"],
                                 off_topk=r["official"]["topk"], ropr_est_topk=r["ridge_est"]["topk"],
                                 ropr_oracle_topk=r["ridge_oracle"]["topk"],
                                 off_best_in_top8=r["official"]["best_in_topk"],
                                 ropr_est_best_in_top8=r["ridge_est"]["best_in_topk"],
                                 lam_hat=r["lam_hat"], lam_true=r["lam_true"]))
        print(season, snr, flush=True)
    pd.DataFrame(rows).to_csv(os.path.join(OUT, f"posthoc_twin_{season}{suffix}.csv"), index=False)


def grid():
    Cw = json.load(open(os.path.join(OUT, "posthoc_sim_winonly_C.json")))["C"]
    rng = np.random.default_rng(4242); rows = []
    for snr in [0.7, 1.2, 1.3]:
        for m in [5, 6, 8, 10, 12, 15]:
            res = [one_event(32, m, snr, ALPHA, BETA, rng) for _ in range(400)]
            rows += summarize(res, ["official", "ridge_est", "ridge_oracle", "official16", "ridge_est16"], dict(snr=snr, m=m, n=32))
            print("grid", snr, m, flush=True)
    pd.DataFrame(rows).to_csv(os.path.join(OUT, "posthoc_sim_grid.csv"), index=False)


def fixes():
    Cw = json.load(open(os.path.join(OUT, "posthoc_sim_winonly_C.json")))["C"]
    rng = np.random.default_rng(2028); rows = []
    for snr in [0.7, 1.3]:
        for m in [6, 8, 10, 12]:
            base = [one_event(32, m, snr, ALPHA, BETA, rng, C=Cw, want=("full",)) for _ in range(400)]
            rows += summarize(base, ["official", "wp_then_ropr", "wmpr", "winonly", "ridge_est", "ridge_oracle",
                                     "official16", "ridge_est16"], dict(snr=snr, m=m, variant="random schedule"))
            bal = [one_event(32, m, snr, ALPHA, BETA, rng, balance=True, prior_noise=0.5 * snr) for _ in range(400)]
            rows += summarize(bal, ["official"], dict(snr=snr, m=m, variant="strong partnered with weak"))
            for mode in ["split", "mix"]:
                sw = [run_event_swiss(32, m, snr, ALPHA, BETA, rng, mode=mode) for _ in range(400)]
                v = np.array([8 * r["official"]["topk"] for r in sw])
                rows.append(dict(snr=snr, m=m, variant=f"swiss second half ({mode})", ranker="official",
                                 mean=v.mean(), se=v.std(ddof=1) / np.sqrt(len(v)),
                                 best_missed=1 - np.mean([r["official"]["best_in_topk"] for r in sw]), reps=len(v)))
            print("fixes", snr, m, flush=True)
    pd.DataFrame(rows).to_csv(os.path.join(OUT, "posthoc_sim_fixes.csv"), index=False)


def decompose():
    Cw = json.load(open(os.path.join(OUT, "posthoc_sim_winonly_C.json")))["C"]
    rng = np.random.default_rng(88); rows = []
    for snr in [0.7, 1.3]:
        res = [one_event(32, 8, snr, ALPHA, BETA, rng, C=Cw, want=("full", "decomp")) for _ in range(600)]
        rows += summarize(res, ["win_rate", "wins_true_adjusted", "official", "winonly", "margin_true_adjusted",
                                "wmpr", "ridge_est", "ridge_oracle"], dict(snr=snr, n=32, m=8))
        print("decomp", snr, flush=True)
    D = pd.DataFrame(rows); D.to_csv(os.path.join(OUT, "posthoc_sim_decompose.csv"), index=False)
    print(D[["snr", "ranker", "mean", "se", "diff_vs_official", "diff_se"]].round(3).to_string())


if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "tuneC":
        tuneC()
    elif mode == "twin":
        for s in sys.argv[2:]:
            twin(int(s))
    elif mode == "twin_ext":
        # python posthoc_sim.py twin_ext SEASON SNR [SNR ...]: extra grid points above the standard grid
        twin(int(sys.argv[2]), grid=[float(x) for x in sys.argv[3:]], suffix="_ext")
    else:
        {"grid": grid, "fixes": fixes, "decompose": decompose}[mode]()
