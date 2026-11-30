"""Post-hoc: summarize the event-matched simulations (posthoc_sim.py twin SEASON -> out/posthoc_twin_<s>.csv)
into out/posthoc_twin_summary.json, which paper/make_numbers.py reads.

Same rule as the frozen analyze.py block for twin_matched:
  direct SNR  = median of the per-event SNR estimates in calib_<s>.csv (events with 16+ teams)
  matched SNR = the SNR at which the simulated mean agreement (Spearman, official order vs ridge OPR)
                equals the observed mean agreement, by linear interpolation over the SNR grid
Then top-8 counts (x8) and the best-team-missed share are interpolated at each SNR.
Unlike the first version of this summary, a target SNR outside the simulated grid is an error, not
silently clipped to the grid edge.
Usage: python posthoc_twin_summary.py [SEASON...]
"""
import os, sys, json
import numpy as np, pandas as pd

OUT = os.path.join(os.path.dirname(__file__), "..", "out")
SEASONS = [197, 190, 181, 173, 154]


def interp_strict(x, xs, ys, what):
    if not (xs.min() <= x <= xs.max()):
        raise ValueError(f"{what}: {x:.4f} outside simulated range [{xs.min()}, {xs.max()}]")
    return float(np.interp(x, xs, ys))


def summarize(s):
    T = pd.read_csv(os.path.join(OUT, f"posthoc_twin_{s}.csv"))
    ext = os.path.join(OUT, f"posthoc_twin_{s}_ext.csv")
    if os.path.exists(ext):
        T = pd.concat([T, pd.read_csv(ext)], ignore_index=True)
    T["diff"] = 8 * (T.ropr_est_topk - T.off_topk)
    g = T.groupby("snr").agg(agree_rho=("agree_rho", "mean"), off=("off_topk", "mean"), ropr=("ropr_est_topk", "mean"),
                             orc=("ropr_oracle_topk", "mean"), best=("off_best_in_top8", "mean"),
                             diff=("diff", "mean"), diff_se=("diff", lambda v: v.std(ddof=1) / np.sqrt(len(v))),
                             awp_rate=("awp_rate", "mean") if "awp_rate" in T else ("agree_rho", "size"))
    C0 = pd.read_csv(os.path.join(OUT, f"calib_{s}.csv")); C0 = C0[C0.teams >= 16]
    obs = float(C0.agree_rho.mean()); d = float(C0.snr.median())
    a = g.agree_rho.values; order = np.argsort(a)
    at = lambda col, x, what: interp_strict(x, g.index.values, g[col].values, what)
    r = dict(snr_direct=d, obs_agree_rho=obs, sim_agree_max=float(a.max()), sim_agree_max_snr=float(g.index.values[a.argmax()]),
             off_d=8 * at("off", d, f"{s} direct"), ropr_d=8 * at("ropr", d, f"{s} direct"),
             orc_d=8 * at("orc", d, f"{s} direct"), best_missed_d=1 - at("best", d, f"{s} direct"),
             diff_se=float(g.diff_se.max()), grid=g.round(4).reset_index().to_dict("records"))
    if a.min() <= obs <= a.max():
        m = interp_strict(obs, a[order], g.index.values[order], f"{s} matched SNR (agreement)")
        r.update(snr_matched=m, off_m=8 * at("off", m, f"{s} matched"), ropr_m=8 * at("ropr", m, f"{s} matched"),
                 orc_m=8 * at("orc", m, f"{s} matched"), best_missed_m=1 - at("best", m, f"{s} matched"))
    else:
        # The observed agreement is outside what the model produces anywhere on the grid: the
        # agreement-matched scenario has no solution for this season. Recorded, not extrapolated.
        r.update(snr_matched=None, matched_unattainable=True)
    if "awp_rate" in T:
        r["sim_awp_rate"] = float(T.awp_rate.mean()); r["obs_awp_rate"] = float(C0.awp_mean.mean())
    return r


if __name__ == "__main__":
    seasons = [int(x) for x in sys.argv[1:]] or SEASONS
    out = {str(s): summarize(s) for s in seasons}
    json.dump(out, open(os.path.join(OUT, "posthoc_twin_summary.json"), "w"), indent=1)
    for s, r in out.items():
        print(s, {k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items() if k != "grid"})
