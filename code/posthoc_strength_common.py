"""Post-hoc (second outside review): separate the three things that change between the frozen E2 fit and
the strength sensitivity fits in posthoc_strength.py.

The sensitivity fits differ from frozen E2 in (a) the strength estimator, (b) which teams are eligible
(a team needs six alliance appearances in the source events, and fewer teams qualify when only earlier
events count) and (c) the outcome: they rebuild win rate from every retained qualification appearance,
while frozen E2 uses the published W/L/T record. Here, on the sampled events:
  1. outcome only: original strength, the same team rows, published vs rebuilt win rate
  2. estimator only: rows eligible under BOTH the original and the strictly-earlier measure, the same
     rebuilt outcome, original vs strictly-earlier strength
Usage: python posthoc_strength_common.py SEASON... -> out/posthoc_strength_common.json
"""
import os, sys, json
import numpy as np, pandas as pd

sys.path.insert(0, os.path.dirname(__file__))
from posthoc_strength import ratio, boot_ratio

OUT = os.path.join(os.path.dirname(__file__), "..", "out")

if __name__ == "__main__":
    res = {}
    for s in [int(x) for x in sys.argv[1:]]:
        Z = pd.read_parquet(os.path.join(OUT, f"posthoc_strength_{s}_z.parquet"))
        P = pd.read_parquet(os.path.join(OUT, f"posthoc_strength_{s}_past_strict.parquet"))
        F = pd.read_parquet(os.path.join(OUT, f"perteam_{s}.parquet"))[["ed", "team", "win_rate"]].rename(columns={"win_rate": "wr_pub"})
        r = {}
        # 1. outcome only
        z = Z[Z.has_own].merge(F, on=["ed", "team"], how="inner")
        r["outcome_rows"] = int(len(z)); r["outcome_events"] = int(z.ed.nunique())
        r["z_rebuilt"] = float(ratio(z)[0]); r["z_published"] = float(ratio(z.assign(win_rate=z.wr_pub))[0])
        # 2. estimator only
        k = ["ed", "team"]
        both = Z[Z.has_own].merge(P[P.has_own][k], on=k, how="inner")
        zp = P[P.has_own].merge(Z[Z.has_own][k], on=k, how="inner")
        assert len(both) == len(zp)
        both = both.sort_values(k).reset_index(drop=True); zp = zp.sort_values(k).reset_index(drop=True)
        assert np.allclose(both.win_rate.values, zp.win_rate.values)
        r["common_rows"] = int(len(both)); r["common_events"] = int(both.ed.nunique())
        r["common_z"] = float(ratio(both)[0]); r["common_strict"] = float(ratio(zp)[0])
        r["common_z_ci"] = boot_ratio(both); r["common_strict_ci"] = boot_ratio(zp)
        res[str(s)] = r
        print(s, {a: (round(b, 3) if isinstance(b, float) else b) for a, b in r.items()}, flush=True)
    json.dump(res, open(os.path.join(OUT, "posthoc_strength_common.json"), "w"), indent=1)
