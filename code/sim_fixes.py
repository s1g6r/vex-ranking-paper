"""Fixes, simulated at the two calibration points for noise (0.7 = direct estimate, 1.3 = matched to the
observed rank/OPR agreement). 32 teams. Every variant tried is written out, including ones that hurt."""
import os
import numpy as np, pandas as pd
from sim import run_event, run_event_swiss
OUT = os.path.join(os.path.dirname(__file__), "..", "out")
rng = np.random.default_rng(2027); R = 400; rows = []
for snr in [0.7, 1.3]:
    for m in [6, 8, 10, 12]:
        base = [run_event(32, m, snr, -1.8, 0.8, rng) for _ in range(R)]
        for rk in ["official", "wp_then_opr", "ridge_ccwm", "ridge_opr"]:
            rows.append(dict(snr=snr, m=m, variant="random schedule", ranker=rk,
                             top8=8 * np.mean([r[rk]["topk"] for r in base]),
                             best_missed=1 - np.mean([r[rk]["best_in_topk"] for r in base])))
        bal = [run_event(32, m, snr, -1.8, 0.8, rng, balance=True, prior_noise=0.5 * snr) for _ in range(R)]
        rows.append(dict(snr=snr, m=m, variant="strong partnered with weak", ranker="official",
                         top8=8 * np.mean([r["official"]["topk"] for r in bal]),
                         best_missed=1 - np.mean([r["official"]["best_in_topk"] for r in bal])))
        for mode in ["split", "mix"]:
            sw = [run_event_swiss(32, m, snr, -1.8, 0.8, rng, mode=mode) for _ in range(R)]
            rows.append(dict(snr=snr, m=m, variant=f"swiss second half ({mode})", ranker="official",
                             top8=8 * np.mean([r["official"]["topk"] for r in sw]),
                             best_missed=1 - np.mean([r["official"]["best_in_topk"] for r in sw])))
        print(snr, m, flush=True)
D = pd.DataFrame(rows); D.to_csv(os.path.join(OUT, "sim_fixes.csv"), index=False)
print(D.pivot_table(index=["snr", "variant", "ranker"], columns="m", values="top8").round(2).to_string())
