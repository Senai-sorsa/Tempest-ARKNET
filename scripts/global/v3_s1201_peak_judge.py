"""V3 s1.201 judge: fine detail of realism="flight" with the peak repair (tempest_arknet.subgrid cond_mult / add peak=True).

Rule (set 2026-12-23 before the run, plan row s1.201): on 2019 raw BUFR sondes (data/kit/rebuild/gx21_raw_t, with each sonde's
own T; the law was fitted on 2017-18), the sonde's own values at the 44 model heights + the served detail (state-conditional,
as realism="flight") against the sonde itself, per band 0-2 / 2-10 / 10-18 km:
  (1) largest wind change per flight over 100 and 200 m: mean and 95 % ratio within .9-1.1 in all three bands;
  (2) rms of the wind change over 100, 200 and 500 m within .95-1.05 in all three bands;
  (3) every model-height value bit for bit (detail 0 at the nodes).
Both seeds (2, 3) must pass. The served form (peak off) is printed as the reference. The 18-34 km check on the s1.186 detail is not
run: s1.186 failed (0x11) and stays off.
usage: v3_s1201_peak_judge.py OUT [--smoke]"""
import glob
import json
import os
import sys

import numpy as np

sys.path.insert(0, ".")
from tempest_arknet import subgrid as sg  # noqa: E402

H, FINE = sg.H, sg.FINE
BAND = {"0-2": (0, 2000), "2-10": (2000, 10000), "10-18": (10000, 18000)}
DZ = (100, 200, 500)
SEEDS = (2, 3)


def load(smoke):
    X, la, mo = [], [], []
    for f in sorted(glob.glob("data/kit/rebuild/gx21_raw_t/*.npz")):
        z = np.load(f)
        ok = (z["year"] == 2019) & np.isfinite(z["X"]).all((1, 2)) & (z["dz"] < 12)
        X.append(z["X"][ok]); la.append(z["lat"][ok]); mo.append(z["month"][ok])
    X, la, mo = (np.concatenate(a) for a in (X, la, mo))
    if smoke:
        X, la, mo = X[:150], la[:150], mo[:150]
    X = X.astype(float)
    if np.nanmean(X[:, 2]) < 100:
        X[:, 2] += 273.15
    return X, la, mo


def fine(x):
    return np.stack([np.interp(FINE, H, r) for r in x])


def served(X, la, mo, seed, peak):
    un, vn, Tn = (X[:, k][:, sg.NODE] for k in range(3))
    m = sg.cond_mult(un, vn, Tn, la, mo, np.random.default_rng([seed, 4]), peak=peak)
    g = np.random.default_rng([seed, 21])
    u = fine(un) + sg.draw(len(X), g, sg.PARAMS_RAW, m)
    v = fine(vn) + sg.draw(len(X), g, sg.PARAMS_RAW, m)
    return u, v, un, vn


def stats(u, v):
    o = {}
    for d in DZ:
        k = d // 10
        s = np.hypot(u[:, k:] - u[:, :-k], v[:, k:] - v[:, :-k])
        for b, (lo, hi) in BAND.items():
            q = s[:, (FINE[:-k] >= lo) & (FINE[k:] <= hi)]
            o[d, b] = ((q ** 2).mean(1), q.max(1))
    return o


def ratios(a, r):
    out = {}
    for d in DZ:
        for b in BAND:
            out[f"{d}m {b}"] = dict(rms=float(np.sqrt(a[d, b][0].mean() / r[d, b][0].mean())),
                                    peak_mean=float(a[d, b][1].mean() / r[d, b][1].mean()),
                                    peak95=float(np.quantile(a[d, b][1], .95) / np.quantile(r[d, b][1], .95)),
                                    peak99=float(np.quantile(a[d, b][1], .99) / np.quantile(r[d, b][1], .99)))
    return out


def main():
    out = sys.argv[1]
    smoke = "--smoke" in sys.argv
    if os.path.exists(out + ".json"):
        raise SystemExit(f"{out}.json exists: use a new tag")
    X, la, mo = load(smoke)
    print("2019 sondes", len(X), flush=True)
    R = stats(X[:, 0], X[:, 1])
    res, why = {}, []
    for seed in SEEDS:
        for name, peak in (("served", False), ("repair", True)):
            u, v, un, vn = served(X, la, mo, seed, peak)
            q = ratios(stats(u, v), R)
            res[f"s{seed} {name}"] = q
            for key, r in q.items():
                print(f"  s{seed} {name:7s} {key:10s} rms {r['rms']:.3f} peak mean {r['peak_mean']:.3f} 95% {r['peak95']:.3f} 99% {r['peak99']:.3f}")
            if peak:
                if not (np.array_equal(u[:, sg.NODE], un) and np.array_equal(v[:, sg.NODE], vn)):
                    why.append(f"s{seed} model-height values changed")
                for key, r in q.items():
                    d = int(key.split("m")[0])
                    if d in (100, 200):
                        for c in ("peak_mean", "peak95"):
                            if not .9 <= r[c] <= 1.1:
                                why.append(f"s{seed} {key} {c} {r[c]:.3f}")
                    if not .95 <= r["rms"] <= 1.05:
                        why.append(f"s{seed} {key} rms {r['rms']:.3f}")
    v = {"pass": not why, "why": why, "n_sondes": int(len(X)), "smoke": smoke}
    with open(out + ".json.tmp", "w") as f:
        json.dump(dict(verdict=v, ratios=res), f, indent=1)
    os.replace(out + ".json.tmp", out + ".json")
    print("s1.201 verdict:", json.dumps(v))


if __name__ == "__main__":
    main()
