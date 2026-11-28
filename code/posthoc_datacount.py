"""Data appendix: what each cleaning step removes, per season, and how many events mix grades.
Reads the cached API files directly so every count starts from the raw download.
Usage: python posthoc_datacount.py SEASON [SEASON ...] -> out/datacount.json
"""
import os, sys, json
import numpy as np, pandas as pd

sys.path.insert(0, os.path.dirname(__file__))
from vexlib import RAW, load_events, load_json
from real import BIG

OUT = os.path.join(os.path.dirname(__file__), "..", "out")


def count(season):
    evs = load_events(season)
    c = dict(events_listed=len(evs), divisions=0, divisions_with_matches=0, matches_raw=0, quals_raw=0,
             quals_not_2v2=0, quals_zero_zero=0, quals_kept=0, quals_ties=0, elims_raw=0, elims_kept=0)
    events_with = set()
    for ev in evs:
        for div in ev.get("divisions") or []:
            c["divisions"] += 1
            m = load_json(os.path.join(RAW, f"m_{ev['id']}_{div['id']}.json"))
            if not m:
                continue
            c["divisions_with_matches"] += 1
            events_with.add(ev["id"])
            for x in m:
                c["matches_raw"] += 1
                al = {a["color"]: a for a in x["alliances"]}
                ok2 = "red" in al and "blue" in al and all(
                    len([t for t in al[k]["teams"] if not t.get("sitting")]) == 2 for k in ("red", "blue"))
                if x["round"] == 2:
                    c["quals_raw"] += 1
                    if not ok2:
                        c["quals_not_2v2"] += 1; continue
                    rs, bs = al["red"]["score"], al["blue"]["score"]
                    if rs == 0 and bs == 0:
                        c["quals_zero_zero"] += 1; continue
                    c["quals_kept"] += 1
                    c["quals_ties"] += int(rs == bs)
                elif x["round"] in (3, 4, 5, 6, 7):
                    c["elims_raw"] += 1
                    if ok2:
                        rs, bs = al["red"]["score"], al["blue"]["score"]
                        c["elims_kept"] += int(not (rs == 0 and bs == 0))
    c["events_with_matches"] = len(events_with)
    # analysis sets, from the processed tables
    M = pd.read_parquet(os.path.join(OUT, f"matches_{season}.parquet"))
    R = pd.read_parquet(os.path.join(OUT, f"rankings_{season}.parquet"))
    M["ed"] = M.event.astype(str) + "_" + M["div"].astype(str)
    R["ed"] = R.event.astype(str) + "_" + R["div"].astype(str)
    q = M[(M["round"] == 2) & ~((M.rs == 0) & (M.bs == 0))]
    teams = pd.unique(q[["red1", "red2", "blue1", "blue2"]].values.ravel())
    c["teams"] = int(len(teams))
    P = pd.read_parquet(os.path.join(OUT, f"perteam_{season}.parquet"))
    c["e2_events"] = int(P.ed.nunique()); c["e2_team_rows"] = int(len(P))
    c["e2_team_rows_used"] = int((P.has_own & (P.own_count >= 6)).sum())
    # grade mixing (team grade as listed at download time)
    gpath = os.path.join(OUT, "team_grades.csv")
    if os.path.exists(gpath):
        G = pd.read_csv(gpath)
        g = G.drop_duplicates("number").set_index("number").grade
        tg = pd.Series(teams).map(g)
        c["teams_grade_known"] = float(tg.notna().mean())
        c["teams_ms_share"] = float((tg == "Middle School").mean())
        per = {}
        for ed, qe in q.groupby("ed"):
            ts = pd.unique(qe[["red1", "red2", "blue1", "blue2"]].values.ravel())
            gg = pd.Series(ts).map(g).dropna()
            if len(gg) >= 0.8 * len(ts) and len(ts) >= 12:
                per[ed] = dict(ms=float((gg == "Middle School").mean()))
        E = pd.DataFrame(per).T
        e2 = E[E.index.isin(P.ed.unique())]
        c["e2_events_grade_checked"] = int(len(e2))
        c["e2_events_mixed"] = float(((e2.ms > 0.1) & (e2.ms < 0.9)).mean())
        c["e2_events_ms_majority"] = float((e2.ms >= 0.5).mean())
        E.to_csv(os.path.join(OUT, f"event_grade_mix_{season}.csv"))
    return c


if __name__ == "__main__":
    path = os.path.join(OUT, "datacount.json")
    res = json.load(open(path)) if os.path.exists(path) else {}
    for s in sys.argv[1:]:
        res[s] = count(int(s))
        print(s, res[s], flush=True)
    json.dump(res, open(path, "w"), indent=1)
