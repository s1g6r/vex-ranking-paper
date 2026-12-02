"""Post-hoc (third outside review): check the name-based league screen against event duration.
The API's event_type field is empty for every event in all five seasons, so there is no league flag to
verify against. As a proxy, an event spanning more than 7 days (end - start) is treated as league-like.
Reports the overlap with the name screen and the frozen partner/own ratio with targets removed under
the name screen, the duration screen, and either.
Usage: python posthoc_league_check.py SEASON... -> out/posthoc_league_check.json
"""
import os, sys, json, datetime as dt
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from posthoc_e2_parent import prep, unit_stats

BASE = os.path.join(os.path.dirname(__file__), "..")
d = lambda s: dt.date.fromisoformat(s[:10])


def ratio(df):
    _, XX, Xy = unit_stats(df, "ed"); b = np.linalg.solve(XX.sum(0), Xy.sum(0)); return float(b[1] / b[0])


res = {}
for s in [int(x) for x in sys.argv[1:]]:
    E = json.load(open(os.path.join(BASE, "data", "raw", f"events_{s}.json")))
    name = {str(e["id"]) for e in E if "league" in e["name"].lower()}
    long = {str(e["id"]) for e in E if e.get("start") and e.get("end") and (d(e["end"]) - d(e["start"])).days > 7}
    P = prep(s); ev = P.ed.astype(str).str.split("_").str[0]
    r = dict(event_type_nonempty=sum(e.get("event_type") is not None for e in E), name=len(name), long=len(long),
             both=len(name & long), name_only=len(name - long), long_only=len(long - name),
             target_eds_name=int(P[ev.isin(name)].ed.nunique()), target_eds_long=int(P[ev.isin(long)].ed.nunique()),
             target_eds_either=int(P[ev.isin(name | long)].ed.nunique()),
             ratio_all=ratio(P), ratio_no_name=ratio(P[~ev.isin(name)]), ratio_no_long=ratio(P[~ev.isin(long)]),
             ratio_no_either=ratio(P[~ev.isin(name | long)]))
    res[str(s)] = r; print(s, {k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items()})
json.dump(res, open(os.path.join(BASE, "out", "posthoc_league_check.json"), "w"), indent=1)
