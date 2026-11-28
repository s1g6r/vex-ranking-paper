"""Sensitivity: add a defence component (opponents lower your score) correlated with offence."""
import os
import numpy as np, pandas as pd
from sim import run_event
from sim_grid import summarize
OUT = os.path.join(os.path.dirname(__file__), "..", "out")
rng = np.random.default_rng(99); rows = []
for snr in [0.7, 1.1]:
    for dr in [0.0, 0.3, 0.6]:
        res = [run_event(32, 8, snr, -1.8, 0.8, rng, def_ratio=dr) for _ in range(300)]
        rows += summarize(res, snr=snr, m=8, n=32, def_ratio=dr)
        print(snr, dr, flush=True)
D = pd.DataFrame(rows); D.to_csv(os.path.join(OUT, "sim_defence.csv"), index=False)
print((D.pivot_table(index=["snr", "def_ratio"], columns="ranker", values="topk") * 8).round(2).to_string())
