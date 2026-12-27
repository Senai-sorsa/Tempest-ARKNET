"""Ties of wind layers with temperature layers inside raw nets, per hemisphere, against the first net (mr.33 `layer_cross_weight`).

    python scripts/global/v3_windtie_read.py --names b5_mr33_siteT10_lw3 b5_mr33_lx6_lw3 --out OUT.json

2019-21 b5 cases poleward of 25 deg. Members: departures from the ensemble mean; layer means of v (sign turned in the south, so a poleward wind is
positive) or u, and of T; tie = their correlation over all cases and members. Balloons: balloon minus the ensemble mean of the first net, station mean
out. Changes carry a 95 % range over stations. The `rule` block holds the wind part of the mr.33 rule only: signed v-T tie at 0-1 km up by .10 or more
with the range above 0, each hemisphere up, the south by .05 or more. T links and CRPS cells are read by v3_tmatrix_read, v3_tlink_read and
v3_screen_score."""
import argparse
import json
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
PAIRS = {"v0-1 T0-1": ("v", (0, 1000), (0, 1000)), "v1-5 T0-1": ("v", (1000, 5000), (0, 1000)), "u5-12 T1-5": ("u", (5000, 12000), (1000, 5000))}


def moments(a, b, i, n):
    """sums of aa, bb, ab per station; a, b (cases, members) departures, i the station number of each case"""
    s = lambda q: np.bincount(i, np.nansum(q, 1), n); return np.stack([s(a * a), s(b * b), s(a * b)])


def tie(m):
    """correlation from moment sums (3, ...)"""
    return m[2] / np.sqrt(m[0] * m[1])


def rule(change):
    """change = {'both' | 'N' | 'S': [value, low, high]} of the v-T tie at 0-1 km -> True when the wind part of the rule holds"""
    return bool(change["both"][0] >= .10 and change["both"][1] > 0 and change["N"][0] > 0 and change["S"][0] >= .05)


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
    H = np.asarray(RE.H, float); lat = c.lat.to_numpy(float); w = np.abs(lat) >= 25; sg = np.where(lat < 0, -1., 1.)[w]
    u, i = np.unique(c.station.to_numpy(str)[w], return_inverse=True); n = len(u); south = np.zeros(n, bool); south[i] = sg < 0
    k = np.random.default_rng(3).integers(0, n, (1000, n)); lay = lambda x, r: x[..., (H >= r[0]) & (H <= r[1])].mean(-1)
    sel = {"both": np.ones(n, bool), "N": ~south, "S": south}; R = {}; B0 = {}
    for name, x in zip(a.names, SS.load(a.names, c, np.ones(len(c), bool))):
        R[name] = {}
        for pair, (v, rv, rt) in PAIRS.items():
            s = sg[:, None] if v == "v" else 1.; f, g = lay(x[v][w].astype(float), rv) * s, lay(x["T"][w].astype(float), rt); mf, mg = f.mean(1), g.mean(1)
            m = moments(f - mf[:, None], g - mg[:, None], i, n); r = {}
            if name == a.names[0]:
                e, q = lay(z[v][w].astype(float), rv) * sg ** (v == "v") - mf, lay(z["T"][w].astype(float), rt) - mg; ok = np.isfinite(e) & np.isfinite(q); cnt = np.maximum(np.bincount(i[ok], minlength=n), 1)
                e, q = (np.where(ok, t, 0) for t in (e, q)); e, q = (np.where(ok, t - (np.bincount(i, t, n) / cnt)[i], 0)[:, None] for t in (e, q)); mo = moments(e, q, i, n)
            for h, on in sel.items():
                val, bs = tie((m * on).sum(1)), tie((m * on)[:, k].sum(-1)); r[h] = dict(tie=float(val))
                if name == a.names[0]:
                    B0[pair, h] = val, bs; r[h]["balloon"] = [float(tie((mo * on).sum(1))), *map(float, np.percentile(tie((mo * on)[:, k].sum(-1)), [2.5, 97.5]))]
                else:
                    r[h]["change"] = [float(val - B0[pair, h][0]), *map(float, np.percentile(bs - B0[pair, h][1], [2.5, 97.5]))]
            R[name][pair] = r
            print(f"{name:28s} {pair:11s} " + " | ".join(f"{h} {q['tie']:+.3f} " + ("(balloon {:+.2f} [{:+.2f}, {:+.2f}])".format(*q["balloon"]) if "balloon" in q else "({:+.3f} [{:+.3f}, {:+.3f}])".format(*q["change"])) for h, q in r.items()), flush=True)
        if name != a.names[0]:
            R[name]["rule"] = rule({h: q["change"] for h, q in R[name]["v0-1 T0-1"].items()}); print(f"{name}: wind part of the rule {'met' if R[name]['rule'] else 'missed'}")
    R["cases"] = int(w.sum()); R["stations"] = {h: int(q.sum()) for h, q in sel.items()}
    with open(a.out, "x", encoding="utf-8") as f:
        json.dump(R, f, indent=1)


if __name__ == "__main__":
    main()
