"""Flatten cached API data into two tables per season:
out/matches_<season>.parquet  one row per match (quals + elims) with event metadata
out/rankings_<season>.parquet official qualification rankings
Usage: python build_dataset.py SEASON [SEASON ...]
"""
import os, sys
import pandas as pd
from vexlib import *

OUT = os.path.join(os.path.dirname(__file__), "..", "out")


def build(season):
    mrows, rrows = [], []
    for ev in load_events(season):
        for div in ev.get("divisions") or []:
            key = f"{ev['id']}_{div['id']}"
            m = load_json(os.path.join(RAW, f"m_{key}.json"))
            rk = load_json(os.path.join(RAW, f"r_{key}.json"))
            if m:
                df = match_rows(m)
                if not df.empty:
                    df = df[df.red.map(len).eq(2) & df.blue.map(len).eq(2)]
                    for c in ["red1", "red2"]:
                        df[c] = df.red.str[0 if c.endswith("1") else 1]
                    for c in ["blue1", "blue2"]:
                        df[c] = df.blue.str[0 if c.endswith("1") else 1]
                    df = df.drop(columns=["red", "blue"])
                    df["event"], df["div"], df["season"] = ev["id"], div["id"], season
                    df["level"], df["start"] = ev["level"], ev["start"]
                    df["event_name"] = ev["name"]
                    df["region"] = (ev.get("location") or {}).get("region")
                    df["country"] = (ev.get("location") or {}).get("country")
                    mrows.append(df)
            if rk:
                for x in rk:
                    rrows.append(dict(event=ev["id"], div=div["id"], season=season, team=x["team"]["name"],
                                      rank=x["rank"], wins=x["wins"], losses=x["losses"], ties=x["ties"],
                                      wp=x["wp"], ap=x["ap"], sp=x["sp"], high_score=x["high_score"],
                                      average_points=x["average_points"], total_points=x["total_points"]))
    M = pd.concat(mrows, ignore_index=True) if mrows else pd.DataFrame()
    R = pd.DataFrame(rrows)
    M.to_parquet(os.path.join(OUT, f"matches_{season}.parquet"))
    R.to_parquet(os.path.join(OUT, f"rankings_{season}.parquet"))
    print(season, "matches", len(M), "quals", (M["round"] == 2).sum(), "events", M.event.nunique(),
          "rank rows", len(R), flush=True)


if __name__ == "__main__":
    for s in sys.argv[1:]:
        build(int(s))
