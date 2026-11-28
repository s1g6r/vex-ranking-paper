"""Turn out/summary.json and the simulation CSVs into LaTeX macros and tables, so every number in the
paper is generated from the analysis outputs rather than typed. Usage: python paper/make_numbers.py"""
import json, os
import numpy as np, pandas as pd

BASE = os.path.join(os.path.dirname(__file__), "..")
OUT = os.path.join(BASE, "out")
S = json.load(open(os.path.join(OUT, "summary.json")))
SEASONS = [s for s in ["197", "190", "181", "173", "154"] if s in S]
TAG = {"197": "PB", "190": "HS", "181": "OU", "173": "SU", "154": "TP"}
NAME = {"197": "Push Back", "190": "High Stakes", "181": "Over Under", "173": "Spin Up", "154": "Tipping Point"}
YEAR = {"197": "2025--26", "190": "2024--25", "181": "2023--24", "173": "2022--23", "154": "2021--22"}
ROLE = {"197": "Exploration", "190": "Exploration", "181": "Confirmation", "173": "Confirmation", "154": "Replication"}

f2 = lambda x: f"{x:.2f}"
pct = lambda x: f"{100 * x:.1f}"
pts = lambda x: f"{100 * x:+.1f}"
ci2 = lambda c: f"{c[0]:.2f}--{c[1]:.2f}"
cipts = lambda c: f"{100 * c[0]:+.1f} to {100 * c[1]:+.1f}"
num = lambda x: f"{int(round(x)):,}".replace(",", "{,}")

macros = []
def mac(name, val):
    macros.append(f"\\newcommand{{\\{name}}}{{{val}}}")

for s in SEASONS:
    d, t = S[s], TAG[s]
    c, L, L20, rc, sh, e, n, tw = (d["calib"], d["luck"], d["luck_min20"], d["randcheck"], d["splithalf"],
                                    d["elims"], d["next"], d["twin_matched"])
    mac(f"nEvents{t}", num(c["events"])); mac(f"nMatches{t}", num(c["matches"]))
    mac(f"snr{t}", f2(c["snr_median"])); mac(f"tango{t}", f"{100 * d['tango_median_share']:.0f}")
    mac(f"awp{t}", pct(c["awp_mean"]))
    mac(f"pr{t}", f2(L["partner_ratio"])); mac(f"prCI{t}", ci2(L["partner_ratio_ci"]))
    mac(f"prTwenty{t}", f2(L20["partner_ratio"])); mac(f"prTwentyCI{t}", ci2(L20["partner_ratio_ci"]))
    mac(f"orat{t}", f2(L["opponent_ratio"])); mac(f"lnEv{t}", num(L["n_events"])); mac(f"lnTeam{t}", num(L["n_teams"]))
    mac(f"rcz{t}", f2(rc["z"])); mac(f"rcobs{t}", f"{rc['obs']:.3f}"); mac(f"rcnull{t}", f"{rc['null']:.3f}")
    mac(f"shWin{t}", f2(sh["half_win"])); mac(f"shOpr{t}", f2(sh["half_ropr"]))
    mac(f"relWin{t}", f2(sh["rel_win"])); mac(f"relOpr{t}", f2(sh["rel_ropr"]))
    mac(f"shBetter{t}", f"{100 * sh['ropr_better_share']:.0f}"); mac(f"shEv{t}", num(sh["events"]))
    mac(f"elN{t}", num(e["common_n"])); mac(f"elRank{t}", pct(e["common_rank"])); mac(f"elRopr{t}", pct(e["common_ropr"]))
    mac(f"elCcwm{t}", pct(e["common_ccwm"])); mac(f"elOpr{t}", pct(e["common_opr"])); mac(f"elWp{t}", pct(e["common_avg_wp"]))
    mac(f"elDiff{t}", pts(e["diff_ropr_vs_rank"])); mac(f"elDiffCI{t}", cipts(e["diff_ropr_vs_rank_ci"]))
    mac(f"nxRank{t}", f2(n["pct->next_pct"])); mac(f"nxOpr{t}", f2(n["ropr_z->next_pct"]))
    mac(f"nxRankR{t}", f2(n["pct->next_ropr_z"])); mac(f"nxOprR{t}", f2(n["ropr_z->next_ropr_z"]))
    if "diff_ropr_vs_pct_nextrank_ci" in n:
        mac(f"nxDiffCI{t}", f"{n['diff_ropr_vs_pct_nextrank_ci'][0]:.3f}--{n['diff_ropr_vs_pct_nextrank_ci'][1]:.3f}")
    mac(f"nxPairs{t}", num(n["pairs"]))
    mac(f"twOffD{t}", f"{tw['off_top8_direct']:.1f}"); mac(f"twOffM{t}", f"{tw['off_top8_matched']:.1f}")
    mac(f"twOprD{t}", f"{tw['ropr_top8_direct']:.1f}"); mac(f"twOprM{t}", f"{tw['ropr_top8_matched']:.1f}")
    mac(f"twSnrM{t}", f2(tw["snr_matched"])); mac(f"twBestD{t}", f"{100 * tw['best_missed_direct']:.0f}")
    mac(f"twBestM{t}", f"{100 * tw['best_missed_matched']:.0f}")
    mac(f"topOverlap{t}", f"{8 * d['top8_overlap_ropr_mean']:.1f}")

# min-max ranges across the analyzed seasons (used in abstract and summary sentences)
def rng_(vals, fmt):
    lo, hi = fmt(min(vals)), fmt(max(vals))
    if min(vals) < 0:
        sg = lambda t: t.replace("-", "$-$", 1) if t.startswith("-") else t
        return f"{sg(lo)} to {sg(hi)}"
    return f"{lo}--{hi}"
V = lambda f: [f(S[s]) for s in SEASONS]
mac("evRange", rng_(V(lambda d: d["calib"]["events"]), lambda x: num(x)))
mac("prRange", rng_(V(lambda d: d["luck"]["partner_ratio"]), f2))
mac("shWinRange", rng_(V(lambda d: d["splithalf"]["half_win"]), f2))
mac("shOprRange", rng_(V(lambda d: d["splithalf"]["half_ropr"]), f2))
mac("shBetterRange", rng_(V(lambda d: 100 * d["splithalf"]["ropr_better_share"]), lambda x: f"{x:.0f}"))
mac("elDiffRange", rng_(V(lambda d: 100 * d["elims"]["diff_ropr_vs_rank"]), lambda x: f"{x:.1f}"))
mac("elNmin", num(min(V(lambda d: d["elims"]["common_n"]))))
mac("rczRange", rng_(V(lambda d: d["randcheck"]["z"]), f2))
mac("oratRange", rng_(V(lambda d: d["luck"]["opponent_ratio"]), f2))
mac("snrRange", rng_(V(lambda d: d["calib"]["snr_median"]), f2))
mac("twOffRange", rng_(V(lambda d: d["twin_matched"]["off_top8_direct"]) + V(lambda d: d["twin_matched"]["off_top8_matched"]), lambda x: f"{x:.1f}"))
mac("twOprRange", rng_(V(lambda d: d["twin_matched"]["ropr_top8_direct"]) + V(lambda d: d["twin_matched"]["ropr_top8_matched"]), lambda x: f"{x:.1f}"))
mac("twBestRange", rng_(V(lambda d: 100 * d["twin_matched"]["best_missed_direct"]) + V(lambda d: 100 * d["twin_matched"]["best_missed_matched"]), lambda x: f"{x:.0f}"))
mac("nSeasons", str(len(SEASONS)))
if "154" in S:
    mac("ccwmMinusOprTP", f"{100 * (S['154']['elims']['common_ropr'] - S['154']['elims']['common_ccwm']):.1f}")
conf = [s for s in SEASONS if ROLE[s] in ("Confirmation", "Replication")]
if conf:
    mac("prCIlo", f2(min(S[s]["luck"]["partner_ratio_ci"][0] for s in conf)))
    mac("elCIlo", f"{min(100 * S[s]['elims']['diff_ropr_vs_rank_ci'][0] for s in conf):+.1f}")

# range of the noise-share across seasons
tg = [100 * S[s]["tango_median_share"] for s in SEASONS]
mac("tangoRange", f"{min(tg):.0f}--{max(tg):.0f}")

# post-hoc: schedule effect in ranking places (pooled over the seasons in the file)
spp = os.path.join(OUT, "schedule_places.csv")
if os.path.exists(spp):
    SP = pd.read_csv(spp)
    mac("spTeams", f"{SP.median_teams.median():.0f}"); mac("spShift", f"{SP.mean_shift.mean():.1f}")
    mac("spPninety", f"{SP.p90_shift.mean():.0f}"); mac("spKept", f"{8 * SP.top8_kept.mean():.1f}")
    mac("spSeasons", str(len(SP)))

# exploratory decomposition (explore/decompose.py)
dcp = os.path.join(BASE, "explore", "decompose.csv")
if os.path.exists(dcp):
    DC = pd.read_csv(dcp).set_index("snr")
    for col, nm in [("win_rate", "dcWin"), ("wins_true_adjusted", "dcAdj"), ("official", "dcOff"),
                    ("margin_true_adjusted", "dcMarg"), ("ridge_opr", "dcOpr")]:
        mac(nm + "Lo", f"{DC.loc[0.7, col]:.1f}"); mac(nm + "Hi", f"{DC.loc[1.3, col]:.1f}")

# placeholders for seasons not analyzed yet, so the draft compiles
done_tags = [TAG[s] for s in SEASONS]
if done_tags:
    first = done_tags[0]
    base_names = sorted({m[len("\\newcommand{\\"):].split("}")[0][:-len(first)] for m in macros if m.split("}")[0].endswith(first)})
    for t in ["PB", "HS", "OU", "SU", "TP"]:
        if t not in done_tags:
            for b in base_names:
                mac(f"{b}{t}", "\\textbf{[pending]}")

# pooled exploration figures used in the abstract
ex = [s for s in ["197", "190"] if s in S]
cols = "l" + "c" * len(SEASONS)
head = " & ".join([""] + [f"{NAME[s]}" for s in SEASONS]) + r" \\"
sub = " & ".join([""] + [f"{YEAR[s]}, {ROLE[s].lower()}" for s in SEASONS]) + r" \\"

def row(label, fn):
    return " & ".join([label] + [fn(S[s]) for s in SEASONS]) + r" \\"

data_tab = "\n".join([r"\begin{tabular}{" + cols + "}", r"\toprule", head, sub, r"\midrule",
    row("Event-divisions analyzed", lambda d: num(d["calib"]["events"])),
    row("Qualification matches", lambda d: num(d["calib"]["matches"])),
    row("Median teams per event", lambda d: f"{d['calib']['teams_median']:.0f}"),
    row("Median matches per team", lambda d: f"{d['calib']['mpt_median']:.1f}"),
    row("Median signal-to-noise", lambda d: f2(d["calib"]["snr_median"])),
    row("AWP earned per team-match (\\%)", lambda d: pct(d["calib"]["awp_mean"])),
    r"\bottomrule", r"\end{tabular}"])

res_tab = "\n".join([r"\begin{tabular}{" + cols + "}", r"\toprule", head, r"\midrule",
    r"\multicolumn{" + str(len(SEASONS) + 1) + r"}{l}{\emph{Partner luck (E2)}} \\",
    row("Partner / own effect", lambda d: f2(d["luck"]["partner_ratio"])),
    row("\\quad 95\\% CI", lambda d: ci2(d["luck"]["partner_ratio_ci"])),
    row("Mean opponent / own effect", lambda d: f2(d["luck"]["opponent_ratio"])),
    row("Randomization check $z$", lambda d: f2(d["randcheck"]["z"])),
    r"\multicolumn{" + str(len(SEASONS) + 1) + r"}{l}{\emph{Reproducibility within an event (E7), median event}} \\",
    row("Half-vs-half, win rate", lambda d: f2(d["splithalf"]["half_win"])),
    row("Half-vs-half, ridge OPR", lambda d: f2(d["splithalf"]["half_ropr"])),
    row("Events where ridge OPR is more reproducible (\\%)", lambda d: f"{100 * d['splithalf']['ropr_better_share']:.0f}"),
    r"\multicolumn{" + str(len(SEASONS) + 1) + r"}{l}{\emph{Elimination winners called correctly, \% (E3)}} \\",
    row("Official rank", lambda d: pct(d["elims"]["common_rank"])),
    row("Average Win Points", lambda d: pct(d["elims"]["common_avg_wp"])),
    row("OPR", lambda d: pct(d["elims"]["common_opr"])),
    row("Ridge OPR", lambda d: pct(d["elims"]["common_ropr"])),
    row("CCWM", lambda d: pct(d["elims"]["common_ccwm"])),
    row("Ridge OPR $-$ rank (points)", lambda d: pts(d["elims"]["diff_ropr_vs_rank"])),
    row("\\quad 95\\% CI", lambda d: cipts(d["elims"]["diff_ropr_vs_rank_ci"])),
    row("Matches", lambda d: num(d["elims"]["common_n"])),
    r"\multicolumn{" + str(len(SEASONS) + 1) + r"}{l}{\emph{Predicting the team's rank at its next event, Spearman (E5)}} \\",
    row("Rank percentile now", lambda d: f2(d["next"]["pct->next_pct"])),
    row("Ridge OPR now", lambda d: f2(d["next"]["ropr_z->next_pct"])),
    row("Team-event pairs", lambda d: num(d["next"]["pairs"])),
    r"\bottomrule", r"\end{tabular}"])

def verdict(ok):
    return "supported" if ok else "\\textbf{not supported}"

hyp_rows = []
for s in SEASONS:
    if ROLE[s] not in ("Confirmation", "Replication"):
        continue
    d = S[s]
    h1 = d["luck"]["partner_ratio_ci"][0] > 0.5
    h2 = d["elims"]["diff_ropr_vs_rank_ci"][0] > 0
    h3 = d["next"].get("diff_ropr_vs_pct_nextrank_ci", [np.nan])[0] > 0
    h4 = d["splithalf"]["rel_diff_median"] > 0 and d["splithalf"]["ropr_better_share"] > 0.5
    h5 = abs(d["randcheck"]["z"]) < 3
    p6 = (d["elims"]["common_ccwm"] - d["elims"]["common_ropr"] >= 0) if s == "154" else None
    hyp_rows.append((s, [h1, h2, h3, h4, h5, p6]))
if hyp_rows:
    hyp_tab = "\n".join([r"\begin{tabular}{l" + "c" * len(hyp_rows) + "}", r"\toprule",
        " & ".join(["Hypothesis"] + [NAME[s] for s, _ in hyp_rows]) + r" \\", r"\midrule"] +
        [" & ".join([lab] + [("--" if h[i] is None else verdict(h[i])) for _, h in hyp_rows]) + r" \\" for i, lab in enumerate([
            "H1 partner/own effect, CI above 0.5", "H2 ridge OPR beats rank on eliminations",
            "H3 ridge OPR beats rank on next-event rank", "H4 ridge OPR more reproducible",
            "H5 schedule random ($|z|<3$)", "P6 CCWM at least as good as ridge OPR (defense game)"])
         if i < 5 or any(h[5] is not None for _, h in hyp_rows)] + [r"\bottomrule", r"\end{tabular}"])
else:
    hyp_tab = r"\emph{Confirmation seasons not yet analyzed.}"

with open(os.path.join(os.path.dirname(__file__), "numbers.tex"), "w") as fh:
    fh.write("\n".join(macros) + "\n")
for name, body in [("tab_data.tex", data_tab), ("tab_results.tex", res_tab), ("tab_hyp.tex", hyp_tab)]:
    with open(os.path.join(os.path.dirname(__file__), name), "w") as fh:
        fh.write(body + "\n")
print("seasons", SEASONS, "macros", len(macros))
