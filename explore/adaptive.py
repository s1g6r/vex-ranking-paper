"""Exploratory (not part of the frozen study): can an adaptive schedule plus a Bayesian rating find the
true top 8 with the same number of matches?

Model: alliance score = theta_a + theta_b + N(0,1), theta ~ N(0, r^2). The posterior over theta given
alliance scores is Gaussian and its covariance depends only on the design, not the outcomes.

Schedulers compared (every team plays every round, 4 teams per match, n divisible by 4):
- random: random groups of four (today's format)
- targeted: each round, estimate P(team in top 8) from the posterior; teams whose membership is most
  uncertain are paired with partners whose strength is best known, and the grouping is chosen greedily
  to minimise the posterior variance of the uncertain teams (weighted A-optimal design).
Rankers: posterior mean (equals ridge OPR with lambda = 1/r^2).
"""
import numpy as np


def posterior(X, y, r):
    n = X.shape[1]
    P = X.T @ X + np.eye(n) / r ** 2
    C = np.linalg.inv(P)
    return C @ X.T @ y, C


def top8_prob(mu, C, rng, k=8, draws=400):
    L = np.linalg.cholesky(C + 1e-9 * np.eye(len(mu)))
    S = mu[None, :] + rng.normal(size=(draws, len(mu))) @ L.T
    thr = np.sort(S, axis=1)[:, -k][:, None]
    return (S >= thr).mean(0)


def var_after(C, rows):
    """Posterior covariance after adding alliance rows (each row: indicator of two teams)."""
    for x in rows:
        Cx = C @ x
        C = C - np.outer(Cx, Cx) / (1 + x @ Cx)
    return C


def targeted_round(n, mu, C, rng):
    p = top8_prob(mu, C, rng)
    w = p * (1 - p) + 1e-3
    order = list(np.argsort(-w))          # most uncertain first
    groups = []
    remaining = set(range(n))
    while remaining:
        a = next(t for t in order if t in remaining); remaining.discard(a)
        # partner for a: the remaining team with smallest posterior variance (best known)
        cand = sorted(remaining, key=lambda t: C[t, t])
        b = cand[0]; remaining.discard(b)
        # opponents: next most uncertain, paired with next best known
        c = next(t for t in order if t in remaining); remaining.discard(c)
        cand = sorted(remaining, key=lambda t: C[t, t]); d = cand[0]; remaining.discard(d)
        groups.append((a, b, c, d))
    return groups


def run(n, m, r, rng, mode):
    theta = rng.normal(0, r, n)
    rows, ys = [], []
    mu, C = np.zeros(n), np.eye(n) * r ** 2
    for rnd in range(m):
        if mode == "random" or rnd < 2:
            perm = rng.permutation(n); groups = perm.reshape(-1, 4)
        else:
            groups = targeted_round(n, mu, C, rng)
        for a, b, c, d in groups:
            for p, q in ((a, b), (c, d)):
                x = np.zeros(n); x[p] = 1; x[q] = 1
                rows.append(x); ys.append(theta[p] + theta[q] + rng.normal())
        X = np.array(rows); y = np.array(ys)
        mu, C = posterior(X, y, r)
    top_true = set(np.argsort(-theta)[:8]); top_est = set(np.argsort(-mu)[:8])
    return len(top_true & top_est)


if __name__ == "__main__":
    rng = np.random.default_rng(5)
    for r in [0.7, 1.3]:
        for m in [6, 8]:
            res = {mode: np.mean([run(32, m, r, rng, mode) for _ in range(150)]) for mode in ["random", "targeted"]}
            print(r, m, {k: round(v, 2) for k, v in res.items()}, flush=True)
