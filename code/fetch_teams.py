"""Post-hoc helper: cache every V5RC team's grade (Middle School / High School) from the VEX Events API,
so the data appendix can report how many events mix grades and the main checks can be re-run on
single-grade events. Grade is the team's listed grade at download time.
Usage: python fetch_teams.py  -> data/raw/teams_p{page}.json, out/team_grades.csv
"""
import os, json, time, glob
import requests
import pandas as pd

HERE = os.path.dirname(__file__)
RAW = os.path.join(HERE, "..", "data", "raw")
OUT = os.path.join(HERE, "..", "out")
TOKEN = open(os.path.join(HERE, "..", ".token")).read().strip()
GAP = float(os.environ.get("GAP", "2.0"))


def get(page):
    path = os.path.join(RAW, f"teams_p{page}.json")
    if os.path.exists(path):
        return json.load(open(path))
    while True:
        r = requests.get("https://events.vex.com/api/v2/teams", params={"program[]": 1, "per_page": 250, "page": page},
                         headers={"Authorization": "Bearer " + TOKEN}, timeout=120)
        if r.status_code == 429:
            time.sleep(30); continue
        r.raise_for_status()
        j = r.json()
        json.dump(j, open(path, "w"))
        time.sleep(GAP)
        return j


first = get(1)
for p in range(2, first["meta"]["last_page"] + 1):
    get(p)
rows = []
for f in glob.glob(os.path.join(RAW, "teams_p*.json")):
    for t in json.load(open(f))["data"]:
        rows.append(dict(id=t["id"], number=t["number"], grade=t.get("grade")))
D = pd.DataFrame(rows).drop_duplicates("id")
D.to_csv(os.path.join(OUT, "team_grades.csv"), index=False)
print(len(D), D.grade.value_counts().to_dict(), "duplicate numbers", D.number.duplicated().sum())
