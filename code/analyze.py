"""Summaries and figures from the real-data outputs and simulations.
Usage: python analyze.py SEASON [SEASON ...]   -> out/summary.json, figs/*.png
"""
import json, os, sys
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import statsmodels.formula.api as smf

BASE = os.path.join(os.path.dirname(__file__), "..")
OUT = os.path.join(BASE, "out")
FIG = os.path.join(BASE, "figs")
os.makedirs(FIG, exist_ok=True)
SEASON_NAME = {197: "Push Back 25-26", 190: "High Stakes 24-25", 181: "Over Under 23-24", 173: "Spin Up 22-23"}

# reference palette (dataviz skill), light mode
BLUE, ORANGE, AQUA, YELLOW = "#257de0", "#f47230", "#00b894", "#f2a600"
TEXT, TEXT2, GRID = "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({"font.size": 10, "axes.edgecolor": GRID, "axes.labelcolor": TEXT, "xtick.color": TEXT2,
                     "ytick.color": TEXT2, "axes.grid": True, "axes.axisbelow": True, "grid.color": GRID, "grid.linewidth": 0.8,
                     "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False,
                     "lines.linewidth": 2, "lines.solid_capstyle": "round", "figure.dpi": 150})


def boot_ci(df, fn, by="ed", reps=400, seed=0):
    rng = np.random.default_rng(seed)
    groups = df[by].unique()
    vals = []
    g = dict(tuple(df.groupby(by)))
    for _ in range(reps):
        pick = rng.choice(groups, len(groups), replace=True)
        vals.append(fn(pd.concat([g[x] for x in pick])))
    return np.percentile(vals, [2.5, 97.5])


def luck(P, min_count=6):
    """Partner/opponent effect at real events, strengths from leave-one-event-out ratings."""
    d = P[P.has_own & (P.own_count >= min_count)].copy()
    for c in ["own", "partner", "opponent", "avg_wp", "win_rate"]:
        d[c + "_dm"] = d[c] - d.groupby("ed")[c].transform("mean")
    f = lambda x: smf.ols("win_rate_dm ~ own_dm + partner_dm + opponent_dm - 1", data=x).fit().params
    p = f(d)
    ratio = lambda x: (lambda q: q["partner_dm"] / q["own_dm"])(f(x))
    ci = boot_ci(d, ratio)
    ratio_o = lambda x: (lambda q: q["opponent_dm"] / q["own_dm"])(f(x))
    ci_o = boot_ci(d, ratio_o)
    rand_check = d[["own_dm", "partner_dm"]].corr().iloc[0, 1]
    rand_check_opp = d[["own_dm", "opponent_dm"]].corr().iloc[0, 1]
    return dict(rand_corr_own_partner=rand_check, rand_corr_own_opp=rand_check_opp,
                n_teams=len(d), n_events=d.ed.nunique(), own=p["own_dm"], partner=p["partner_dm"],
                opponent=p["opponent_dm"], partner_ratio=p["partner_dm"] / p["own_dm"], partner_ratio_ci=list(ci),
                opponent_ratio=p["opponent_dm"] / p["own_dm"], opponent_ratio_ci=list(ci_o))


def tango(P):
    """Share of the spread in win rate at an event that real ability can explain (upper bound:
    ability here still includes schedule luck)."""
    out = []
    for ed, g in P.groupby("ed"):
        if len(g) < 16:
            continue
        v_obs = g.win_rate.var(ddof=1)
        v_luck = (0.25 / g.n).mean()
        out.append(dict(ed=ed, share=max(v_obs - v_luck, 0) / v_obs if v_obs > 0 else np.nan))
    return pd.DataFrame(out)


def elim_acc(E):
    res = {}
    for c in ["rank", "avg_wp", "opr", "ropr", "ccwm"]:
        d = E[E[c] != 0]
        acc = ((d[c] > 0) == (d.red_won == 1)).mean()
        res[c] = dict(n=len(d), acc=acc)
    # same matches for all methods, plus prior where all four teams have outside data
    common = E[(E[["rank", "avg_wp", "opr", "ropr", "ccwm"]] != 0).all(axis=1)]
    res["common_n"] = len(common)
    for c in ["rank", "avg_wp", "opr", "ropr", "ccwm"]:
        res["common_" + c] = ((common[c] > 0) == (common.red_won == 1)).mean()
        res["common_" + c + "_ci"] = list(boot_ci(common, lambda x, c=c: ((x[c] > 0) == (x.red_won == 1)).mean()))
    for c in ["ropr", "ccwm", "opr", "avg_wp"]:
        f = lambda x, c=c: (((x[c] > 0) == (x.red_won == 1)).mean() - ((x["rank"] > 0) == (x.red_won == 1)).mean())
        res["diff_" + c + "_vs_rank"] = f(common)
        res["diff_" + c + "_vs_rank_ci"] = list(boot_ci(common, f))
    k = E[E.prior_known & (E.prior != 0) & (E[["rank", "ropr"]] != 0).all(axis=1)]
    res["prior_n"] = len(k)
    for c in ["rank", "ropr", "prior"]:
        res["prior_set_" + c] = ((k[c] > 0) == (k.red_won == 1)).mean() if len(k) else np.nan
    return res


def next_ev(D):
    res = {}
    for tgt in ["next_ropr_z", "next_pct"]:
        for c in ["pct", "avg_wp", "ropr_z", "opr_z"]:
            d = D.dropna(subset=[c, tgt])
            res[f"{c}->{tgt}"] = d[[c, tgt]].corr(method="spearman").iloc[0, 1]
    res["pairs"] = len(D)
    d = D.dropna(subset=["pct", "ropr_z", "next_ropr_z"])
    f = lambda x: (x[["ropr_z", "next_ropr_z"]].corr(method="spearman").iloc[0, 1]
                   - x[["pct", "next_ropr_z"]].corr(method="spearman").iloc[0, 1])
    d2 = D.dropna(subset=["pct", "ropr_z", "next_pct"])
    g = lambda x: (x[["ropr_z", "next_pct"]].corr(method="spearman").iloc[0, 1]
                   - x[["pct", "next_pct"]].corr(method="spearman").iloc[0, 1])
    res["diff_ropr_vs_pct_nextrank"] = g(d2)
    res["diff_ropr_vs_pct_nextrank_ci"] = list(boot_ci(d2, g, by="team", reps=200))
    res["diff_ropr_vs_pct"] = f(d)
    res["diff_ropr_vs_pct_ci"] = list(boot_ci(d, f, by="team", reps=200))
    return res


def main(seasons):
    summary = {}
    allP, allE, allT, allD, allTw, allC = [], [], [], [], [], []
    for s in seasons:
        S = {}
        P = pd.read_parquet(os.path.join(OUT, f"perteam_{s}.parquet")); P["season"] = s
        E = pd.read_parquet(os.path.join(OUT, f"elims_{s}.parquet"))
        T = pd.read_parquet(os.path.join(OUT, f"top8_{s}.parquet"))
        S["luck"] = luck(P)
        S["luck_min20"] = luck(P, 20)
        tg = tango(P)
        S["tango_median_share"] = tg.share.median()
        rc = pd.read_parquet(os.path.join(OUT, f"randcheck_loeo_{s}.parquet")).dropna()
        S["randcheck"] = dict(events=len(rc), obs=rc.rc_obs.mean(), null=rc.rc_null_mean.mean(),
                              z=(rc.rc_obs - rc.rc_null_mean).sum() / np.sqrt((rc.rc_null_sd ** 2).sum()))
        sp = os.path.join(OUT, f"splithalf_{s}.parquet")
        if os.path.exists(sp):
            SH = pd.read_parquet(sp)
            S["splithalf"] = dict(events=len(SH), half_win=SH.half_win.median(), half_ropr=SH.half_ropr.median(),
                                  rel_win=SH.rel_win.median(), rel_ropr=SH.rel_ropr.median(),
                                  ropr_better_share=(SH.half_ropr > SH.half_win).mean(),
                                  rel_diff_median=(SH.rel_ropr - SH.rel_win).median())
        S["elims"] = elim_acc(E)
        S["top8_overlap_ropr_mean"] = T.overlap_ropr.mean()
        S["top8_overlap_ropr_le5"] = (T.overlap_ropr <= 5 / 8).mean()
        S["top8_events"] = len(T)
        p = os.path.join(OUT, f"nextevent_{s}.parquet")
        if os.path.exists(p):
            D = pd.read_parquet(p); S["next"] = next_ev(D); D["season"] = s; allD.append(D)
        p = os.path.join(OUT, f"twin_matched_{s}.csv")
        if os.path.exists(p):
            TM = pd.read_csv(p)
            g = TM.groupby("snr")[["agree_rho", "agree_top8", "off_topk", "ropr_topk", "off_best_in_top8", "ropr_best_in_top8"]].mean()
            C0 = pd.read_csv(os.path.join(OUT, f"calib_{s}.csv")); C0 = C0[C0.teams >= 16]
            obs = C0.agree_rho.mean()
            snr_match = float(np.interp(obs, g.agree_rho.values, g.index.values))
            snr_direct = float(C0.snr.median())
            at = lambda col, x: float(np.interp(x, g.index.values, g[col].values))
            S["twin_matched"] = dict(obs_agree_rho=obs, snr_direct=snr_direct, snr_matched=snr_match,
                                     off_top8_direct=8 * at("off_topk", snr_direct), off_top8_matched=8 * at("off_topk", snr_match),
                                     ropr_top8_direct=8 * at("ropr_topk", snr_direct), ropr_top8_matched=8 * at("ropr_topk", snr_match),
                                     best_missed_direct=1 - at("off_best_in_top8", snr_direct),
                                     best_missed_matched=1 - at("off_best_in_top8", snr_match),
                                     grid=g.round(4).reset_index().to_dict("records"))
        p = os.path.join(OUT, f"twin_{s}.csv")
        if os.path.exists(p):
            Tw = pd.read_csv(p); Tw["season"] = s; allTw.append(Tw)
            big = Tw[Tw.teams >= 24]
            S["twin"] = dict(n=len(Tw), off_topk=Tw.off_topk.mean(), off_topk_big=big.off_topk.mean(),
                             ropr_topk_big=big.ropr_topk.mean(), off_best_in_top8_big=big.off_best_in_topk.mean(),
                             obs_agree_top8=Tw.obs_agree_top8.mean(), sim_agree_top8=Tw.sim_agree_top8.mean(),
                             obs_agree_rho=Tw.obs_agree_rho.mean(), sim_agree_rho=Tw.sim_agree_rho.mean(),
                             agree_corr=Tw[["obs_agree_rho", "sim_agree_rho"]].corr().iloc[0, 1])
        C = pd.read_csv(os.path.join(OUT, f"calib_{s}.csv")); C["season"] = s; allC.append(C)
        S["calib"] = dict(events=len(C), teams_median=C.teams.median(), mpt_median=C.mpt.median(),
                          snr_median=C.snr.median(), snr_iqr=[C.snr.quantile(.25), C.snr.quantile(.75)],
                          awp_mean=C.awp_mean.mean(), matches=int(C.matches.sum()))
        summary[s] = S
        allP.append(P); allE.append(E); allT.append(T)
    with open(os.path.join(OUT, "summary.json"), "w") as f:
        json.dump(summary, f, indent=2, default=float)
    print(json.dumps(summary, indent=1, default=lambda x: round(float(x), 3)))
    figures(pd.concat(allC), pd.concat(allTw) if allTw else None, pd.concat(allE), summary, seasons)


def figures(C, Tw, E, summary, seasons):
    # Fig: noise level by season
    fig, ax = plt.subplots(figsize=(6.2, 3.2))
    data = [C[C.season == s].snr.clip(0, 1.5) for s in seasons]
    ax.boxplot(data, vert=False, widths=0.4, showfliers=False,
               medianprops=dict(color=BLUE, linewidth=2), boxprops=dict(color=TEXT2), whiskerprops=dict(color=TEXT2),
               capprops=dict(color=TEXT2))
    ax.set_yticks(range(1, len(seasons) + 1), [SEASON_NAME[s] for s in seasons])
    ax.set_xlabel("Signal-to-noise: spread of true team strength ÷ match-to-match noise")
    ax.set_title("Single matches are noisy compared with real differences between teams", loc="left", fontsize=10)
    fig.tight_layout(); fig.savefig(os.path.join(FIG, "fig_snr.png")); plt.close(fig)

    # Fig: simulation grid, official vs ridge OPR top-8 recall
    g = pd.read_csv(os.path.join(OUT, "sim_grid.csv"))
    g = g[g.n == 32]
    fig, axes = plt.subplots(1, 3, figsize=(9, 3.2), sharey=True)
    for ax, snr in zip(axes, [0.4, 0.55, 0.9]):
        for rk, col, lab in [("official", BLUE, "Official ranking"), ("ridge_opr", ORANGE, "Ridge OPR"),
                             ("ridge_ccwm", AQUA, "Ridge CCWM")]:
            d = g[(g.snr == snr) & (g.ranker == rk)].sort_values("m")
            ax.plot(d.m, d.topk * 8, color=col, label=lab, marker="o", markersize=4)
        ax.set_title(f"noise level SNR = {snr}", fontsize=9, loc="left")
        ax.set_xlabel("Qualification matches per team")
        ax.set_ylim(2, 8)
    axes[0].set_ylabel("True top-8 teams found in the top 8")
    axes[0].legend(fontsize=8, loc="lower right")
    fig.suptitle("How many of the truly best 8 teams end up seeded top 8 (32-team event)", x=0.01, ha="left",
                 fontsize=10)
    fig.tight_layout(); fig.savefig(os.path.join(FIG, "fig_sim_top8.png")); plt.close(fig)

    # Fig: twin validation
    if Tw is not None:
        fig, ax = plt.subplots(figsize=(4.4, 4))
        d = Tw.dropna(subset=["obs_agree_rho"])
        ax.scatter(d.sim_agree_rho, d.obs_agree_rho, s=10, color=BLUE, alpha=0.35, linewidths=0)
        ax.plot([0, 1], [0, 1], color=TEXT2, linewidth=1)
        ax.set_xlim(0, 1); ax.set_ylim(0, 1)
        ax.set_xlabel("Simulated twin: rank vs ridge OPR agreement")
        ax.set_ylabel("Real event: rank vs ridge OPR agreement")
        ax.set_title("Simulator check (each dot = one real event)", loc="left", fontsize=10)
        fig.tight_layout(); fig.savefig(os.path.join(FIG, "fig_twin_check.png")); plt.close(fig)

    # Fig: elimination prediction accuracy
    fig, ax = plt.subplots(figsize=(6.2, 3.2))
    meths = [("rank", "Official rank"), ("avg_wp", "Avg win points"), ("ropr", "Ridge OPR"), ("ccwm", "CCWM")]
    w = 0.8 / len(seasons)
    cols = [BLUE, ORANGE, AQUA, YELLOW]
    for i, s in enumerate(seasons):
        el = summary[s]["elims"]
        vals = [el["common_" + m] * 100 for m, _ in meths]
        ax.bar(np.arange(len(meths)) + i * w - 0.4 + w / 2, vals, width=w * 0.9, color=cols[i], label=SEASON_NAME[s])
    ax.set_xticks(range(len(meths)), [l for _, l in meths])
    ax.set_ylim(50, 90); ax.set_ylabel("Elimination matches called correctly (%)")
    ax.legend(fontsize=8, ncol=2, loc="upper left")
    ax.set_title("Ratings built only from qualification matches, used to call elimination winners", loc="left",
                 fontsize=10)
    fig.tight_layout(); fig.savefig(os.path.join(FIG, "fig_elims.png")); plt.close(fig)

    # Fig: partner effect
    fig, ax = plt.subplots(figsize=(6.2, 3))
    for i, s in enumerate(seasons):
        L = summary[s]["luck"]
        ax.errorbar(L["partner_ratio"], i, xerr=[[L["partner_ratio"] - L["partner_ratio_ci"][0]],
                                                  [L["partner_ratio_ci"][1] - L["partner_ratio"]]],
                    fmt="o", color=BLUE, markersize=6, capsize=0, elinewidth=2)
    ax.axvline(1, color=TEXT2, linewidth=1)
    ax.set_yticks(range(len(seasons)), [SEASON_NAME[s] for s in seasons])
    ax.set_xlabel("Effect of your random partner's strength ÷ effect of your own strength")
    ax.set_title("At real events, your partner's strength moves your record almost as much as yours", loc="left",
                 fontsize=10)
    ax.set_xlim(0, 1.5)
    fig.tight_layout(); fig.savefig(os.path.join(FIG, "fig_partner.png")); plt.close(fig)

    # Fig: fixes, from sim_fixes.csv (8 matches, both noise calibrations)
    p = os.path.join(OUT, "sim_fixes.csv")
    if os.path.exists(p):
        F = pd.read_csv(p); F = F[F.m == 8]
        order = [("random schedule", "official", "Today's rule"), ("swiss second half (split)", "official", "Swiss-style second half"),
                 ("random schedule", "wp_then_opr", "Win points, OPR tiebreak"), ("random schedule", "ridge_opr", "Rank by ridge OPR"),
                 ("strong partnered with weak", "official", "Pair strong with weak")]
        fig, ax = plt.subplots(figsize=(6.4, 3.2))
        for j, (snr, col, lab) in enumerate([(0.7, "#9dc8f7", "Noise as measured directly"), (1.3, BLUE, "Noise matched to real rank/OPR agreement")]):
            vals = [F[(F.snr == snr) & (F.variant == v) & (F.ranker == r)].top8.values[0] for v, r, _ in order]
            ax.barh(np.arange(len(order)) + (j - 0.5) * 0.36, vals, height=0.32, color=col, label=lab)
        ax.grid(axis="y", visible=False)
        ax.set_yticks(range(len(order)), [l for _, _, l in order]); ax.invert_yaxis()
        ax.set_xlim(0, 8); ax.set_xlabel("True top-8 teams seeded top 8 (of 8), 32 teams, 8 matches")
        ax.legend(fontsize=8, loc="lower right")
        fig.suptitle("Only a score-based rating moves the number much; pairing strong with weak backfires", x=0.01, ha="left", fontsize=10)
        fig.tight_layout(); fig.savefig(os.path.join(FIG, "fig_fixes.png")); plt.close(fig)


if __name__ == "__main__":
    main([int(s) for s in sys.argv[1:]])
