"""Post-hoc (added after the plan was frozen, not a confirmatory test).

How much of the spread in qualification records at an event comes from each team's own strength, from
who it was drawn with and against, and from match-to-match noise?

Model, fitted separately at each event from its qualification scores:
  margin(red - blue) = c_r1 + c_r2 - c_b1 - c_b2 + e,  e ~ N(0, sigma^2)
c is a ridge-shrunk margin rating per team (shrinkage set from the event's own noise and spread, as for
ridge OPR). The chance red wins a match is Phi(predicted margin / sigma).

For each team i with matches j:
  m_i  = mean_j p_ij                 expected win rate with its actual partners and opponents
  m0_i = Phi((c_i - mean c) / sigma) expected win rate with an average partner and average opponents
  v_i  = sum_j p_ij (1 - p_ij) / n_i^2  variance of its win rate from match noise alone
Across teams at the event, as shares of Var(win rate):
  own share      = split-half reliability of win rate: correlate each team's win rate in odd and even
                   schedule positions and step up with Spearman-Brown. A team's own strength is the only
                   thing its two halves share; partners, opponents and noise are drawn afresh in each half.
  schedule share = Var(m_i - m0_i) / Var(win rate), from the margin model
  noise share    = the remainder, so the three add to one
(The purely model-based split, with noise = mean(v_i) / Var(win rate) and own as the remainder, is also
recorded; on simulated events it understates own strength by about 8 points because ridge ratings are
shrunk, so it is kept only as a check.)

The estimator is first checked on simulated events where the true split is known (mode 'sim').
Usage: python posthoc_decompose.py sim | python posthoc_decompose.py real SEASON [SEASON ...]
"""
import os, sys
import numpy as np, pandas as pd
from scipy.stats import norm

sys.path.insert(0, os.path.dirname(__file__))
OUT = os.path.join(os.path.dirname(__file__), "..", "out")


def margin_fit(mt, rs, bs, n):
    """mt: (k,4) team indices r1 r2 b1 b2. Returns ridge margin ratings c and noise sd sigma."""
    k = len(mt)
    D = np.zeros((k, n))
    np.add.at(D, (np.arange(k), mt[:, 0]), 1); np.add.at(D, (np.arange(k), mt[:, 1]), 1)
    np.add.at(D, (np.arange(k), mt[:, 2]), -1); np.add.at(D, (np.arange(k), mt[:, 3]), -1)
    y = (rs - bs).astype(float)
    G = D.T @ D
    Gp = np.linalg.pinv(G, rcond=1e-10, hermitian=True)  # G is singular (constant shift); see posthoc_sim.wmpr
    c_ls = Gp @ D.T @ y
    res = y - D @ c_ls
    s2 = (res ** 2).sum() / max(k - (n - 1), 1)
    var_true = max(c_ls.var(ddof=1) - s2 * np.mean(np.diag(Gp)), 1e-6 * s2)
    lam = float(np.clip(s2 / var_true, 0.25, 50))
    c = np.linalg.solve(G + lam * np.eye(n), D.T @ y)
    return c - c.mean(), np.sqrt(s2), D, y


def components(mt, won_red, c, sigma, n, counted=None):
    """Return per-team arrays: win rate, m (actual schedule), m0 (neutral schedule), v (noise var)."""
    if counted is None:
        counted = np.ones(mt.shape, bool)
    pred = c[mt[:, 0]] + c[mt[:, 1]] - c[mt[:, 2]] - c[mt[:, 3]]
    pr = norm.cdf(pred / sigma)
    w = np.zeros(n); m = np.zeros(n); v = np.zeros(n); cnt = np.zeros(n)
    for pos in range(4):
        t = mt[:, pos]; f = counted[:, pos]
        p = pr if pos < 2 else 1 - pr
        o = won_red if pos < 2 else 1 - won_red
        np.add.at(w, t[f], o[f]); np.add.at(m, t[f], p[f]); np.add.at(v, t[f], (p * (1 - p))[f]); np.add.at(cnt, t[f], 1)
    ok = cnt > 0
    w, m, v, cnt = w[ok] / cnt[ok], m[ok] / cnt[ok], v[ok] / cnt[ok] ** 2, cnt[ok]
    # a neutral schedule: partner and both opponents at the event average (c has mean 0)
    m0 = norm.cdf(c[ok] / sigma)
    return w, m, m0, v


def shares(w, m, m0, v):
    """Model-based split (also the definition of the truth when given true strengths and true sigma)."""
    V = w.var(ddof=1)
    noise = v.mean() / V
    sched = (m - m0).var(ddof=1) / V
    return dict(noise=noise, sched=sched, own=1 - noise - sched, var=V)


def winrate(mt, won, n, counted):
    w = np.zeros(n); c = np.zeros(n)
    for pos in range(4):
        t = mt[:, pos]; f = counted[:, pos]; o = won if pos < 2 else 1 - won
        np.add.at(w, t[f], o[f]); np.add.at(c, t[f], 1)
    return w / np.maximum(c, 1), c


def split_half_rel(mt, won, n, counted):
    a = np.arange(len(mt)) % 2 == 0
    wa, ca = winrate(mt[a], won[a], n, counted[a])
    wb, cb = winrate(mt[~a], won[~a], n, counted[~a])
    ok = (ca >= 2) & (cb >= 2)
    if ok.sum() < 12 or wa[ok].std() == 0 or wb[ok].std() == 0:
        return np.nan
    r = np.corrcoef(wa[ok], wb[ok])[0, 1]
    return 2 * r / (1 + r)


def estimate(mt, rs, bs, won, n, counted):
    c, sig, _, _ = margin_fit(mt, rs, bs, n)
    mod = shares(*components(mt, won, c, sig, n, counted))
    own = split_half_rel(mt, won, n, counted)
    return dict(own=own, sched=mod["sched"], noise=1 - own - mod["sched"], model_own=mod["own"],
                model_noise=mod["noise"], var=mod["var"])


def sim(reps=300):
    from sim import schedule
    rng = np.random.default_rng(11)
    rows = []
    for snr in [0.45, 0.6, 0.75, 0.9]:
        for n in [24, 36, 48]:
            for _ in range(reps // 4):
                o = rng.normal(0, snr, n)            # per-alliance-score noise sd = 1
                mt, flags = schedule(n, 6, rng)
                rs = o[mt[:, 0]] + o[mt[:, 1]] + rng.normal(0, 1, len(mt))
                bs = o[mt[:, 2]] + o[mt[:, 3]] + rng.normal(0, 1, len(mt))
                won = (rs > bs).astype(float)
                # truth: true strengths and true margin noise sd sqrt(2)
                tru = shares(*components(mt, won, o - o.mean(), np.sqrt(2), n, flags))
                est = estimate(mt, rs, bs, won, n, flags)
                rows.append(dict(snr=snr, n=n, **{f"true_{k}": tru[k] for k in ["own", "sched", "noise"]},
                                 **{f"est_{k}": est[k] for k in ["own", "sched", "noise", "model_own", "model_noise"]}))
    D = pd.DataFrame(rows)
    D.to_csv(os.path.join(OUT, "posthoc_decompose_sim.csv"), index=False)
    g = D.groupby("snr")[[c for c in D.columns if c.startswith(("true", "est"))]].mean().round(3)
    print(g.to_string())
    bias = {k: round((D[f"est_{k}"] - D[f"true_{k}"]).mean(), 3) for k in ["own", "sched", "noise"]}
    bias["model_own"] = round((D.est_model_own - D.true_own).mean(), 3)
    print("overall bias", bias, "events", len(D))


def real(season):
    M = pd.read_parquet(os.path.join(OUT, f"matches_{season}.parquet"))
    M["ed"] = M.event.astype(str) + "_" + M["div"].astype(str)
    q = M[(M["round"] == 2) & ~((M.rs == 0) & (M.bs == 0))]
    rows = []
    for ed, qe in q.groupby("ed"):
        teams = sorted(set(qe[["red1", "red2", "blue1", "blue2"]].values.ravel()))
        n = len(teams)
        if n < 24 or len(qe) < 40:
            continue
        ix = {t: i for i, t in enumerate(teams)}
        mt = qe[["red1", "red2", "blue1", "blue2"]].apply(lambda col: col.map(ix)).values
        rs, bs = qe.rs.values.astype(float), qe.bs.values.astype(float)
        won = np.where(rs > bs, 1.0, np.where(rs == bs, 0.5, 0.0))
        counted = np.ones(mt.shape, bool)
        if np.var(won) == 0:
            continue
        s = estimate(mt, rs, bs, won, n, counted)
        if not np.isfinite(s["own"]):
            continue
        rows.append(dict(season=season, ed=ed, level=qe.level.iloc[0], teams=n, mpt=4 * len(qe) / n, **s))
    D = pd.DataFrame(rows)
    D.to_parquet(os.path.join(OUT, f"posthoc_decompose_{season}.parquet"))
    print(season, len(D), "events; mean shares", D[["own", "sched", "noise", "model_own"]].mean().round(3).to_dict(), flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "sim":
        sim(int(sys.argv[2]) if len(sys.argv) > 2 else 300)
    else:
        for s in sys.argv[2:]:
            real(int(s))
