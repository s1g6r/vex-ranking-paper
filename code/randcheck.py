"""Are VEX qualification partners random with respect to strength? For each event, compare the observed
within-event correlation between a team's season rating and its partners' mean rating against the same
correlation after randomly relabelling teams on the real schedule (which keeps the small negative
correlation that sampling partners without replacement creates on its own).
Usage: python randcheck.py SEASON"""
import os, sys
import numpy as np, pandas as pd
from real import load, quals

OUT = os.path.join(os.path.dirname(__file__), "..", "out")


def corr_for(qe, rating):
    teams = sorted(set(qe[["red1", "red2", "blue1", "blue2"]].values.ravel()))
    part = {t: [] for t in teams}
    for r1, r2, b1, b2 in qe[["red1", "red2", "blue1", "blue2"]].itertuples(index=False):
        part[r1].append(rating[r2]); part[r2].append(rating[r1]); part[b1].append(rating[b2]); part[b2].append(rating[b1])
    own = np.array([rating[t] for t in teams]); pm = np.array([np.mean(part[t]) for t in teams])
    return np.corrcoef(own, pm)[0, 1]


def main(season, perms=50, seed=0):
    M, R = load(season); q = quals(M)
    S = pd.read_parquet(os.path.join(OUT, f"season_ratings_{season}.parquet")).set_index("team").rating
    rng = np.random.default_rng(seed); rows = []
    for ed, qe in q.groupby("ed"):
        teams = sorted(set(qe[["red1", "red2", "blue1", "blue2"]].values.ravel()))
        if len(teams) < 24:
            continue
        rating = {t: S.get(t, 0.0) for t in teams}
        obs = corr_for(qe, rating)
        vals = np.array([rating[t] for t in teams]); null = []
        for _ in range(perms):
            sh = dict(zip(teams, rng.permutation(vals)))
            null.append(corr_for(qe, sh))
        rows.append(dict(ed=ed, obs=obs, null_mean=np.mean(null), null_sd=np.std(null)))
    D = pd.DataFrame(rows)
    z = (D.obs - D.null_mean).sum() / np.sqrt((D.null_sd ** 2).sum())
    print(season, "events", len(D), "mean observed", D.obs.mean().round(4), "mean under random schedule",
          D.null_mean.mean().round(4), "pooled z", round(z, 2))
    D.to_csv(os.path.join(OUT, f"randcheck_{season}.csv"), index=False)


if __name__ == "__main__":
    main(int(sys.argv[1]))
