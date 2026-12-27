"""mr.49, T' part: fixed scale of the per-member sub-grid T' (tempest_arknet/subgrid.py T_REF).
fit:   rms of the shear sheet and of the incoherent part, per band, over raw sondes to 2018 with the mr.49 wind (many seeds: heavy tail).
judge: sondes of 2019, two seeds, against the served batch-scaled form on the same sondes.
Data: data/kit/rebuild/gx21_raw_t (ends in 2019)."""
import argparse
import glob
import json
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from tempest_arknet import subgrid as sg  # noqa: E402

SMALL = 100   # sondes per call


def load(first, last, n, seed=0):
    X, la, mo = [], [], []
    for f in sorted(glob.glob("data/kit/rebuild/gx21_raw_t/*.npz")):
        with np.load(f) as z:
            k = (z["year"] >= first) & (z["year"] <= last); x = z["X"][k]; ok = np.isfinite(x).all((1, 2))
            X.append(x[ok].astype(float)); la.append(z["lat"][k][ok]); mo.append(z["month"][k][ok])
    X, la, mo = (np.concatenate(a) for a in (X, la, mo)); i = np.sort(np.random.default_rng(seed).permutation(len(X))[:n])
    return X[i], la[i], mo[i]


def wind(X, la, mo, seed, ids):
    q = [X[:, k][:, sg.NODE] for k in range(3)]; d = sg.member_detail(*q, la, mo, seed, sg.MR49_LAW, ids)
    return sg.line(q[0]) + d[:, 0], sg.line(q[1]) + d[:, 1], sg.line(q[2])


def fit(a):
    X, la, mo = load(2017, 2018, a.n); per = np.zeros((a.seeds, 2, 2))
    for s in range(a.seeds):
        for i in range(0, len(X), SMALL):
            j = slice(i, i + SMALL); ids = np.arange(i, i + len(X[j]))
            for b, sel, sh, inc in sg.member_sheet(*wind(X[j], la[j], mo[j], s, ids), s, ids):
                per[s, b] += [(sh[:, sel] ** 2).mean(1).sum() / len(X), (inc[:, sel] ** 2).mean(1).sum() / len(X)]
    ref = np.sqrt(per.mean(0)); sd = np.sqrt(per).std(0) / ref
    print("T_REF", ref.tolist(), "seed sd / ref", sd.round(3).tolist())
    return dict(ref=ref.tolist(), seed_sd_rel=sd.tolist(), sondes=len(X), seeds=a.seeds, years=[2017, 2018])


def judge(a):
    """per band: rms of T' / T_A, and share of 100 m steps steeper than the dry adiabat, straight line -> served form -> per-member form -> sondes"""
    ref = json.load(open(a.table))["ref"]; X, la, mo = load(2019, 2019, a.n); out = {}; ids = np.arange(len(X))
    for seed in (2, 3):
        u, v, Tl = wind(X, la, mo, seed, ids); new = sg.member_tprime(u, v, Tl, seed, ids, ref); old = sg.tprime(u, v, Tl, np.random.default_rng([seed, 109]))
        real = X[:, 2] - Tl; real[:, sg.FINE >= sg.T_TOP] = 0
        for b, name in enumerate(("0-2", "2-10")):
            sel = (sg.BAND_OF_FINE == b) & (sg.FINE < sg.T_TOP); r = lambda x: np.sqrt((x[:, sel] ** 2).mean(1)); c = {}
            for k, x in (("line", 0 * new), ("served", old), ("member", new), ("sondes", real)):
                t = (Tl + x)[:, sel]; steep = (t[:, 10:] - t[:, :-10]) / 100.0 < -sg.GAMMA_D; w = r(x)
                c[k] = dict(rms=float(np.sqrt((w ** 2).mean())), steep_100m=float(steep.mean()), member_rms_p50=float(np.median(w)), member_rms_p99=float(np.percentile(w, 99)))
            c["rms_over_target"] = c["member"]["rms"] / sg.T_A[b]; out[f"seed {seed} {name} km"] = c; print(f"seed {seed} {name} km", json.dumps(c))
    return dict(cells=out, sondes=len(X), years=[2019, 2019], ref=ref)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("do", choices=("fit", "judge")); ap.add_argument("--out", required=True); ap.add_argument("--table")
    ap.add_argument("--n", type=int, default=600); ap.add_argument("--seeds", type=int, default=32); a = ap.parse_args()
    if os.path.exists(a.out):
        raise SystemExit(f"{a.out} exists: never overwritten")
    t0 = time.time(); r = (fit if a.do == "fit" else judge)(a); json.dump(dict(r, seconds=round(time.time() - t0)), open(a.out, "w"), indent=1)
