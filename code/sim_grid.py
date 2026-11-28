"""Run the simulation over a grid of noise levels, matches per team and event sizes.
Also runs the two interventions: balanced partner schedule, and no AWP.
Writes out/sim_grid.csv and out/sim_interventions.csv"""
import itertools, os, sys
import numpy as np
import pandas as pd
from sim import run_event

OUT = os.path.join(os.path.dirname(__file__), "..", "out")
REPS = int(os.environ.get("REPS", "300"))
ALPHA, BETA = -1.8, 0.8


def summarize(res, **keys):
    rows = []
    for ranker in ["official", "opr", "ridge_opr", "avg_margin", "ridge_ccwm", "wp_then_opr"]:
        d = dict(keys, ranker=ranker)
        for mname in res[0][ranker]:
            vals = np.array([r[ranker][mname] for r in res], float)
            d[mname] = vals.mean()
            d[mname + "_se"] = vals.std(ddof=1) / np.sqrt(len(vals))
        rows.append(d)
    L = pd.DataFrame([r["luck"] for r in res]).mean().to_dict()
    for r in rows:
        r.update({"luck_" + k: v for k, v in L.items()})
    return rows


def grid():
    rows = []
    rng = np.random.default_rng(42)
    for snr, m, n in itertools.product([0.3, 0.4, 0.55, 0.7, 0.9, 1.2], [5, 6, 8, 10, 12, 15], [16, 24, 32, 48, 64]):
        res = [run_event(n, m, snr, ALPHA, BETA, rng) for _ in range(REPS)]
        rows += summarize(res, snr=snr, m=m, n=n)
        print(snr, m, n, flush=True)
    pd.DataFrame(rows).to_csv(os.path.join(OUT, "sim_grid.csv"), index=False)


def interventions():
    rows = []
    rng = np.random.default_rng(7)
    for snr in [0.4, 0.55, 0.7]:
        for m in [6, 8, 10]:
            n = 32
            base = [run_event(n, m, snr, ALPHA, BETA, rng) for _ in range(REPS)]
            rows += summarize(base, snr=snr, m=m, n=n, variant="baseline")
            noawp = [run_event(n, m, snr, -8.0, 0.0, rng) for _ in range(REPS)]
            rows += summarize(noawp, snr=snr, m=m, n=n, variant="no_awp")
            strong_awp = [run_event(n, m, snr, -0.3, 0.8, rng) for _ in range(REPS)]
            rows += summarize(strong_awp, snr=snr, m=m, n=n, variant="common_awp")
            skew = [run_event(n, m, snr, ALPHA, BETA, rng, skew=True) for _ in range(REPS)]
            rows += summarize(skew, snr=snr, m=m, n=n, variant="skewed_strength")
            for pn in [0.5, 1.0]:
                # prior noise in units of strength sd
                bal = [run_event(n, m, snr, ALPHA, BETA, rng, balance=True, prior_noise=pn * snr) for _ in range(REPS)]
                rows += summarize(bal, snr=snr, m=m, n=n, variant=f"balanced_prior{pn}")
            print("intv", snr, m, flush=True)
    pd.DataFrame(rows).to_csv(os.path.join(OUT, "sim_interventions.csv"), index=False)


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "both"
    if which in ("grid", "both"):
        grid()
    if which in ("intv", "both"):
        interventions()
