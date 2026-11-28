"""Monte Carlo model of a VEX V5RC qualification round.

Units: per-alliance-score noise has sd 1. Team strength o_i ~ N(0, snr^2) (or a skewed variant).
Alliance score = o_a + o_b + noise. Win = higher score. Ties are ignored (rare in data).
Autonomous Win Point (AWP): alliance earns it with probability Phi(alpha + beta*(o_a+o_b)).
Autonomous bonus (AP tiebreaker): goes to the alliance with the higher noisy auto score.
Strength of Schedule (SP): losing alliance's score.

Each ranker turns the qualification results into an ordering; we compare against the true order.
"""
import numpy as np
from scipy.stats import norm, spearmanr

rng_global = np.random.default_rng(0)


def schedule(n, m, rng, prior=None, balance=False):
    """Return list of matches (r1, r2, b1, b2) and a per-appearance 'counts' flag (surrogates don't count).
    Every team gets exactly m counted matches. Tries to avoid repeat partners.
    If balance=True, uses a noisy prior strength to give every team partners of similar average strength."""
    rounds = []
    counted = np.zeros(n, int)
    partners = [set() for _ in range(n)]
    matches, flags = [], []
    while counted.min() < m:
        order = rng.permutation(n)
        # teams who still need matches go first, so surrogates are the ones already done
        need = counted[order] < m
        order = np.concatenate([order[need], order[~need]])
        k = int(np.ceil(need.sum() / 4.0)) * 4
        if k > n:
            k = n - n % 4 if n % 4 else n
        pool = order[:max(k, 4)]
        best, best_cost = None, None
        for _ in range(20):
            p = rng.permutation(pool)
            groups = p[: len(p) // 4 * 4].reshape(-1, 4)
            if balance and prior is not None:
                # pair strongest with weakest inside each group of four
                g2 = []
                for g in groups:
                    s = g[np.argsort(prior[g])]
                    g2.append([s[0], s[3], s[1], s[2]])
                groups = np.array(g2)
            cost = sum((g[1] in partners[g[0]]) + (g[3] in partners[g[2]]) for g in groups)
            if best is None or cost < best_cost:
                best, best_cost = groups, cost
            if cost == 0:
                break
        for g in best:
            matches.append(g)
            f = counted[g] < m
            flags.append(f)
            counted[g] += 1
            partners[g[0]].add(g[1]); partners[g[1]].add(g[0])
            partners[g[2]].add(g[3]); partners[g[3]].add(g[2])
    return np.array(matches), np.array(flags)


def play(o, matches, rng, alpha, beta, auto_w=0.5, d=None):
    """Simulate scores, AWP and autonomous bonus for every match."""
    nm = len(matches)
    red = o[matches[:, 0]] + o[matches[:, 1]]
    blue = o[matches[:, 2]] + o[matches[:, 3]]
    if d is None:
        d = np.zeros_like(o)
    rs = red - d[matches[:, 2]] - d[matches[:, 3]] + rng.normal(0, 1, nm)
    bs = blue - d[matches[:, 0]] - d[matches[:, 1]] + rng.normal(0, 1, nm)
    awp_r = rng.random(nm) < norm.cdf(alpha + beta * red)
    awp_b = rng.random(nm) < norm.cdf(alpha + beta * blue)
    ar = auto_w * red + rng.normal(0, 1, nm)
    ab = auto_w * blue + rng.normal(0, 1, nm)
    return rs, bs, awp_r, awp_b, ar > ab


def tabulate(n, matches, flags, rs, bs, awp_r, awp_b, auto_red):
    wp = np.zeros(n); ap = np.zeros(n); sp = np.zeros(n); hi = np.full(n, -1e9); cnt = np.zeros(n)
    for j, g in enumerate(matches):
        rwin = rs[j] > bs[j]
        lose_score = min(rs[j], bs[j])
        for pos, t in enumerate(g):
            if not flags[j][pos]:
                continue
            is_red = pos < 2
            won = rwin if is_red else not rwin
            wp[t] += 2 * won + (awp_r[j] if is_red else awp_b[j])
            ap[t] += 10 * (auto_red[j] if is_red else not auto_red[j])
            sp[t] += lose_score
            hi[t] = max(hi[t], rs[j] if is_red else bs[j])
            cnt[t] += 1
    return wp / cnt, ap / cnt, sp / cnt, hi


def official_order(wp, ap, sp, hi, rng):
    # lexsort sorts by last key first; higher is better so negate
    return np.lexsort((rng.random(len(wp)), -hi, -sp, -ap, -wp))


def opr_est(n, matches, flags, rs, bs, lam):
    rows, y = [], []
    for j, g in enumerate(matches):
        # surrogate appearances still carry information for rating purposes
        rows.append((g[0], g[1])); y.append(rs[j])
        rows.append((g[2], g[3])); y.append(bs[j])
    X = np.zeros((len(rows), n))
    for i, (a, b) in enumerate(rows):
        X[i, a] = 1; X[i, b] = 1
    y = np.array(y)
    mu = y.mean() / 2
    A = X.T @ X + lam * np.eye(n)
    return mu + np.linalg.lstsq(A, X.T @ (y - X @ np.full(n, mu)), rcond=None)[0], X, y


def metrics(true, order_est, k=8):
    """order_est: team indices best-first."""
    n = len(true)
    rank_est = np.empty(n); rank_est[order_est] = np.arange(n)
    true_order = np.argsort(-true)
    top_true = set(true_order[:k]); top_est = set(order_est[:k])
    return dict(rho=spearmanr(-rank_est, true).correlation,
                topk=len(top_true & top_est) / k,
                best_in_topk=float(true_order[0] in top_est),
                best_is_first=float(true_order[0] == order_est[0]),
                # how far down did the true best team land (1 = first)
                best_rank=rank_est[true_order[0]] + 1)


def run_event(n, m, snr, alpha, beta, rng, balance=False, prior_noise=None, skew=False, def_ratio=0.0, def_corr=0.5):
    if skew:
        o = snr * (rng.lognormal(0, 0.6, n) - np.exp(0.18)) / np.sqrt((np.exp(0.36) - 1) * np.exp(0.36))
    else:
        o = rng.normal(0, snr, n)
    d = None
    if def_ratio > 0:
        z = (o - o.mean()) / (o.std() + 1e-9)
        d = def_ratio * snr * (def_corr * z + np.sqrt(1 - def_corr ** 2) * rng.normal(0, 1, n))
    truth = o if d is None else o + d   # net contribution to winning margin
    prior = None
    if balance:
        prior = truth + rng.normal(0, prior_noise, n)
    matches, flags = schedule(n, m, rng, prior=prior, balance=balance)
    rs, bs, awp_r, awp_b, auto_red = play(o, matches, rng, alpha, beta, d=d)
    wp, ap, sp, hi = tabulate(n, matches, flags, rs, bs, awp_r, awp_b, auto_red)
    out = {}
    out["official"] = metrics(truth, official_order(wp, ap, sp, hi, rng))
    est_ls, X, y = opr_est(n, matches, flags, rs, bs, 1e-6)
    out["opr"] = metrics(truth, np.argsort(-est_ls))
    lam = 1.0 / max(snr, 1e-3) ** 2
    est_r, _, _ = opr_est(n, matches, flags, rs, bs, lam)
    out["ridge_opr"] = metrics(truth, np.argsort(-est_r))
    # simple transparent alternatives an event could adopt
    margin = np.zeros(n); cnt = np.zeros(n)
    for j, g in enumerate(matches):
        for pos, t in enumerate(g):
            if flags[j][pos]:
                margin[t] += (rs[j] - bs[j]) if pos < 2 else (bs[j] - rs[j]); cnt[t] += 1
    out["avg_margin"] = metrics(truth, np.argsort(-(margin / cnt)))
    # ridge CCWM: margin-based rating that credits defence too
    Xc = X.copy()
    opp_y = np.empty_like(y); opp_y[0::2] = y[1::2]; opp_y[1::2] = y[0::2]
    c = np.linalg.lstsq(Xc.T @ Xc + 2 * lam * np.eye(n), Xc.T @ (y - opp_y), rcond=None)[0]
    out["ridge_ccwm"] = metrics(truth, np.argsort(-c))
    # keep Win Points first but break ties with ridge OPR instead of AP/SP
    out["wp_then_opr"] = metrics(truth, np.lexsort((-est_r, -wp)))
    # what an outside observer can see: agreement between official ranking and ridge OPR
    off = official_order(wp, ap, sp, hi, rng)
    rank_off = np.empty(n); rank_off[off] = np.arange(n)
    out["agree"] = dict(rho=spearmanr(-rank_off, est_r).correlation,
                        top8=len(set(off[:8]) & set(np.argsort(-est_r)[:8])) / 8)
    # partner luck: mean partner and opponent true strength in counted matches
    pm = np.zeros(n); om = np.zeros(n); c = np.zeros(n)
    for j, g in enumerate(matches):
        for pos, t in enumerate(g):
            if not flags[j][pos]:
                continue
            partner = g[pos ^ 1]
            opps = g[2:] if pos < 2 else g[:2]
            pm[t] += truth[partner]; om[t] += truth[opps].mean(); c[t] += 1
    pm /= c; om /= c
    Z = np.column_stack([np.ones(n), truth, pm, om])
    coef = np.linalg.lstsq(Z, wp, rcond=None)[0]
    # share of WP variance from schedule (partner + opponent) vs own strength
    own = coef[1] * truth; sched = coef[2] * pm + coef[3] * om
    out["luck"] = dict(own_var=np.var(own), sched_var=np.var(sched), total_var=np.var(wp),
                       partner_coef=coef[2] / coef[1], opp_coef=coef[3] / coef[1])
    return out


def run_event_swiss(n, m, snr, alpha, beta, rng, mode="split", random_rounds=None):
    """Adaptive schedule: the first `random_rounds` rounds are random; after that, teams are sorted by
    current average Win Points and grouped in fours. mode='split': 1st+2nd vs 3rd+4th.
    mode='mix': 1st+4th vs 2nd+3rd. Every team plays exactly m counted matches (n divisible by 4)."""
    assert n % 4 == 0
    if random_rounds is None:
        random_rounds = m // 2
    o = rng.normal(0, snr, n)
    wp = np.zeros(n); ap = np.zeros(n); sp = np.zeros(n); hi = np.full(n, -1e9); cnt = np.zeros(n)
    allm, all_rs, all_bs = [], [], []
    for rnd in range(m):
        if rnd < random_rounds:
            order = rng.permutation(n)
        else:
            avg = wp / np.maximum(cnt, 1)
            order = np.lexsort((rng.random(n), -avg))
        groups = order.reshape(-1, 4)
        if rnd >= random_rounds:
            if mode == "split":
                groups = groups[:, [0, 1, 2, 3]]
            else:
                groups = groups[:, [0, 3, 1, 2]]
        mt = np.array(groups)
        rs, bs, awp_r, awp_b, auto_red = play(o, mt, rng, alpha, beta)
        flags = np.ones_like(mt, bool)
        w, a, s_, h = tabulate(n, mt, flags, rs, bs, awp_r, awp_b, auto_red)
        wp += w; ap += a; sp += s_; hi = np.maximum(hi, h); cnt += 1
        allm.append(mt); all_rs.append(rs); all_bs.append(bs)
    matches = np.vstack(allm); rs = np.concatenate(all_rs); bs = np.concatenate(all_bs)
    out = {"official": metrics(o, official_order(wp / cnt, ap / cnt, sp / cnt, hi, rng))}
    lam = 1.0 / max(snr, 1e-3) ** 2
    est_r, _, _ = opr_est(n, matches, np.ones_like(matches, bool), rs, bs, lam)
    out["ridge_opr"] = metrics(o, np.argsort(-est_r))
    return out
