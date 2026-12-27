"""T link between two heights in raw nets, by latitude belt, against balloons (mr.33, reading only, no verdict).

    python scripts/global/v3_tlink_read.py --names b5_mr16_base b5_mr33_siteT10 --out OUT.json

2019-21 b5 cases. Members: departures from the ensemble mean, sums over members and cases. Balloons: balloon minus ensemble mean of the first net,
station mean removed. The first name is the reference; changes carry a 95 % range over stations (the same draws for both nets)."""
import argparse
import json
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
PAIRS = ((11, 14), (12, 15), (13, 16), (14, 17), (15, 18)); BELTS = {"<30": (0, 30), "30-60": (30, 60), ">60": (60, 91)}


def link(s):
    return s[..., 0] / np.sqrt(s[..., 1] * s[..., 2])


def by_station(a, b, i, n):
    """per case values a, b [case, member] -> sums per station [n, 3] of ab, aa, bb"""
    return np.stack([np.bincount(i, (p * q).sum(1), n) for p, q in ((a, b), (a, a), (b, b))], 1)


def main():
    p = argparse.ArgumentParser(); p.add_argument("--names", nargs="+", required=True); p.add_argument("--out", required=True); a = p.parse_args()
    import rebuild_bench as RB
    import rebuild_exp as RE
    import v3_screen_score as SS
    if os.path.exists(a.out):
        raise SystemExit(f"{a.out} exists")
    fc, ft = RB.case_files("b5"); c = pd.read_csv(fc); z = np.load(ft)
    if list(z["case"]) != c.case.tolist() or not c.year.between(*SS.YEARS).all():
        raise SystemExit("b5 cases: truth order or years are not 2019-21")
    H = np.asarray(RE.H, float); y = z["T"].astype(float); lat = np.abs(c.lat.to_numpy(float)); st = c.station.to_numpy(str); R = {}; ref = {}; k = None
    for name, x in zip(a.names, SS.load(a.names, c, np.ones(len(c), bool))):
        T = x["T"].astype(float); mean = T.mean(1); d = T - mean[:, None]; R[name] = {}
        for belt, (lo, hi) in BELTS.items():
            w = (lat >= lo) & (lat < hi); u, i = np.unique(st[w], return_inverse=True); n = len(u); rng = np.random.default_rng(3); k = rng.integers(0, n, (2000, n))
            for p0, p1 in PAIRS:
                h0, h1 = (int(np.argmin(abs(H - q * 1000))) for q in (p0, p1)); key = f"{belt} {p0}-{p1} km"
                if max(abs(H[h0] - p0 * 1000), abs(H[h1] - p1 * 1000)) > 1:
                    raise SystemExit(f"no level at {p0} or {p1} km")
                s = by_station(d[w][..., h0], d[w][..., h1], i, n); r = dict(link=float(link(s.sum(0))), stations=n, cases=int(w.sum()))
                if name == a.names[0]:
                    ref[key] = s; e = y - mean; m = np.isfinite(e[:, h0]) & np.isfinite(e[:, h1]) & w; j = np.searchsorted(u, st[m]); cnt = np.maximum(np.bincount(j, minlength=n), 1)
                    q = [e[m, h] - (np.bincount(j, e[m, h], n) / cnt)[j] for h in (h0, h1)]; b = by_station(q[0][:, None], q[1][:, None], j, n); g = link(b[k].sum(1))
                    r["balloon"] = [float(link(b.sum(0))), *map(float, np.percentile(g, [2.5, 97.5]))]
                else:
                    g = link(s[k].sum(1)) - link(ref[key][k].sum(1)); r["change"] = [r["link"] - R[a.names[0]][key]["link"], *map(float, np.percentile(g, [2.5, 97.5]))]
                R[name][key] = r
    for key in R[a.names[0]]:
        b = R[a.names[0]][key]["balloon"]; print(f"{key:14s} balloon {b[0]:+.2f} [{b[1]:+.2f}, {b[2]:+.2f}] | " + " | ".join(f"{n[3:]} {R[n][key]['link']:+.2f}" + (" ({:+.2f} [{:+.2f}, {:+.2f}])".format(*R[n][key]["change"]) if "change" in R[n][key] else "") for n in a.names))
    with open(a.out, "x", encoding="utf-8") as f:
        json.dump(dict(row="mr.33 T links", verdict="READ", names=a.names, years=list(SS.YEARS), links=R), f, indent=1)


if __name__ == "__main__":
    main()
