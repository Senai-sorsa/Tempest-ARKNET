"""Paired p18 of raw nets on the same cases (s1.145; reading only, no vote): error over spread of p18/p1, each net minus the first.

    python scripts/global/v3_p18_pair.py --names b5_mr33_siteT10_lw3 b5_mr33_ftI_noix_lr1_s100 --out OUT.json

2019-21 b5 cases, per latitude belt. The same draws serve every net, over stations and, apart, over calendar weeks (year x week, all stations of a
week together), so case noise that both nets share leaves the difference. A range of the difference that includes 0: the arm did not move it."""
import argparse
import json
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]


def pair(F, o, group, nb=2000):
    """F list of members (n, m), o (n,), group (n,) -> (values, [change of net j against net 0: value, lo, hi])"""
    g = np.isfinite(o); u, i = np.unique(np.asarray(group)[g], return_inverse=True); n = len(u); k = np.random.default_rng(3).integers(0, n, (nb, n))
    tot = lambda q: np.bincount(i, q[g], n)  # noqa: E731
    s = [(tot((f.mean(1) - o) ** 2), tot(f.var(1, ddof=1))) for f in F]; v = [float(np.sqrt(e.sum() / q.sum())) for e, q in s]
    b = [np.sqrt(e[k].sum(1) / q[k].sum(1)) for e, q in s]
    return v, [[v[j] - v[0], *map(float, np.percentile(b[j] - b[0], [2.5, 97.5]))] for j in range(1, len(F))]


def main():
    p = argparse.ArgumentParser(); p.add_argument("--names", nargs="+", required=True); p.add_argument("--out", required=True); a = p.parse_args()
    import rebuild_bench as RB
    import v3_report_rows as RR
    import v3_screen_score as SS
    from v3_tmatrix_read import BELTS
    if os.path.exists(a.out):
        raise SystemExit(f"{a.out} exists")
    fc, ft = RB.case_files("b5"); c = pd.read_csv(fc); z = np.load(ft)
    if list(z["case"]) != c.case.tolist() or not c.year.between(*SS.YEARS).all():
        raise SystemExit("b5 cases: truth order or years are not 2019-21")
    f18 = RR.DER["p18/p1"]; o = f18(z["T"].astype(float)); lat = np.abs(c.lat.to_numpy(float)); R = {}
    F = [f18(x["T"].astype(float)) for x in SS.load(a.names, c, np.ones(len(c), bool))]
    t = pd.to_datetime(c.time_utc); groups = dict(station=c.station.to_numpy(str), week=(c.year * 100 + (t.dt.dayofyear - 1) // 7).to_numpy())
    for belt, (lo, hi) in BELTS.items():
        w = (lat >= lo) & (lat < hi); r = R[belt] = dict(cases=int((w & np.isfinite(o)).sum()))
        for q, g in groups.items():
            v, d = pair([f[w] for f in F], o[w], g[w]); r["p18"] = dict(zip(a.names, v)); r[q] = dict(zip(a.names[1:], d))
        for n in a.names[1:]:
            print(f"{belt:6s} {r['cases']} cases  {n}: {r['p18'][a.names[0]]:.4f} -> {r['p18'][n]:.4f}  " + "  ".join("%s %+.4f [%+.4f, %+.4f]" % (q, *r[q][n]) for q in groups), flush=True)
    with open(a.out, "x", encoding="utf-8") as f:
        json.dump(dict(row="paired p18", verdict="READ", names=a.names, years=list(SS.YEARS), belts=R), f, indent=1)


if __name__ == "__main__":
    main()
