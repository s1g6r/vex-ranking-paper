"""Collect the post-hoc checks (added after the plan was frozen) into out/posthoc_summary.json.
Usage: python posthoc_summary.py"""
import os, json
import numpy as np, pandas as pd

OUT = os.path.join(os.path.dirname(__file__), "..", "out")
SEASONS = ["197", "190", "181", "173", "154"]


def boot_mean(x, B=2000, seed=0):
    x = np.asarray(x, float); x = x[np.isfinite(x)]
    rng = np.random.default_rng(seed)
    b = [x[rng.integers(0, len(x), len(x))].mean() for _ in range(B)]
    return [float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5))]


res = {}
sim = pd.read_csv(os.path.join(OUT, "posthoc_decompose_sim.csv"))
res["decompose_sim"] = {k: float((sim[f"est_{k}"] - sim[f"true_{k}"]).mean()) for k in ["own", "sched", "noise"]}
res["decompose_sim"]["model_own"] = float((sim.est_model_own - sim.true_own).mean())
res["decompose_sim"]["n"] = int(len(sim))
st = pd.read_csv(os.path.join(OUT, "posthoc_strength_sim.csv"))
g = st.groupby(["setting", "variant"])[["ratio", "ratio_all_known"]].agg(["mean", "std", "count"])
res["strength_sim"] = {f"{a}|{b}": {c: float(g.loc[(a, b), c]["mean"]) for c in ["ratio", "ratio_all_known"]}
                       for a, b in g.index}
res["strength_sim"]["overall_z"] = float(st[st.variant == "z"].ratio.mean())
res["strength_sim"]["overall_event"] = float(st[st.variant == "event"].ratio.mean())
res["strength_sim"]["min_setting_z"] = float(st[st.variant == "z"].groupby("setting").ratio.mean().min())
res["strength_sim"]["max_setting_z"] = float(st[st.variant == "z"].groupby("setting").ratio.mean().max())
res["strength_sim"]["seasons"] = int((st.variant == "z").sum())
el = json.load(open(os.path.join(OUT, "posthoc_elims.json")))
eloK = json.load(open(os.path.join(OUT, "posthoc_eloK.json")))["K"]
for s in SEASONS:
    r = {}
    D = pd.read_parquet(os.path.join(OUT, f"posthoc_decompose_{s}.parquet"))
    for k in ["own", "sched", "noise", "model_own"]:
        r[f"dec_{k}"] = float(D[k].mean()); r[f"dec_{k}_ci"] = boot_mean(D[k])
    r["dec_events"] = int(len(D))
    H = pd.read_parquet(os.path.join(OUT, f"posthoc_splithalf_{s}.parquet"))
    r["sh_win"] = float(H.half_win.median()); r["sh_official"] = float(H.half_official.median())
    r["sh_ropr"] = float(H.half_ropr.median()); r["sh_events"] = int(len(H))
    r["sh_ropr_better_official"] = float((H.half_ropr > H.half_official).mean())
    r["sh_top8_official"] = float(H.top8_official.mean()); r["sh_top8_ropr"] = float(H.top8_ropr.mean())
    r["elims"] = el[s]
    gm = os.path.join(OUT, f"event_grade_mix_{s}.csv")
    if os.path.exists(gm):
        import sys; sys.path.insert(0, os.path.dirname(__file__))
        from posthoc_strength import ratio
        G = pd.read_csv(gm, index_col=0)
        single = set(G[(G.ms <= 0.1) | (G.ms >= 0.9)].index)
        PT = pd.read_parquet(os.path.join(OUT, f"perteam_{s}.parquet"))
        PT = PT[PT.has_own & (PT.own_count >= 6)]
        r["grade_single_events"] = int(PT[PT.ed.isin(single)].ed.nunique())
        r["grade_single_ratio"] = float(ratio(PT[PT.ed.isin(single)])[0])
        r["grade_single_own"] = float(D[D.ed.isin(single)].own.mean())
        r["grade_single_sched"] = float(D[D.ed.isin(single)].sched.mean())
    p = os.path.join(OUT, f"posthoc_strength_{s}.json")
    if os.path.exists(p):
        r["strength"] = json.load(open(p))
    res[s] = r
res["eloK"] = eloK
dc = os.path.join(OUT, "datacount.json")
if os.path.exists(dc):
    res["datacount"] = json.load(open(dc))
json.dump(res, open(os.path.join(OUT, "posthoc_summary.json"), "w"), indent=1)
for s in SEASONS:
    r = res[s]
    print(s, {k: round(r[k], 3) for k in ["dec_own", "dec_sched", "dec_noise", "sh_win", "sh_official", "sh_ropr"]},
          {v: round(x["ratio"], 3) for v, x in r.get("strength", {}).items()})
print(res["decompose_sim"], {k: v for k, v in res["strength_sim"].items() if "|" not in k})
