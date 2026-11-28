"""Post-hoc (added after the plan was frozen, not a confirmatory test).

A fairer version of the E7 split-half check. E7 compared raw win rate, which has many ties after three or
four matches, with ridge OPR, which almost never ties. Here each half is turned into an official-style
order instead: average win points (2 per win, 1 per tie), then average SP (the losing alliance's score,
as in the official tiebreak), then high score. Autonomous Win Points and the autonomous bonus are not in
the match records, so they cannot be rebuilt per half; this is the closest order the data allow.
Same events and same odd/even split as E7.
Usage: python posthoc_splithalf.py SEASON [SEASON ...]
"""
import os, sys
import numpy as np, pandas as pd

sys.path.insert(0, os.path.dirname(__file__))
from real import load, quals, in_event_ratings

OUT = os.path.join(os.path.dirname(__file__), "..", "out")


def half_measures(h, teams):
    wp = {t: [] for t in teams}; sp = {t: [] for t in teams}; hi = {t: -1 for t in teams}
    for m in h.itertuples(index=False):
        lose = min(m.rs, m.bs)
        for mine, s, o_ in (((m.red1, m.red2), m.rs, m.bs), ((m.blue1, m.blue2), m.bs, m.rs)):
            for t in mine:
                wp[t].append(2.0 if s > o_ else 1.0 if s == o_ else 0.0)
                sp[t].append(lose)
                hi[t] = max(hi[t], s)
    ok = [t for t in teams if len(wp[t]) >= 2]
    d = pd.DataFrame({"wp": {t: np.mean(wp[t]) for t in ok}, "sp": {t: np.mean(sp[t]) for t in ok},
                      "hi": {t: hi[t] for t in ok}})
    # official-style order: position 1 = best, no ties
    d = d.sort_values(["wp", "sp", "hi"], ascending=False)
    d["official"] = -np.arange(1, len(d) + 1, dtype=float)
    d["win"] = d.wp / 2
    ier, _ = in_event_ratings(h, sorted(set(h[["red1", "red2", "blue1", "blue2"]].values.ravel())))
    d["ropr"] = ier.set_index("team").ropr.reindex(d.index)
    return d


def run(season):
    M, R = load(season)
    q = quals(M)
    rows = []
    for ed, qe in q.groupby("ed"):
        qe = qe.sort_values("matchnum").reset_index(drop=True)
        teams = sorted(set(qe[["red1", "red2", "blue1", "blue2"]].values.ravel()))
        if len(teams) < 24 or len(qe) < 40:
            continue
        A = half_measures(qe.iloc[0::2], teams); B = half_measures(qe.iloc[1::2], teams)
        J = A.join(B, lsuffix="_a", rsuffix="_b", how="inner").dropna()
        if len(J) < 20:
            continue
        r = {k: J[[f"{k}_a", f"{k}_b"]].corr(method="spearman").iloc[0, 1] for k in ["win", "official", "ropr"]}
        # top-8 reproducibility: share of one half's top 8 that is also in the other half's top 8
        t8 = {k: len(set(J.nlargest(8, f"{k}_a").index) & set(J.nlargest(8, f"{k}_b").index)) / 8 for k in ["official", "ropr"]}
        rows.append(dict(season=season, ed=ed, teams=len(teams), half_win=r["win"], half_official=r["official"],
                         half_ropr=r["ropr"], top8_official=t8["official"], top8_ropr=t8["ropr"]))
    D = pd.DataFrame(rows)
    D.to_parquet(os.path.join(OUT, f"posthoc_splithalf_{season}.parquet"))
    sb = lambda x: 2 * x / (1 + x)
    med = D[["half_win", "half_official", "half_ropr", "top8_official", "top8_ropr"]].median()
    print(season, len(D), "events; medians", med.round(3).to_dict(), "SB official", round(sb(med.half_official), 3),
          "SB ropr", round(sb(med.half_ropr), 3), "share events ropr>official", round((D.half_ropr > D.half_official).mean(), 3), flush=True)


if __name__ == "__main__":
    for s in sys.argv[1:]:
        run(int(s))
