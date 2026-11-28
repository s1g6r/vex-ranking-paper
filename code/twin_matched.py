"""Indirect calibration of the simulator. Per-event SNR estimates are too noisy to drive event-level
twins, so instead: for a grid of common SNR values, simulate every real event (its own team count,
matches per team and AWP rate) and find the SNR whose simulated agreement between official rank and
ridge OPR matches the agreement observed in the real data. Report ranking accuracy at that SNR.
Usage: python twin_matched.py SEASON  -> out/twin_matched_<season>.csv
"""
import os, sys
import numpy as np
import pandas as pd
from scipy.stats import norm
from sim import run_event

OUT = os.path.join(os.path.dirname(__file__), "..", "out")
REPS = int(os.environ.get("REPS", "4"))
GRID = [0.5, 0.7, 0.9, 1.1, 1.4, 1.8]


def main(season):
    C = pd.read_csv(os.path.join(OUT, f"calib_{season}.csv"))
    C = C[C.teams >= 16].reset_index(drop=True)
    rng = np.random.default_rng(1000 + season)
    rows = []
    for snr in GRID:
        for _, ev in C.iterrows():
            n = int(ev.teams); m = max(3, int(round(ev.mpt)))
            alpha = norm.ppf(np.clip(ev.awp_mean, 0.005, 0.95))
            for _ in range(REPS):
                r = run_event(n, m, snr, alpha, 0.8, rng)
                rows.append(dict(snr=snr, event=ev.event, div=ev["div"], teams=n, m=m,
                                 agree_rho=r["agree"]["rho"], agree_top8=r["agree"]["top8"],
                                 off_topk=r["official"]["topk"], ropr_topk=r["ridge_opr"]["topk"],
                                 off_best_in_top8=r["official"]["best_in_topk"],
                                 ropr_best_in_top8=r["ridge_opr"]["best_in_topk"]))
        print(season, snr, flush=True)
    S = pd.DataFrame(rows)
    S.to_csv(os.path.join(OUT, f"twin_matched_{season}.csv"), index=False)
    agg = S.groupby("snr")[["agree_rho", "agree_top8", "off_topk", "ropr_topk", "off_best_in_top8"]].mean()
    print(agg.round(3))
    print("observed agree_rho", C.agree_rho.mean().round(3), "observed agree_top8", C.agree_top8.mean().round(3))


if __name__ == "__main__":
    main(int(sys.argv[1]))
