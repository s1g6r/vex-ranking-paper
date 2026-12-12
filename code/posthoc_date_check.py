"""Post-hoc (fourth review): count events with a missing start or end date in each season's raw event list.
The strict-timing checks (posthoc_timing.py, posthoc_elims2.py, posthoc_strength.py past_strict) used to fall
back to the start date when an end date was missing; they no longer do. This records that no event in the
five seasons lacks either date, so the fallback was never used and the reported results are unaffected.
Usage: python posthoc_date_check.py SEASON... -> out/posthoc_date_check.json
"""
import os, sys, json
sys.path.insert(0, os.path.dirname(__file__))
from vexlib import load_events

res = {}
for s in [int(x) for x in sys.argv[1:]]:
    E = load_events(s)
    res[str(s)] = dict(events=len(E), missing_end=sum(not e.get("end") for e in E),
                       missing_start=sum(not e.get("start") for e in E),
                       end_before_start=sum(bool(e.get("end") and e.get("start") and e["end"][:10] < e["start"][:10]) for e in E))
    print(s, res[str(s)])
json.dump(res, open(os.path.join(os.path.dirname(__file__), "..", "out", "posthoc_date_check.json"), "w"), indent=1)
