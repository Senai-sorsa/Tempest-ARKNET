"""Turning of the wind anomaly with height inside raw nets, per hemisphere, against the first net (mr.33 `layer_cross_turn`, iss.17).

    python scripts/global/v3_turning_read.py --names b5_mr33_lx6_lw3 b5_X --out OUT.json

2019-21 b5 cases 20 deg and poleward. Members: departures from the ensemble mean, as layer means over 0-1 km (low) and 1-3 km (high);
turning = sum(u_low v_high - v_low u_high) / sqrt(sum |low|^2 sum |high|^2) over all cases and members (below 0 = the wind anomaly turns clockwise with height).
Balloons: balloon minus the ensemble mean of the first net, station mean out. Changes carry a 95 % range over stations.
The `rule` block holds the turning part of the rule only: north at or below -.075, south at or above +.105, both changes towards the balloons with the range
clear of 0. The v-T tie, low Ri and the CRPS cells are read by v3_windtie_read, v3_layerstab_read and v3_screen_score."""
import argparse
import json
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
LOW, HIGH, NORTH, SOUTH = (0, 1000), (1000, 3000), -.075, .105


def moments(ul, vl, uh, vh, i, n):
    """sums of the cross product, |low|^2 and |high|^2 per station; inputs (cases, members) departures, i the station number of each case"""
    s = lambda q: np.bincount(i, q.sum(1), n); return np.stack([s(ul * vh - vl * uh), s(ul * ul + vl * vl), s(uh * uh + vh * vh)])


def turning(m):
    return m[0] / np.sqrt(m[1] * m[2])


def rule(value, change):
    """value = {'N' | 'S': turning}, change = {'N' | 'S': [value, low, high]} -> True when the turning part of the rule holds"""
    return bool(value["N"] <= NORTH and value["S"] >= SOUTH and change["N"][2] < 0 and change["S"][1] > 0)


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
    H = np.asarray(RE.H, float); lat = c.lat.to_numpy(float); w = np.abs(lat) >= 20
    st, i = np.unique(c.station.to_numpy(str)[w], return_inverse=True); n = len(st); south = np.zeros(n, bool); south[i] = lat[w] < 0
    k = np.random.default_rng(3).integers(0, n, (1000, n)); sel = {"N": ~south, "S": south}; R = {}; B0 = {}
    lay = lambda x: [x[v][w].astype(float)[..., (H >= lo) & (H <= hi)].mean(-1) for lo, hi in (LOW, HIGH) for v in "uv"]   # ul, vl, uh, vh
    for name, x in zip(a.names, SS.load(a.names, c, np.ones(len(c), bool))):
        q = lay(x); mean = [f.mean(1) for f in q]; m = moments(*(f - g[:, None] for f, g in zip(q, mean)), i, n); r = {}
        if name == a.names[0]:
            e = [f - g for f, g in zip(lay(z), mean)]; ok = np.isfinite(e).all(0); cnt = np.maximum(np.bincount(i[ok], minlength=n), 1)
            e = [np.where(ok, f, 0) for f in e]; mo = moments(*(np.where(ok, f - (np.bincount(i, f, n) / cnt)[i], 0)[:, None] for f in e), i, n)
        with np.errstate(invalid="ignore", divide="ignore"):
            for h, on in sel.items():
                val, bs = turning((m * on).sum(1)), turning((m * on)[:, k].sum(-1)); r[h] = dict(turning=float(val))
                if name == a.names[0]:
                    B0[h] = val, bs; r[h]["balloon"] = [float(turning((mo * on).sum(1))), *map(float, np.nanpercentile(turning((mo * on)[:, k].sum(-1)), [2.5, 97.5]))]
                else:
                    r[h]["change"] = [float(val - B0[h][0]), *map(float, np.nanpercentile(bs - B0[h][1], [2.5, 97.5]))]
        R[name] = r
        print(f"{name:28s} " + " | ".join(f"{h} {q['turning']:+.3f} " + ("(balloon {:+.3f} [{:+.3f}, {:+.3f}])".format(*q["balloon"]) if "balloon" in q else "({:+.3f} [{:+.3f}, {:+.3f}])".format(*q["change"])) for h, q in r.items()), flush=True)
        if name != a.names[0]:
            r["rule"] = rule({h: r[h]["turning"] for h in "NS"}, {h: r[h]["change"] for h in "NS"}); print(f"{name}: turning part of the rule {'met' if r['rule'] else 'missed'}")
    R["cases"] = int(w.sum()); R["stations"] = {h: int(q.sum()) for h, q in sel.items()}
    with open(a.out, "x", encoding="utf-8") as f:
        json.dump(R, f, indent=1)


if __name__ == "__main__":
    main()
