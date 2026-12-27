"""Tie of temperature and humidity inside a layer, wet layers and RH score of raw nets, against the first net (`layer-cross-t-rh`).

    python scripts/global/v3_trh_read.py --names b5_REF b5_ARM --out OUT.json

Reads data/kit/rebuild/rh_<name>.npz (rebuild_rh.py model --tag b5 --raw --with-t) and checks that its T equals (to .01 K) the T of the bench file <name>.npz, so
the members are the same. 2019-21 b5 cases whose balloon has T and RH at every height up to 6 km. Contrast = mean of the upper half minus mean of the
lower half of a layer. Members: departures from the ensemble mean. Balloons: balloon minus the ensemble mean of the first net, station mean out.
Wet: share of profiles with RH > 90 % over 500 m or more in one piece below 6 km. RH score: fair CRPS. All ranges are 95 % over stations.
Compare a change with the gap between two base seeds before calling it one."""
import argparse
import json
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
LAYERS = {"1-3 km": (1000, 3000), "3-6 km": (3000, 6000)}
BANDS = {"0-1 km": (0, 1000), "1-3 km": (1000, 3000), "3-6 km": (3000, 6000)}


def contrast(x, h, r):
    """upper half minus lower half of the layer r on the last axis; the middle height belongs to neither half"""
    m = (r[0] + r[1]) / 2
    return x[..., (h > m) & (h <= r[1])].mean(-1) - x[..., (h >= r[0]) & (h < m)].mean(-1)


def tie(m):
    """correlation from moment sums (3, ...): aa, bb, ab"""
    return m[2] / np.sqrt(m[0] * m[1])


def wet(rh, h, lim=90., thick=500.):
    """True where RH > lim holds at neighbouring heights that span `thick` m or more; last axis = height"""
    run = np.zeros(rh.shape[:-1]); best = run.copy()
    for k in range(1, len(h)):
        run = np.where((rh[..., k] > lim) & (rh[..., k - 1] > lim), run + h[k] - h[k - 1], 0.); best = np.maximum(best, run)
    return best >= thick


def crps(X, y):
    """fair CRPS; X (cases, members, heights), y (cases, heights)"""
    m = X.shape[1]; s = np.sort(X, 1); w = (2 * np.arange(1, m + 1) - m - 1)[None, :, None]
    return np.abs(X - y[:, None]).mean(1) - (w * s).sum(1) / (m * (m - 1))


def main():
    p = argparse.ArgumentParser(); p.add_argument("--names", nargs="+", required=True); p.add_argument("--out", required=True)
    p.add_argument("--rh-suffix", default="", help="read rh_<name><suffix>.npz (a repeated RH bench has a new name)"); a = p.parse_args()
    import rebuild_bench as RB
    import rebuild_exp as RE
    if os.path.exists(a.out):
        raise SystemExit(f"{a.out} exists")
    fc, ft = RB.case_files("b5"); c = pd.read_csv(fc); z = np.load(ft); q = np.load(os.path.join(RB.OUT, "b5_truth_rh.npz")); case = c.case.tolist()
    if list(z["case"]) != case or list(q["case"]) != case or not c.year.between(2019, 2021).all():
        raise SystemExit("b5 cases: truth order or years are not 2019-21")
    H = np.asarray(RE.H, float); k = H <= 6000; h = H[k]; yT, yR = z["T"][:, k].astype(float), q["RH"][:, k].astype(float)
    on = np.isfinite(yT).all(1) & np.isfinite(yR).all(1); yT, yR = yT[on], yR[on]
    u, i = np.unique(c.station.to_numpy(str)[on], return_inverse=True); n = len(u); cnt = np.bincount(i, minlength=n)
    boot = np.random.default_rng(3).integers(0, n, (1000, n)); st = lambda x: np.bincount(i, x, n)
    def mom(f, g):
        return np.stack([st(np.sum(t, 1)) for t in (f * f, g * g, f * g)])
    def mean(x):   # mean over cases and its station bootstrap
        s = st(x); return s.sum() / cnt.sum(), s[boot].sum(1) / cnt[boot].sum(1)
    rng = lambda x: [float(t) for t in np.percentile(x, [2.5, 97.5])]
    R = {"cases": int(on.sum()), "stations": n}; B0 = {}
    for name in a.names:
        f = np.load(os.path.join(RB.OUT, "rh_" + name + a.rh_suffix + ".npz")); b = np.load(os.path.join(RB.OUT, name + ".npz"))
        if list(f["case"]) != case or list(b["case"]) != case or not np.allclose(f["T"], b["T"], rtol=0, atol=.01):
            raise SystemExit(f"{name}: the RH file does not hold the members of the bench file")
        T, Q = f["T"][on][..., k].astype(float), f["RH"][on][..., k].astype(float); r = R[name] = {}
        for lay, lim in LAYERS.items():
            t, g = contrast(T, h, lim), contrast(Q, h, lim); mt, mg = t.mean(1), g.mean(1); m = mom(t - mt[:, None], g - mg[:, None])
            val, bs = tie(m.sum(1)), tie(m[:, boot].sum(-1)); d = r["tie " + lay] = {"tie": float(val)}
            if name == a.names[0]:
                e, w = contrast(yT, h, lim) - mt, contrast(yR, h, lim) - mg; e, w = (x - (st(x) / cnt)[i] for x in (e, w)); mo = mom(e[:, None], w[:, None])
                d["balloon"] = [float(tie(mo.sum(1))), *rng(tie(mo[:, boot].sum(-1)))]; B0[lay] = val, bs
            else:
                d["change"] = [float(val - B0[lay][0]), *rng(bs - B0[lay][1])]
        val, bs = mean(wet(Q, h).mean(1)); d = r["wet"] = {"share": float(val)}
        if name == a.names[0]:
            o, ob = mean(wet(yR, h).astype(float)); d["balloon"] = [float(o), *rng(ob)]; B0["wet"] = val, bs
        else:
            d["change"] = [float(val - B0["wet"][0]), *rng(bs - B0["wet"][1])]
        s = crps(Q, yR)
        for lay, lim in BANDS.items():
            val, bs = mean(s[:, (h >= lim[0]) & (h <= lim[1])].mean(1)); d = r["RH crps " + lay] = {"crps": float(val)}
            if name == a.names[0]:
                B0["c" + lay] = val, bs
            else:
                v0, b0 = B0["c" + lay]; d["change_pct"] = [float(100 * (val / v0 - 1)), *rng(100 * (bs / b0 - 1))]
        for key, d in r.items():
            print(f"{name:28s} {key:16s} " + "  ".join(f"{x} " + (f"{v:.3f}" if isinstance(v, float) else "{:+.3f} [{:+.3f}, {:+.3f}]".format(*v)) for x, v in d.items()), flush=True)
    with open(a.out, "x", encoding="utf-8") as f:
        json.dump(R, f, indent=1)


if __name__ == "__main__":
    main()
