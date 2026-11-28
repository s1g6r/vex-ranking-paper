"""Shared helpers: load cached API data, build match tables, and rating estimators."""
import glob, json, os
import numpy as np
import pandas as pd

RAW = os.path.join(os.path.dirname(__file__), "..", "data", "raw")
QUAL = 2
ELIM_ROUNDS = {3, 4, 5, 6, 7}  # QF, SF, F, R16, R32 (VEX API round codes)


def load_events(season):
    with open(os.path.join(RAW, f"events_{season}.json")) as f:
        return json.load(f)


def load_json(path):
    if not os.path.exists(path):
        return None
    with open(path) as f:
        return json.load(f)


def match_rows(matches):
    """Flatten API matches into one row per match with red/blue team lists and scores."""
    rows = []
    for m in matches or []:
        al = {a["color"]: a for a in m["alliances"]}
        if "red" not in al or "blue" not in al:
            continue
        red = [t["team"]["name"] for t in al["red"]["teams"] if not t.get("sitting")]
        blue = [t["team"]["name"] for t in al["blue"]["teams"] if not t.get("sitting")]
        rows.append(dict(round=m["round"], instance=m["instance"], matchnum=m["matchnum"],
                         scheduled=m.get("scheduled"), started=m.get("started"),
                         red=red, blue=blue, rs=al["red"]["score"], bs=al["blue"]["score"],
                         scored=m.get("scored")))
    return pd.DataFrame(rows)


def clean_quals(df):
    """Qualification matches that were actually played (2v2, not a 0-0 no-show placeholder)."""
    if df.empty:
        return df
    q = df[(df["round"] == QUAL)].copy()
    q = q[q.red.map(len).eq(2) & q.blue.map(len).eq(2)]
    q = q[~((q.rs == 0) & (q.bs == 0))]
    return q.sort_values(["matchnum"]).reset_index(drop=True)


def design(q, teams):
    """Alliance-level design matrix: one row per alliance appearance."""
    idx = {t: i for i, t in enumerate(teams)}
    n = len(q) * 2
    X = np.zeros((n, len(teams)))
    y = np.zeros(n)
    opp = np.zeros(n)
    r = 0
    for _, m in q.iterrows():
        for mine, other, s, os_ in ((m.red, m.blue, m.rs, m.bs), (m.blue, m.red, m.bs, m.rs)):
            for t in mine:
                X[r, idx[t]] = 1
            y[r] = s
            opp[r] = os_
            r += 1
    return X, y, opp


def opr(X, y, lam=0.0):
    """Least-squares (lam=0) or ridge OPR, shrunk toward the event mean contribution."""
    k = X.shape[1]
    mu = y.mean() / 2.0
    A = X.T @ X + lam * np.eye(k)
    b = X.T @ (y - X @ np.full(k, mu))
    return mu + np.linalg.lstsq(A, b, rcond=None)[0]


def ccwm(X, y, opp, lam=0.0):
    k = X.shape[1]
    A = X.T @ X + lam * np.eye(k)
    return np.linalg.lstsq(A, X.T @ (y - opp), rcond=None)[0]


def spearman(a, b):
    return pd.Series(a).rank().corr(pd.Series(b).rank())
