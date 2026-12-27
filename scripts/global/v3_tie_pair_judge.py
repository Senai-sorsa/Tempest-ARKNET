"""Lines of the dr.44 rule that no other script prints: raw b5 nets on 2019-21 against balloons and reference nets. Low Ri comes from v3_layerstab_read.

    python scripts/global/v3_tie_pair_judge.py --base b5_A b5_B --arm b5_X --out OUT.json

weak = per layer, shear rms in the least stable tenth of the values over the rms of all, mean over the layers of a band.
T step sd, shear rms and column mean T: arm against each base, 1-12 km. Peak shear: fair CRPS of the largest layer shear at 3-12 km, on the layers
the balloon has (at least 80 % of them), paired by case, 95 % range over stations. Writes PASS or MISS per line and base; the low-Ri line and the Rule S cells are not in it."""
import argparse
import json
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
BANDS = {"1-3 km": (1000, 3000), "3-6 km": (3000, 6000), "6-12 km": (6000, 12000)}


def steps(p, H):
    """u, v, T (..., height) -> N2 (dry), shear squared, T step per layer"""
    dz = np.diff(H); u, v, T = (np.asarray(p[k], float) for k in "uvT")
    n2 = 9.80665 / (.5 * (T[..., 1:] + T[..., :-1])) * (np.diff(T, axis=-1) / dz + 9.80665 / 1004.7)
    return n2, (np.diff(u, axis=-1) ** 2 + np.diff(v, axis=-1) ** 2) / dz ** 2, np.diff(T, axis=-1)


def weak(n2, s2, layers):
    r = []
    for i in layers:
        n, s = n2[..., i].ravel(), s2[..., i].ravel(); f = np.isfinite(n + s); n, s = n[f], s[f]
        r.append(np.sqrt(s[n <= np.quantile(n, .1)].mean() / s.mean()))
    return float(np.mean(r))


def fair_crps(x, y):
    """members (case, m), truth (case,)"""
    m = x.shape[1]; s = np.sort(x, 1)
    return np.abs(x - y[:, None]).mean(1) - (s * (2 * np.arange(1, m + 1) - m - 1)).sum(1) / (m * (m - 1))


def read(X, y, H, st):
    """X {name: {u, v, T: (case, member, height)}} with the arm last, y {u, v, T: (case, height)} -> dict of all lines"""
    mid = .5 * (H[1:] + H[:-1]); at = lambda lo, hi: np.flatnonzero((mid >= lo) & (mid < hi)); L, P = at(1000, 12000), at(3000, 12000)
    on, os2, _ = steps(y, H); w = np.isfinite(on + os2); ok = w[:, P].mean(1) >= .8; hl = (H >= 1000) & (H <= 12000)
    peak = lambda s2: np.sqrt(np.where(w[:, None, P] if s2.ndim == 3 else w[:, P], s2[..., P], 0.).max(-1))
    R = {"balloon": {"weak": {b: weak(on, os2, at(*q)) for b, q in BANDS.items()}}, "cases_peak": int(ok.sum())}; C = {}
    for n, x in X.items():
        n2, s2, dT = steps(x, H)
        R[n] = dict(weak={b: weak(n2, s2, at(*q)) for b, q in BANDS.items()}, t_step_sd=dT[..., L].reshape(-1, len(L)).std(0).tolist(),
                    shear_rms=np.sqrt(s2[..., L].reshape(-1, len(L)).mean(0)).tolist(), t_mean=np.asarray(x["T"], float)[..., hl].reshape(-1, hl.sum()).mean(0).tolist())
        C[n] = fair_crps(peak(s2)[ok], peak(os2)[ok])
    arm = list(X)[-1]; u, i = np.unique(st[ok], return_inverse=True); k = np.random.default_rng(3).integers(0, len(u), (2000, len(u))); R["against"] = {}
    for n in list(X)[:-1]:
        a, b = (np.bincount(i, C[q], len(u)) for q in (arm, n)); ch = lambda q: 100 * (a[q].sum(-1) / b[q].sum(-1) - 1)
        rel = lambda key: float(np.mean(np.asarray(R[arm][key]) / np.asarray(R[n][key])))
        d = dict(weak_36=R[arm]["weak"]["3-6 km"], t_step_sd=rel("t_step_sd"), shear_rms=rel("shear_rms"), t_mean=float(np.mean(np.subtract(R[arm]["t_mean"], R[n]["t_mean"]))),
                 peak_crps_pct=[float(ch(np.arange(len(u)))), *map(float, np.percentile(ch(k), [2.5, 97.5]))])
        d["met"] = {"weak 3-6 km <= 1.10": d["weak_36"] <= 1.10, "T step sd within 2 %": abs(d["t_step_sd"] - 1) <= .02, "shear rms within 2 %": abs(d["shear_rms"] - 1) <= .02,
                    "column mean T within .05 K": abs(d["t_mean"]) <= .05, "peak shear not > 1 % worse clear": not (d["peak_crps_pct"][0] > 1 and d["peak_crps_pct"][1] > 0)}
        R["against"][n] = d
    return R


def main():
    p = argparse.ArgumentParser(); p.add_argument("--base", nargs="+", required=True); p.add_argument("--arm", required=True); p.add_argument("--out", required=True); a = p.parse_args()
    if os.path.exists(a.out):
        raise SystemExit(f"{a.out} exists")
    import rebuild_bench as RB
    import rebuild_exp as RE
    import v3_screen_score as SS
    fc, ft = RB.case_files("b5"); c = pd.read_csv(fc); z = np.load(ft)
    if list(z["case"]) != c.case.tolist() or not c.year.between(*SS.YEARS).all():
        raise SystemExit("b5 cases: truth order or years are not 2019-21")
    names = [*a.base, a.arm]
    R = read(dict(zip(names, SS.load(names, c, np.ones(len(c), bool)))), {k: z[k].astype(float) for k in "uvT"}, np.asarray(RE.H, float), c.station.to_numpy(str))
    for n in ("balloon", *names):
        print(f"weak {n:28s} " + "  ".join(f"{b} {q:.3f}" for b, q in R[n]["weak"].items()))
    for n, d in R["against"].items():
        q = d["peak_crps_pct"]
        print(f"against {n}: T step sd {d['t_step_sd']:.3f}, shear rms {d['shear_rms']:.3f}, column mean T {d['t_mean']:+.3f} K, peak shear 3-12 km CRPS {q[0]:+.2f} % [{q[1]:+.2f}, {q[2]:+.2f}]")
        for k, v in d["met"].items():
            print(f"  {'PASS' if v else 'MISS'} {k}")
    json.dump(R, open(a.out, "w"), indent=1)


if __name__ == "__main__":
    main()
