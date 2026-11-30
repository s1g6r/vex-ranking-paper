"""Post-hoc (outside review): E2 restricted to team-events whose published win/loss/tie record equals the
record rebuilt from match scores, so outcome and partner/opponent exposure cover the same matches.
Usage: python posthoc_aligned.py -> out/posthoc_aligned.json"""
import os, json
import numpy as np, pandas as pd
from posthoc_strength import ratio, boot_ratio
OUT = os.path.join(os.path.dirname(__file__), "..", "out")
res = {}
for s in [197, 190, 181, 173, 154]:
    M = pd.read_parquet(os.path.join(OUT, f"matches_{s}.parquet")); M["ed"] = M.event.astype(str) + "_" + M["div"].astype(str)
    R = pd.read_parquet(os.path.join(OUT, f"rankings_{s}.parquet")); R["ed"] = R.event.astype(str) + "_" + R["div"].astype(str)
    q = M[(M["round"] == 2) & ~((M.rs == 0) & (M.bs == 0))]
    rows = []
    for side, own, opp in (("red", "rs", "bs"), ("blue", "bs", "rs")):
        for pos in (1, 2):
            t = q[["ed", f"{side}{pos}", own, opp]].copy(); t.columns = ["ed", "team", "own", "opp"]; rows.append(t)
    A = pd.concat(rows)
    G = A.assign(w=(A.own > A.opp).astype(int), l=(A.own < A.opp).astype(int), t=(A.own == A.opp).astype(int)) \
         .groupby(["ed", "team"])[["w", "l", "t"]].sum().reset_index()
    J = R.merge(G, on=["ed", "team"])
    ok = set(map(tuple, J[(J.wins == J.w) & (J.losses == J.l) & (J.ties == J.t)][["ed", "team"]].values))
    P = pd.read_parquet(os.path.join(OUT, f"perteam_{s}.parquet"))
    P = P[P.has_own & (P.own_count >= 6)]
    keep = P[[ (e, t) in ok for e, t in zip(P.ed, P.team)]]
    res[str(s)] = dict(ratio=float(ratio(keep)[0]), ci=boot_ratio(keep, B=200), n=int(len(keep)), share=float(len(keep) / len(P)))
    print(s, res[str(s)], flush=True)
json.dump(res, open(os.path.join(OUT, "posthoc_aligned.json"), "w"), indent=1)
