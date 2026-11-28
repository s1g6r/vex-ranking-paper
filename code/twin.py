"""Simulated twin of every real event-division: same number of teams, matches per team,
measured noise level and autonomous-win-point rate. Gives (1) how well the official ranking
would recover true strength at that event, and (2) a check of the simulator: the simulated
agreement between official rank and ridge OPR should match the agreement observed in real data.
Usage: python twin.py SEASON [SEASON ...]  -> out/twin_<season>.csv
"""
import os, sys
import numpy as np
import pandas as pd
from scipy.stats import norm
from sim import run_event

OUT = os.path.join(os.path.dirname(__file__), "..", "out")
REPS = int(os.environ.get("REPS", "60"))


def main(season):
    C = pd.read_csv(os.path.join(OUT, f"calib_{season}.csv"))
    rng = np.random.default_rng(season)
    rows = []
    for i, ev in C.iterrows():
        n = int(ev.teams)
        m = max(3, int(round(ev.mpt)))
        snr = float(np.clip(ev.snr, 0.15, 1.5))
        alpha = norm.ppf(np.clip(ev.awp_mean, 0.005, 0.95))
        res = [run_event(n, m, snr, alpha, 0.8, rng) for _ in range(REPS)]
        d = dict(event=ev.event, div=ev["div"], level=ev.level, teams=n, m=m, snr=snr,
                 obs_agree_rho=ev.agree_rho, obs_agree_top8=ev.agree_top8)
        for k in ["rho", "topk", "best_in_topk", "best_is_first", "best_rank"]:
            d["off_" + k] = np.mean([r["official"][k] for r in res])
            d["ropr_" + k] = np.mean([r["ridge_opr"][k] for r in res])
        d["sim_agree_rho"] = np.mean([r["agree"]["rho"] for r in res])
        d["sim_agree_top8"] = np.mean([r["agree"]["top8"] for r in res])
        rows.append(d)
        if i % 100 == 0:
            print(season, i, len(C), flush=True)
    pd.DataFrame(rows).to_csv(os.path.join(OUT, f"twin_{season}.csv"), index=False)


if __name__ == "__main__":
    for s in sys.argv[1:]:
        main(int(s))
