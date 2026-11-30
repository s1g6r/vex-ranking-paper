"""Paper figures, drawn from the analysis outputs. Usage: python paper/make_figs.py"""
import json, os
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

BASE = os.path.join(os.path.dirname(__file__), "..")
OUT = os.path.join(BASE, "out"); FIG = os.path.join(os.path.dirname(__file__), "figs")
os.makedirs(FIG, exist_ok=True)
S = json.load(open(os.path.join(OUT, "summary.json")))
SEASONS = [s for s in ["197", "190", "181", "173", "154"] if s in S]
NAME = {"197": "Push Back 25-26", "190": "High Stakes 24-25", "181": "Over Under 23-24", "173": "Spin Up 22-23", "154": "Tipping Point 21-22"}
ROLE = {"197": "exploration", "190": "exploration", "181": "confirmation", "173": "confirmation", "154": "replication"}
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
TEXT, TEXT2, GRID = "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({"font.size": 9, "font.family": "serif", "axes.edgecolor": GRID, "axes.labelcolor": TEXT,
                     "xtick.color": TEXT2, "ytick.color": TEXT2, "axes.grid": True, "axes.axisbelow": True,
                     "grid.color": GRID, "grid.linewidth": 0.8, "axes.spines.top": False, "axes.spines.right": False,
                     "legend.frameon": False, "lines.linewidth": 2, "figure.dpi": 200})
ylab = [f"{NAME[s]}\n({ROLE[s]})" for s in SEASONS]
Y = np.arange(len(SEASONS))[::-1]


def save(fig, name):
    fig.tight_layout(); fig.savefig(os.path.join(FIG, name)); plt.close(fig)


# Figure 1: partner and opponent effects relative to own effect
fig, ax = plt.subplots(figsize=(6.2, 2.6))
for y, s in zip(Y, SEASONS):
    L = S[s]["luck"]
    ax.errorbar(L["partner_ratio"], y, xerr=[[L["partner_ratio"] - L["partner_ratio_ci"][0]], [L["partner_ratio_ci"][1] - L["partner_ratio"]]],
                fmt="o", color=BLUE, ms=5, elinewidth=2, capsize=0)
    ax.text(L["partner_ratio_ci"][1] + 0.03, y, f"{L['partner_ratio']:.2f}", va="center", color=TEXT, fontsize=8)
ax.axvline(1, color=TEXT2, lw=1); ax.axvline(0.5, color=TEXT2, lw=1, ls="--")
ax.text(1.02, Y.max() + 0.55, "equal per-unit effect (reference)", ha="left", color=TEXT2, fontsize=7)
ax.text(0.48, Y.max() + 0.55, "frozen H1 threshold", ha="right", color=TEXT2, fontsize=7)
ax.set_yticks(Y, ylab); ax.set_xlim(0, 1.4); ax.set_ylim(-0.6, Y.max() + 0.9)
ax.set_xlabel("Effect of mean partner strength on win rate, relative to own strength (95% CI)")
ax.grid(axis="y", visible=False)
save(fig, "fig_partner.pdf")

# Figure 0 (post hoc): what a qualification record is made of
PH = json.load(open(os.path.join(OUT, "posthoc_summary.json")))
fig, ax = plt.subplots(figsize=(6.2, 2.5))
parts = [("dec_own", BLUE, "Team's own strength"), ("dec_sched", ORANGE, "Partners and opponents drawn"),
         ("dec_noise", "#c8c8c8", "Remainder (called noise)")]
for y, s in zip(Y, SEASONS):
    left = 0.0
    for k, col, lab in parts:
        v = 100 * PH[s][k]
        ax.barh(y, v, left=left, height=0.62, color=col, edgecolor="white", linewidth=1.5, label=lab if s == SEASONS[0] else None)
        ax.text(left + v / 2, y, f"{v:.0f}%", ha="center", va="center", fontsize=7.5,
                color="white" if col != "#c8c8c8" else TEXT)
        left += v
ax.set_yticks(Y, ylab); ax.set_xlim(0, 100); ax.grid(axis="y", visible=False)
ax.set_xlabel("Share of the spread in win rate at an event (mean over events of 24+ teams)")
ax.legend(loc="upper center", bbox_to_anchor=(0.45, 1.17), ncol=3, fontsize=7.5, handlelength=1.2, columnspacing=1.0)
save(fig, "fig_decompose.pdf")

# Figure 2: split-half reproducibility per event
fig, ax = plt.subplots(figsize=(6.2, 3.1))
for y, s in zip(Y, SEASONS):
    SH = pd.read_parquet(os.path.join(OUT, f"splithalf_{s}.parquet"))
    SO = pd.read_parquet(os.path.join(OUT, f"posthoc_splithalf_{s}.parquet"))
    SH = SH.merge(SO[["ed", "half_official"]], on="ed", how="left")
    for off, col, colr, lab in [(0.25, "half_win", "#9c9c9c", "Win rate"), (0.0, "half_official", ORANGE, "Official-style order"),
                                (-0.25, "half_ropr", BLUE, "Ridge OPR")]:
        v = SH[col].dropna()
        q1, med, q3 = np.percentile(v, [25, 50, 75])
        ax.plot([q1, q3], [y + off, y + off], color=colr, lw=5, solid_capstyle="butt", alpha=0.45)
        ax.plot(med, y + off, "o", color=colr, ms=5, label=lab if s == SEASONS[0] else None)
ax.set_yticks(Y, ylab); ax.set_xlim(-0.1, 1); ax.grid(axis="y", visible=False)
ax.set_xlabel("Spearman correlation between the two halves of an event")
ax.legend(loc="upper center", bbox_to_anchor=(0.5, 1.12), ncol=3, fontsize=8)
save(fig, "fig_splithalf.pdf")

# Figure 3: elimination accuracy by method
fig, ax = plt.subplots(figsize=(6.2, 2.8))
for y, s in zip(Y, SEASONS):
    e = S[s]["elims"]
    for k, col, lab, mk, dy in [("common_rank", "#9c9c9c", "Official rank", "o", 0.0), ("common_ccwm", AQUA, "CCWM", "s", 0.12),
                                ("common_ropr", BLUE, "Ridge OPR", "D", -0.12)]:
        ax.plot(100 * e[k], y + dy, mk, color=col, ms=5, label=lab if s == SEASONS[0] else None)
        if k == "common_ropr":
            lo, hi = e["common_ropr_ci"]
ax.set_yticks(Y, ylab); ax.grid(axis="y", visible=False)
ax.set_xlabel("Elimination matches called correctly (%)")
ax.legend(loc="upper center", bbox_to_anchor=(0.5, 1.14), fontsize=8, ncol=3)
save(fig, "fig_elims.pdf")

# Figure: simulation, seeding accuracy vs matches per team (penalty estimated per event, +-2 MC SE)
g = pd.read_csv(os.path.join(OUT, "posthoc_sim_grid.csv"))
fig, axes = plt.subplots(1, 2, figsize=(6.2, 2.6), sharey=True)
for ax, snr in zip(axes, [0.7, 1.3]):
    for rk, col, lab in [("official", "#9c9c9c", "Official ranking"), ("ridge_est", BLUE, "Ridge OPR")]:
        d = g[(g.snr == snr) & (g.ranker == rk)].sort_values("m")
        ax.errorbar(d.m, d["mean"], yerr=2 * d["se"], color=col, marker="o", ms=3.5, capsize=2, lw=1.2, label=lab)
    ax.set_title(f"signal-to-noise {snr}", fontsize=8, loc="left", color=TEXT2)
    ax.set_xlabel("Qualification matches per team"); ax.set_ylim(3, 8)
axes[0].set_ylabel("True top 8 seeded top 8")
axes[0].legend(fontsize=7, loc="upper left")
save(fig, "fig_sim.pdf")

# Figure: simulated rule changes (+-2 MC SE)
F = pd.read_csv(os.path.join(OUT, "posthoc_sim_fixes.csv")); F = F[F.m == 8]
order = [("random schedule", "official", "Current rule"), ("swiss second half (split)", "official", "Swiss-style second half"),
         ("random schedule", "wp_then_ropr", "Win Points, ridge OPR tiebreak"), ("random schedule", "winonly", "Win-only rating"),
         ("random schedule", "ridge_est", "Rank by ridge OPR"), ("strong partnered with weak", "official", "Pair strong with weak")]
fig, ax = plt.subplots(figsize=(6.2, 2.9))
for j, (snr, col, lab) in enumerate([(0.7, "#9dc8f7", "signal-to-noise 0.7"), (1.3, BLUE, "signal-to-noise 1.3")]):
    rows = [F[(F.snr == snr) & (F.variant == v) & (F.ranker == r)].iloc[0] for v, r, _ in order]
    vals = [r["mean"] for r in rows]; err = [2 * r["se"] for r in rows]
    ax.barh(np.arange(len(order)) + (j - 0.5) * 0.36, vals, height=0.32, color=col, label=lab, xerr=err,
            error_kw=dict(lw=0.8, capsize=1.5, ecolor=TEXT2))
    for i, v in enumerate(vals):
        ax.text(v + 0.18, i + (j - 0.5) * 0.36, f"{v:.1f}", va="center", fontsize=7, color=TEXT)
ax.grid(axis="y", visible=False); ax.set_yticks(range(len(order)), [l for _, _, l in order]); ax.invert_yaxis()
ax.set_xlim(0, 8); ax.set_xlabel("True top 8 seeded top 8 (32 teams, 8 matches per team)")
ax.legend(fontsize=7, loc="lower right")
save(fig, "fig_fixes.pdf")
print("figures for", SEASONS)
