"""Post-hoc (third outside review): does the frozen partner analysis (E2) interval change when the
bootstrap resamples parent events, keeping all divisions of an event together, instead of
event-divisions?

Same eligible rows, same outcome, same within-event-division demeaning and the same regression as the
frozen analyze.luck. The frozen bootstrap (analyze.boot_ci) concatenates resampled event-divisions
without re-demeaning, so each replicate's coefficients depend only on the summed X'X and X'y of the
drawn units; computing those sums directly gives the same replicates in a fraction of the time. The
event-division version below is checked against the frozen interval in summary.json (same seed, same
reps), then the same procedure is run with parent events as the resampling unit.
Repeated teams across events remain a separate, unaddressed dependence.
Usage: python posthoc_e2_parent.py SEASON... -> out/posthoc_e2_parent.json
"""
import os, sys, json
import numpy as np, pandas as pd

OUT = os.path.join(os.path.dirname(__file__), "..", "out")


def prep(s):
    P = pd.read_parquet(os.path.join(OUT, f"perteam_{s}.parquet"))
    d = P[P.has_own & (P.own_count >= 6)].copy()
    for c in ["own", "partner", "opponent", "win_rate"]:
        d[c + "_dm"] = d[c] - d.groupby("ed")[c].transform("mean")
    return d


def unit_stats(d, by):
    X = d[["own_dm", "partner_dm", "opponent_dm"]].values; y = d.win_rate_dm.values
    units = d[by].unique()
    code = d[by].map({u: i for i, u in enumerate(units)}).values
    XX = np.zeros((len(units), 3, 3)); Xy = np.zeros((len(units), 3))
    np.add.at(XX, code, X[:, :, None] * X[:, None, :]); np.add.at(Xy, code, X * y[:, None])
    return units, XX, Xy


def boot(XX, Xy, reps, seed):
    rng = np.random.default_rng(seed); n = len(XX); out = []
    for _ in range(reps):
        pick = rng.choice(n, n, replace=True)
        b = np.linalg.solve(XX[pick].sum(0), Xy[pick].sum(0))
        out.append(b[1] / b[0])
    return np.array(out)


if __name__ == "__main__":
    S = json.load(open(os.path.join(OUT, "summary.json")))
    res = {}
    for s in [int(x) for x in sys.argv[1:]]:
        d = prep(s)
        d["parent"] = d.ed.astype(str).str.split("_").str[0]
        _, XX, Xy = unit_stats(d, "ed")
        b = np.linalg.solve(XX.sum(0), Xy.sum(0)); est = b[1] / b[0]
        # same draws as the frozen boot_ci: groups in order of first appearance, seed 0, 400 reps
        ed_boot = boot(XX, Xy, 400, 0)
        frozen = S[str(s)]["luck"]
        _, XXp, Xyp = unit_stats(d, "parent")
        par400 = boot(XXp, Xyp, 400, 0); par2000 = boot(XXp, Xyp, 2000, 1); ed2000 = boot(XX, Xy, 2000, 1)
        r = dict(rows=int(len(d)), event_divisions=int(d.ed.nunique()), parent_events=int(d.parent.nunique()),
                 multi_division_parents=int((d.groupby("parent").ed.nunique() > 1).sum()),
                 rows_in_multi_division_parents=float(d.parent.map(d.groupby("parent").ed.nunique() > 1).mean()),
                 ratio=float(est), frozen_ratio=float(frozen["partner_ratio"]),
                 ed_ci_400=[float(x) for x in np.percentile(ed_boot, [2.5, 97.5])],
                 frozen_ci=[float(x) for x in frozen["partner_ratio_ci"]],
                 parent_ci_400=[float(x) for x in np.percentile(par400, [2.5, 97.5])],
                 ed_ci_2000=[float(x) for x in np.percentile(ed2000, [2.5, 97.5])],
                 parent_ci_2000=[float(x) for x in np.percentile(par2000, [2.5, 97.5])],
                 ed_se_2000=float(ed2000.std(ddof=1)), parent_se_2000=float(par2000.std(ddof=1)))
        assert abs(r["ratio"] - r["frozen_ratio"]) < 1e-9
        assert np.allclose(r["ed_ci_400"], r["frozen_ci"], atol=1e-9), (r["ed_ci_400"], r["frozen_ci"])
        res[str(s)] = r
        print(s, {k: (np.round(v, 4).tolist() if isinstance(v, (list, float)) else v) for k, v in r.items()}, flush=True)
    json.dump(res, open(os.path.join(OUT, "posthoc_e2_parent.json"), "w"), indent=1)
