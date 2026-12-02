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

macros = {}
def mac(name, val):
    macros[name] = val   # a later definition replaces an earlier one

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
mac("snrMatchedRange", rng_(V(lambda d: d["twin_matched"]["snr_matched"]), f2))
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

TMj = json.load(open(os.path.join(OUT, "posthoc_timing.json"))) if os.path.exists(os.path.join(OUT, "posthoc_timing.json")) else None
for _s in SEASONS:
    S[_s]["_s"] = _s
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
    row("Published rank", lambda d: pct(d["elims"]["common_rank"])),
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
    row("Difference, 95\\% CI", lambda d: f"{d['next']['diff_ropr_vs_pct_nextrank_ci'][0]:.3f} to {d['next']['diff_ropr_vs_pct_nextrank_ci'][1]:.3f}"),
    row("Team-event pairs", lambda d: num(d["next"]["pairs"])),
    *([row("Difference, source ended before next began$^a$", lambda d: "{:.3f} to {:.3f}".format(*TMj[d["_s"]]["next_event"]["strict"]["diff_ropr_vs_pct_nextrank_ci"])),
       row("\\quad pairs kept", lambda d: num(TMj[d["_s"]]["next_event"]["strict"]["pairs"]))] if TMj else []),
    r"\bottomrule", r"\end{tabular}"])


# ---------------- post-hoc checks (added after the plan was frozen) ----------------
PHp = os.path.join(OUT, "posthoc_summary.json")
post_tab, dc_tab = r"\emph{pending}", r"\emph{pending}"
if os.path.exists(PHp):
    PH = json.load(open(PHp))
    P = lambda f: [f(PH[s]) for s in SEASONS]
    p0 = lambda x: f"{100 * x:.0f}"
    f3 = lambda x: f"{x:.3f}"
    for s in SEASONS:
        t, r = TAG[s], PH[s]
        mac(f"decOwn{t}", p0(r["dec_own"])); mac(f"decSched{t}", p0(r["dec_sched"])); mac(f"decNoise{t}", p0(r["dec_noise"]))
        mac(f"shOff{t}", f2(r["sh_official"]))
        E = r["elims"]
        mac(f"llRank{t}", f3(E["rank"]["logloss"])); mac(f"llRopr{t}", f3(E["ropr"]["logloss"]))
        mac(f"llBest{t}", f3(E["elo0+ropr"]["logloss"]))
    mac("decOwnRange", rng_(P(lambda r: 100 * r["dec_own"]), lambda x: f"{x:.0f}"))
    mac("decSchedRange", rng_(P(lambda r: 100 * r["dec_sched"]), lambda x: f"{x:.0f}"))
    mac("decNoiseRange", rng_(P(lambda r: 100 * r["dec_noise"]), lambda x: f"{x:.0f}"))
    mac("decModelOwnRange", rng_(P(lambda r: 100 * r["dec_model_own"]), lambda x: f"{x:.0f}"))
    mac("decEvRange", rng_(P(lambda r: r["dec_events"]), num))
    ds = PH["decompose_sim"]
    mac("decBiasOwn", f"{abs(100 * ds['own']):.0f}"); mac("decBiasSched", f"{abs(100 * ds['sched']):.0f}")
    mac("decBiasModel", f"{abs(100 * ds['model_own']):.0f}"); mac("decSimN", num(ds["n"]))
    mac("shOffRange", rng_(P(lambda r: r["sh_official"]), f2))
    mac("shOffBetterRange", rng_(P(lambda r: 100 * r["sh_ropr_better_official"]), lambda x: f"{x:.0f}"))
    mac("shTopOffRange", rng_(P(lambda r: 8 * r["sh_top8_official"]), lambda x: f"{x:.1f}"))
    mac("shTopOprRange", rng_(P(lambda r: 8 * r["sh_top8_ropr"]), lambda x: f"{x:.1f}"))
    mac("llGainRange", rng_(P(lambda r: r["elims"]["gain_rank+ropr"][0]), f3))
    mac("llGainLo", f3(min(P(lambda r: r["elims"]["gain_rank+ropr"][1]))))
    mac("llZRange", rng_(P(lambda r: r["elims"]["glm_rank_ropr"]["z"]["ropr"]), lambda x: f"{x:.0f}"))
    mac("llRankAddRange", rng_(P(lambda r: r["elims"]["ropr"]["logloss"] - r["elims"]["rank+ropr"]["logloss"]), f3))
    mac("eloK", str(PH["eloK"]))
    if all("grade_single_ratio" in PH[s] for s in SEASONS):
        mac("gradeRatioRange", rng_(P(lambda r: r["grade_single_ratio"]), f2))
        mac("gradeOwnRange", rng_(P(lambda r: 100 * r["grade_single_own"]), lambda x: f"{x:.0f}"))
        mac("gradeSchedRange", rng_(P(lambda r: 100 * r["grade_single_sched"]), lambda x: f"{x:.0f}"))
    mac("llBestGainRange", rng_(P(lambda r: r["elims"]["ropr"]["logloss"] - r["elims"]["elo0+ropr"]["logloss"]), f3))
    pp = os.path.join(OUT, "posthoc_precise_sim.csv")
    if os.path.exists(pp):
        PP = pd.read_csv(pp)
        mac("precSimMean", f2(PP.ratio_20plus.mean())); mac("precSimN", str(len(PP)))
        mac("precSimRange", rng_(list(PP.ratio_20plus), f2))
    ss = PH["strength_sim"]
    mac("simRatioRange", rng_([ss["min_setting_z"], ss["max_setting_z"]], f2)); mac("simSeasons", str(ss["seasons"]))
    mac("simRatioAll", f2(ss["overall_z"]))
    have = [s for s in SEASONS if "strength" in PH[s]]
    if have:
        Q = lambda v, k="ratio": [PH[s]["strength"][v][k] for s in have if v in PH[s]["strength"]]
        mac("stZRange", rng_(Q("z"), f2)); mac("stEventRange", rng_(Q("event"), f2)); mac("stPastRange", rng_(Q("past"), f2))
        mac("stKnownRange", rng_(Q("z", "ratio_all_known") + Q("event", "ratio_all_known") + Q("past", "ratio_all_known"), f2))
        mac("stLoCI", f2(min(min(PH[s]["strength"][v]["ci"][0] for v in PH[s]["strength"]) for s in have)))
        mac("stN", str(len(have)))
    # table of post-hoc results
    rowp = lambda label, fn: " & ".join([label] + [fn(PH[s]) for s in SEASONS]) + r" \\"
    mc = lambda txt: r"\multicolumn{" + str(len(SEASONS) + 1) + r"}{l}{\emph{" + txt + r"}} \\"
    strow = lambda v, k="ratio": (lambda r: f2(r["strength"][v][k]) if "strength" in r and v in r["strength"] else "--")
    post_tab = "\n".join([r"\begin{tabular}{" + cols + "}", r"\toprule", head, r"\midrule",
        mc("Share of the spread in win rate at an event, mean over events (\\%)"),
        rowp("Team's own strength", lambda r: p0(r["dec_own"])),
        rowp("Partners and opponents drawn", lambda r: p0(r["dec_sched"])),
        rowp("Match-to-match noise", lambda r: p0(r["dec_noise"])),
        rowp("Events", lambda r: num(r["dec_events"])),
        mc("Half-vs-half Spearman, median event"),
        rowp("Win rate (as E7)", lambda r: f2(r["sh_win"])),
        rowp("Official-style order", lambda r: f2(r["sh_official"])),
        rowp("Ridge OPR (as E7)", lambda r: f2(r["sh_ropr"])),
        mc("Elimination matches, cross-validated log-loss (lower is better)"),
        rowp("Official rank", lambda r: f3(r["elims"]["rank"]["logloss"])),
        rowp("Ridge OPR", lambda r: f3(r["elims"]["ropr"]["logloss"])),
        rowp("Rank and ridge OPR", lambda r: f3(r["elims"]["rank+ropr"]["logloss"])),
        rowp("Season Elo before the event", lambda r: f3(r["elims"]["elo0"]["logloss"])),
        rowp("Season Elo after qualification", lambda r: f3(r["elims"]["elo1"]["logloss"])),
        rowp("Season Elo before + ridge OPR", lambda r: f3(r["elims"]["elo0+ropr"]["logloss"])),
        rowp("Brier score, rank / ridge OPR", lambda r: f"{r['elims']['rank']['brier']:.3f} / {r['elims']['ropr']['brier']:.3f}"),
        mc("Partner / own ratio under other strength measures (sample of up to 300 events)"),
        rowp("Original measure, same sample", strow("z")),
        rowp("Season model with event intercepts", strow("event")),
        rowp("Earlier events only", strow("past")),
        rowp("Original, unknown teams dropped", strow("z", "ratio_all_known")),
        r"\bottomrule", r"\end{tabular}"])
    if "datacount" in PH:
        DCt = PH["datacount"]
        rowd = lambda label, fn: " & ".join([label] + [fn(DCt[s]) if s in DCt else "--" for s in SEASONS]) + r" \\"
        dc_tab = "\n".join([r"\begin{tabular}{" + cols + "}", r"\toprule", head, r"\midrule",
            rowd("Events listed", lambda d: num(d["events_listed"])),
            rowd("Events with match data", lambda d: num(d["events_with_matches"])),
            rowd("Event-divisions with match data", lambda d: num(d["divisions_with_matches"])),
            rowd("Qualification matches downloaded", lambda d: num(d["quals_raw"])),
            rowd("\\quad dropped: not two teams per alliance", lambda d: num(d["quals_not_2v2"])),
            rowd("\\quad dropped: recorded 0--0", lambda d: num(d["quals_zero_zero"])),
            rowd("Qualification matches kept", lambda d: num(d["quals_kept"])),
            rowd("\\quad of which ties (\\%)", lambda d: pct(d["quals_ties"] / d["quals_kept"])),
            " & ".join(["Event-divisions with 8+ teams and 10+ matches (Table 1)"] + [num(S[x]["calib"]["events"]) for x in SEASONS]) + r" \\",
            " & ".join(["\\quad qualification matches in them"] + [num(S[x]["calib"]["matches"]) for x in SEASONS]) + r" \\",
            rowd("Elimination matches kept", lambda d: num(d["elims_kept"])),
            rowd("Teams", lambda d: num(d["teams"])),
            rowd("E2 target event-divisions", lambda d: num(d["e2_events"])),
            rowd("E2 team rows / with season strength", lambda d: f"{num(d['e2_team_rows'])} / {num(d['e2_team_rows_used'])}"),
            rowd("Teams listed as middle school (\\%)", lambda d: pct(d["teams_ms_share"]) if "teams_ms_share" in d else "--"),
            rowd("E2 events mixing grades (\\%)", lambda d: pct(d["e2_events_mixed"]) if "e2_events_mixed" in d else "--"),
            r"\bottomrule", r"\end{tabular}"])
        mac("msShareRange", rng_([100 * DCt[s]["teams_ms_share"] for s in SEASONS if s in DCt and "teams_ms_share" in DCt[s]], lambda x: f"{x:.0f}"))
        mac("mixRange", rng_([100 * DCt[s]["e2_events_mixed"] for s in SEASONS if s in DCt and "e2_events_mixed" in DCt[s]], lambda x: f"{x:.0f}"))

# ---------------- checks added after the outside review ----------------
def J(name):
    p = os.path.join(OUT, name)
    return json.load(open(p)) if os.path.exists(p) else None
pt_tab = r"\emph{pending}"
PT = J("posthoc_partner.json")
if PT:
    Pm = lambda f: [f(PT[s]["main"]) for s in SEASONS]
    mac("iqrOwnRange", rng_(Pm(lambda r: r["own"]["iqr_effect_pts"]), lambda x: f"{x:.0f}"))
    mac("iqrPartnerRange", rng_(Pm(lambda r: r["partner"]["iqr_effect_pts"]), lambda x: f"{x:.0f}"))
    mac("iqrOppRange", rng_(Pm(lambda r: -r["opponent"]["iqr_effect_pts"]), lambda x: f"{x:.0f}"))
    mac("schedSdRatioRange", rng_(Pm(lambda r: r["sched_sd_over_own_sd"]), f2))
    mac("twentyShareRange", rng_([100 * PT[s]["twenty_plus"]["n_teams"] / PT[s]["main"]["n_teams"] for s in SEASONS], lambda x: f"{x:.0f}"))
    rp = lambda label, fn: " & ".join([label] + [fn(PT[s]["main"]) for s in SEASONS]) + r" \\"
    cs = lambda c: (lambda r: f"{r[c]['coef']:.3f} ({r[c]['se']:.3f})")
    pt_tab = "\n".join([r"\begin{tabular}{" + cols + "}", r"\toprule", head, r"\midrule",
        rp("Own strength: coefficient (SE)", cs("own")),
        rp("\\quad spread (SD) / IQR effect, points", lambda r: f"{r['own']['sd']:.2f} / {r['own']['iqr_effect_pts']:+.1f}"),
        rp("Mean partner: coefficient (SE)", cs("partner")),
        rp("\\quad spread (SD) / IQR effect, points", lambda r: f"{r['partner']['sd']:.2f} / {r['partner']['iqr_effect_pts']:+.1f}"),
        rp("Mean opponent: coefficient (SE)", cs("opponent")),
        rp("\\quad spread (SD) / IQR effect, points", lambda r: f"{r['opponent']['sd']:.2f} / {r['opponent']['iqr_effect_pts']:+.1f}"),
        rp("Draw SD / own SD", lambda r: f2(r["sched_sd_over_own_sd"])),
        rp("Teams / events", lambda r: f"{num(r['n_teams'])} / {num(r['n_events'])}"),
        " & ".join(["Teams with 20+ outside appearances"] + [num(PT[s]["twenty_plus"]["n_teams"]) for s in SEASONS]) + r" \\",
        r"\bottomrule", r"\end{tabular}"])
E2 = J("posthoc_elims2.json")
if E2:
    Q2 = lambda f: [f(E2[s]) for s in SEASONS]
    mac("llBestGainRange", rng_(Q2(lambda r: r["gain_ll_ropr_to_elo0s+ropr"][0]), lambda x: f"{x:.3f}"))
    mac("llBestGainLo", f"{min(Q2(lambda r: r['gain_ll_ropr_to_elo0s+ropr'][1])):.3f}")
    mac("llGainRange", rng_(Q2(lambda r: r["gain_ll_rank_to_rank+ropr"][0]), lambda x: f"{x:.3f}"))
    mac("llGainLo", f"{min(Q2(lambda r: r['gain_ll_rank_to_rank+ropr'][1])):.3f}")
    mac("llRankAddRange", rng_(Q2(lambda r: r["gain_ll_ropr_to_rank+ropr"][0]), lambda x: f"{x:.3f}"))
    mac("chronoRankRange", rng_(Q2(lambda r: r["chrono"]["rank"]["logloss"]), lambda x: f"{x:.3f}"))
    mac("chronoOprRange", rng_(Q2(lambda r: r["chrono"]["ropr"]["logloss"]), lambda x: f"{x:.3f}"))
    mac("wmprRange", rng_(Q2(lambda r: r["wmpr"]["logloss"]), lambda x: f"{x:.3f}"))
TW = J("posthoc_twin_summary.json")
if TW:
    T2 = lambda keys: [TW[s][k] for s in SEASONS for k in keys if TW[s].get(k) is not None]
    mac("twOffRange", rng_(T2(["off_d", "off_m"]), lambda x: f"{x:.1f}"))
    mac("twOprRange", rng_(T2(["ropr_d", "ropr_m"]), lambda x: f"{x:.1f}"))
    mac("twGainRange", rng_([TW[s][f"ropr_{k}"] - TW[s][f"off_{k}"] for s in SEASONS for k in "dm" if TW[s].get(f"ropr_{k}") is not None], lambda x: f"{x:.1f}"))
    mac("twBestRange", rng_([100 * v for v in T2(["best_missed_d", "best_missed_m"])], lambda x: f"{x:.0f}"))
    mac("snrMatchedRange", rng_(T2(["snr_matched"]), f2))
    miss = [s for s in SEASONS if TW[s].get("matched_unattainable")]
    mac("twUnmatchedName", " and ".join(NAME[s] for s in miss) if miss else "none")
    mac("twUnmatchedObs", ", ".join(f2(TW[s]["obs_agree_rho"]) for s in miss) if miss else "--")
    mac("twUnmatchedMax", ", ".join(f2(TW[s]["sim_agree_max"]) for s in miss) if miss else "--")
    mac("twUnmatchedMaxSnr", ", ".join(f"{TW[s]['sim_agree_max_snr']:.1f}" for s in miss) if miss else "--")
    mac("twOracleDiff", f"{max(abs(TW[s][a] - TW[s][b]) for s in SEASONS for a, b in [('ropr_d', 'orc_d'), ('ropr_m', 'orc_m')] if TW[s].get(a) is not None):.2f}")
    if all("sim_awp_rate" in TW[s] for s in SEASONS):
        mac("awpGapMax", f"{max(abs(TW[s]['sim_awp_rate'] - TW[s]['obs_awp_rate']) for s in SEASONS) * 100:.2f}")
import pandas as pd
dp = os.path.join(OUT, "posthoc_sim_decompose.csv")
if os.path.exists(dp):
    DD = pd.read_csv(dp)
    g = lambda rk, snr, col="mean": float(DD[(DD.ranker == rk) & (DD.snr == snr)][col].iloc[0])
    for rk, nm in [("win_rate", "dcWin"), ("wins_true_adjusted", "dcAdj"), ("official", "dcOff"), ("winonly", "dcWinonly"),
                   ("margin_true_adjusted", "dcMarg"), ("wmpr", "dcWmpr"), ("ridge_est", "dcOpr")]:
        mac(nm + "Lo", f"{g(rk, 0.7):.1f}"); mac(nm + "Hi", f"{g(rk, 1.3):.1f}")
    mac("dcOprGainLo", f"{g('ridge_est', 0.7, 'diff_vs_official'):.1f}"); mac("dcOprGainHi", f"{g('ridge_est', 1.3, 'diff_vs_official'):.1f}")
fp = os.path.join(OUT, "posthoc_sim_fixes.csv")
if os.path.exists(fp):
    FF = pd.read_csv(fp); F8 = FF[FF.m == 8]
    f = lambda v, rk, snr, col="mean": float(F8[(F8.variant == v) & (F8.ranker == rk) & (F8.snr == snr)][col].iloc[0])
    mac("fixOprRange", rng_([f("random schedule", "ridge_est", x, "diff_vs_official") for x in (0.7, 1.3)], lambda x: f"{x:.1f}"))
    mac("fixBalRange", rng_([f("random schedule", "official", x) - f("strong partnered with weak", "official", x) for x in (0.7, 1.3)], lambda x: f"{x:.1f}"))
    mac("topSixteenOffRange", rng_([f("random schedule", "official16", x) for x in (0.7, 1.3)], lambda x: f"{x:.1f}"))
    mac("topSixteenOprRange", rng_([f("random schedule", "ridge_est16", x) for x in (0.7, 1.3)], lambda x: f"{x:.1f}"))
wc = J("posthoc_sim_winonly_C.json")
if wc:
    mac("winonlyC", f"{wc['C']}")
strict = [J(f"posthoc_strength_{s}.json") for s in SEASONS]
if all(x and "past_strict" in x for x in strict):
    mac("stStrictRange", rng_([x["past_strict"]["ratio"] for x in strict], f2))
    allk = [x[v]["ratio_all_known"] for x in strict for v in ("z", "event", "past_strict")]
    mac("stKnownRange", rng_(allk, f2))
AU = J("posthoc_audit.json")
if AU:
    A2 = lambda k: [AU[s][k] for s in SEASONS]
    mac("leagueRange", rng_(A2("league_events"), num))
    mac("nolgRatioRange", rng_(A2("nolg_ratio"), f2))
    mac("nolgElimRange", rng_([100 * v for v in A2("nolg_elim_diff")], lambda x: f"{x:.1f}"))
    mac("zzStartedRange", rng_([100 * a / max(b, 1) for a, b in zip(A2("zero_zero_started"), A2("zero_zero"))], lambda x: f"{x:.0f}"))
    mac("startedShareRange", rng_([100 * v for v in A2("quals_started_share")], lambda x: f"{x:.0f}"))
    mac("recExactRange", rng_([100 * v for v in A2("records_exact")], lambda x: f"{x:.0f}"))
    mac("recOneRange", rng_([100 * v for v in A2("records_within_one")], lambda x: f"{x:.0f}"))
    mac("rcZmeanRange", rng_(A2("rc_z_mean"), f2)); mac("rcZsdRange", rng_(A2("rc_z_sd"), f2))
    mac("rcZtwoRange", rng_([100 * v for v in A2("rc_z_abs_gt2")], lambda x: f"{x:.1f}"))
    mac("corrOPRange", rng_(A2("corr_own_partner"), lambda x: f"{x:.3f}")); mac("corrOORange", rng_(A2("corr_own_opponent"), lambda x: f"{x:.3f}"))
    mac("unknownShareRange", rng_([100 * v for v in A2("unknown_share")], lambda x: f"{x:.0f}"))
    mac("unknownGap", f"{max(abs(AU[s]['partner_dm_known'] - AU[s]['partner_dm_unknown']) for s in SEASONS):.3f}")
AL = J("posthoc_aligned.json")
if AL:
    mac("alignedRange", rng_([AL[s]["ratio"] for s in SEASONS], f2))
    mac("alignedShareRange", rng_([100 * AL[s]["share"] for s in SEASONS], lambda x: f"{x:.0f}"))
DCt0 = J("datacount.json")
if DCt0:
    mac("zzRange", rng_([100 * DCt0[s]["quals_zero_zero"] / DCt0[s]["quals_raw"] for s in SEASONS], lambda x: f"{x:.1f}"))

SC = J("posthoc_strength_common.json")
AL = J("posthoc_aligned.json")
if PHp and os.path.exists(PHp) and E2 and AU:
    f3 = lambda x: f"{x:.3f}"
    rowp = lambda label, fn: " & ".join([label] + [fn(s) for s in SEASONS]) + r" \\"
    mc = lambda txt: r"\multicolumn{" + str(len(SEASONS) + 1) + r"}{l}{\emph{" + txt + r"}} \\"
    st = lambda s, v, k="ratio": (f2(PH[s]["strength"][v][k]) if v in PH[s].get("strength", {}) else "--")
    PH = json.load(open(PHp))
    for s_ in SEASONS:
        sj = J(f"posthoc_strength_{s_}.json")
        if sj: PH[s_]["strength"] = sj
    post_tab = "\n".join([r"\begin{tabular}{" + cols + "}", r"\toprule", head, r"\midrule",
        mc("Half-vs-half Spearman, median event"),
        rowp("Win rate (as E7)", lambda s: f2(PH[s]["sh_win"])),
        rowp("Official-style order", lambda s: f2(PH[s]["sh_official"])),
        rowp("Ridge OPR (as E7)", lambda s: f2(PH[s]["sh_ropr"])),
        mc("Elimination matches, cross-validated log-loss (lower is better)"),
        rowp("Published rank", lambda s: f3(E2[s]["rank"]["logloss"])),
        rowp("Ridge OPR", lambda s: f3(E2[s]["ropr"]["logloss"])),
        rowp("WMPR", lambda s: f3(E2[s]["wmpr"]["logloss"])),
        rowp("Rank and ridge OPR", lambda s: f3(E2[s]["rank+ropr"]["logloss"])),
        rowp("Season Elo before the event", lambda s: f3(E2[s]["elo0s"]["logloss"])),
        rowp("Season Elo before + ridge OPR", lambda s: f3(E2[s]["elo0s+ropr"]["logloss"])),
        rowp("Gain, rank $\\to$ rank + ridge OPR (95\\% CI)", lambda s: "{:.3f} ({:.3f}, {:.3f})".format(*E2[s]["gain_ll_rank_to_rank+ropr"])),
        rowp("Brier score, rank / ridge OPR", lambda s: f"{E2[s]['rank']['brier']:.3f} / {E2[s]['ropr']['brier']:.3f}"),
        rowp("Elimination matches scored", lambda s: num(E2[s]["n"])),
        rowp("Later events only, rank / ridge OPR$^b$", lambda s: f"{TMj[s]['chrono_strict']['rank']['logloss']:.3f} / {TMj[s]['chrono_strict']['ropr']['logloss']:.3f}"),
        rowp("\\quad test matches (train, dropped)", lambda s: f"{num(TMj[s]['chrono_strict']['test_n'])} ({num(TMj[s]['chrono_strict']['train_n'])}, {num(TMj[s]['chrono_strict']['dropped_crossing_n'])})"),
        rowp("Gain, rank $\\to$ ridge OPR, grouped by parent event", lambda s: "{:.3f} ({:.3f}, {:.3f})".format(*TMj[s]["parent_grouped"]["gain_ll_rank_to_ropr"])),
        mc("Partner / own ratio, frozen E2 outcome (published W/L/T record)"),
        rowp("All targets (frozen E2)", lambda s: f2(S[s]["luck"]["partner_ratio"])),
        rowp("League targets removed (name-based screen)", lambda s: f2(AU[s]["nolg_ratio"])),
        rowp("Count-reconciled records only", lambda s: f2(AL[s]["ratio"]) if AL else "--"),
        mc("Partner / own ratio on a sample of up to 300 target events"),
        rowp("Original strength, published win rate", lambda s: f2(SC[s]["z_published"]) if SC else "--"),
        rowp("Original strength, win rate rebuilt from scores", lambda s: st(s, "z")),
        rowp("\\quad unknown teams dropped (rebuilt)", lambda s: st(s, "z", "ratio_all_known")),
        rowp("Season model with event intercepts (rebuilt)", lambda s: st(s, "event")),
        rowp("Only events that ended earlier (rebuilt)", lambda s: st(s, "past_strict")),
        rowp("Common rows: original / ended earlier (rebuilt)", lambda s: f"{SC[s]['common_z']:.2f} / {SC[s]['common_strict']:.2f}" if SC else "--"),
        r"\bottomrule", r"\end{tabular}"])
    if "datacount" in PH:
        DCt = PH["datacount"]
        rowd = lambda label, fn: " & ".join([label] + [fn(DCt[s]) if s in DCt else "--" for s in SEASONS]) + r" \\"
        rowa = lambda label, fn: " & ".join([label] + [fn(AU[s]) for s in SEASONS]) + r" \\"
        dc_tab = "\n".join([r"\begin{tabular}{" + cols + "}", r"\toprule", head, r"\midrule",
            rowd("Events listed (all queried)", lambda d: num(d["events_listed"])),
            rowa("\\quad of which leagues", lambda a: num(a["league_events"])),
            rowd("Events with match data", lambda d: num(d["events_with_matches"])),
            rowd("Event-divisions with match data", lambda d: num(d["divisions_with_matches"])),
            rowd("Qualification matches downloaded", lambda d: num(d["quals_raw"])),
            rowd("\\quad excluded: not two teams per alliance", lambda d: num(d["quals_not_2v2"])),
            rowd("\\quad excluded: recorded 0--0", lambda d: num(d["quals_zero_zero"])),
            rowd("Qualification matches kept", lambda d: num(d["quals_kept"])),
            rowd("\\quad of which ties (\\%)", lambda d: pct(d["quals_ties"] / d["quals_kept"])),
            " & ".join(["Event-divisions with 8+ teams, 10+ matches (Table 1)"] + [num(S[x]["calib"]["events"]) for x in SEASONS]) + r" \\",
            " & ".join(["\\quad qualification matches in them"] + [num(S[x]["calib"]["matches"]) for x in SEASONS]) + r" \\",
            rowd("Teams", lambda d: num(d["teams"])),
            rowd("E2 target event-divisions", lambda d: num(d["e2_events"])),
            rowd("E2 team rows / with season strength", lambda d: f"{num(d['e2_team_rows'])} / {num(d['e2_team_rows_used'])}"),
            rowa("Elimination matches downloaded (not 0--0)", lambda a: num(a["el_kept"])),
            rowa("\\quad at E3 target events", lambda a: num(a["el_in_targets"])),
            rowa("\\quad not tied", lambda a: num(a["el_in_targets_nontie"])),
            rowa("\\quad all four teams rated (E3 rows)", lambda a: num(a["el_rows"])),
            rowa("\\quad no method gives equal sums (main results)", lambda a: num(a["el_common"])),
            rowa("Published records equal to rebuilt (\\%)", lambda a: pct(a["records_exact"])),
            rowd("Teams listed as middle school (\\%)", lambda d: pct(d["teams_ms_share"]) if "teams_ms_share" in d else "--"),
            rowd("E2 events mixing grades (\\%)", lambda d: pct(d["e2_events_mixed"]) if "e2_events_mixed" in d else "--"),
            r"\bottomrule", r"\end{tabular}"])

if SC:
    mac("scOutcomeGap", f"{max(abs(SC[s]['z_published'] - SC[s]['z_rebuilt']) for s in SEASONS):.2f}")
    mac("scCommonZRange", rng_([SC[s]["common_z"] for s in SEASONS], f2))
    mac("scCommonStrictRange", rng_([SC[s]["common_strict"] for s in SEASONS], f2))
    mac("scCommonShareRange", rng_([100 * SC[s]["common_rows"] / SC[s]["outcome_rows"] for s in SEASONS], lambda x: f"{x:.0f}"))
if TMj:
    f3 = lambda x: f"{x:.3f}"
    NE = lambda k: [TMj[s]["next_event"][k] for s in SEASONS]
    mac("nxStrictRemovedRange", rng_([100 * x for x in NE("share_removed")], lambda x: f"{x:.1f}"))
    mac("nxStrictRemovedMax", num(max(NE("removed_pairs"))))
    mac("nxStrictTeamsLostMax", num(max(NE("teams_lost"))))
    mac("nxStrictDiffRange", rng_([TMj[s]["next_event"]["strict"]["diff_ropr_vs_pct_nextrank"] for s in SEASONS], f3))
    mac("nxStrictLoMin", f3(min(TMj[s]["next_event"]["strict"]["diff_ropr_vs_pct_nextrank_ci"][0] for s in SEASONS)))
    mac("nxFrozenDiffRange", rng_([TMj[s]["next_event"]["frozen"]["diff_ropr_vs_pct_nextrank"] for s in SEASONS], f3))
    CH = lambda m: [TMj[s]["chrono_strict"][m]["logloss"] for s in SEASONS]
    mac("chronoRankRange", rng_(CH("rank"), f3)); mac("chronoOprRange", rng_(CH("ropr"), f3))
    mac("chronoGainRange", rng_([TMj[s]["chrono_strict"]["gain_ll_rank_to_ropr"][0] for s in SEASONS], f3))
    mac("chronoGainLo", f3(min(TMj[s]["chrono_strict"]["gain_ll_rank_to_ropr"][1] for s in SEASONS)))
    mac("chronoDropRange", rng_([100 * TMj[s]["chrono_strict"]["dropped_crossing_n"] / (TMj[s]["chrono_strict"]["dropped_crossing_n"] + TMj[s]["chrono_strict"]["train_n"] + TMj[s]["chrono_strict"]["test_n"]) for s in SEASONS], lambda x: f"{x:.0f}"))
    PG = lambda k: [TMj[s]["parent_grouped"][k] for s in SEASONS]
    mac("pgGainRange", rng_([x[0] for x in PG("gain_ll_rank_to_ropr")], f3))
    mac("pgGainLo", f3(min(x[1] for x in PG("gain_ll_rank_to_ropr"))))
    mac("pgMultiRange", rng_(PG("multi_division_parents"), lambda x: f"{x:.0f}"))
if E2:
    mac("probNRange", rng_([E2[s]["n"] for s in SEASONS], num))
    mac("accNRange", rng_([S[s]["elims"]["common_n"] for s in SEASONS], num))


EP = J("posthoc_e2_parent.json")
if EP:
    mac("epParentLoMin", f2(min(EP[s]["parent_ci_400"][0] for s in SEASONS)))
    mac("epFrozenLoMin", f2(min(EP[s]["frozen_ci"][0] for s in SEASONS)))
    mac("epMultiRange", rng_([EP[s]["multi_division_parents"] for s in SEASONS], lambda x: f"{x:.0f}"))
    mac("epMultiRowsRange", rng_([100 * EP[s]["rows_in_multi_division_parents"] for s in SEASONS], lambda x: f"{x:.0f}"))
    mac("epSeRatioMax", f"{max(EP[s]['parent_se_2000'] / EP[s]['ed_se_2000'] for s in SEASONS):.2f}")
    mac("epSeRatioMin", f"{min(EP[s]['parent_se_2000'] / EP[s]['ed_se_2000'] for s in SEASONS):.2f}")
LC = J("posthoc_league_check.json")
if LC:
    mac("lcOverlapRange", rng_([100 * LC[s]["both"] / LC[s]["name"] for s in SEASONS], lambda x: f"{x:.0f}"))
    mac("lcEitherRange", rng_([LC[s]["ratio_no_either"] for s in SEASONS], f2))
WC = J("posthoc_wmpr_checks.json")
if WC:
    real = [WC[s] for s in WC if not s.startswith("sim")]
    mac("wcEvents", num(sum(r["events"] for r in real)))
    _m, _e = f"{max(r['null_max_rel_max'] for r in real):.0e}".split("e")
    mac("wcNullMax", _m + r"\times 10^{" + str(int(_e)) + "}")
    mac("wcNonnullMin", (lambda m, e: m + r"\times 10^{" + str(int(e)) + "}")(*f"{min(r['nonnull_min_rel_regular'] for r in real):.0e}".split("e")))
    mac("wcDefaultFloorRange", rng_([100 * r["share_default_lam_at_floor"] for r in real], lambda x: f"{x:.0f}"))
    mac("wcDefaultTopRange", rng_([100 * (1 - r["share_same_top8_default"]) for r in real], lambda x: f"{x:.0f}"))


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
            "H5 schedule check detects no strength-related draw ($|z|<3$)", "P6 CCWM at least as good as ridge OPR (defense game)"])
         if i < 5 or any(h[5] is not None for _, h in hyp_rows)] + [r"\bottomrule", r"\end{tabular}"])
else:
    hyp_tab = r"\emph{Confirmation seasons not yet analyzed.}"

with open(os.path.join(os.path.dirname(__file__), "numbers.tex"), "w") as fh:
    fh.write("\n".join(f"\\newcommand{{\\{k}}}{{{v}}}" for k, v in macros.items()) + "\n")
for name, body in [("tab_data.tex", data_tab), ("tab_results.tex", res_tab), ("tab_hyp.tex", hyp_tab),
                   ("tab_posthoc.tex", post_tab), ("tab_datacount.tex", dc_tab),
                   ("tab_partner.tex", pt_tab)]:
    with open(os.path.join(os.path.dirname(__file__), name), "w") as fh:
        fh.write(body + "\n")
print("seasons", SEASONS, "macros", len(macros))
