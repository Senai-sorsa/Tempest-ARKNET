"""V3 E12g (0q8): the shipped upper T shape (blend40_e10 = 0.6 MSIS + 0.4 fit MLS T climatology, knot offset e-fold 10 km)
vs the previous msis_e10 and the raw-climatology clim_e10, scored against COSMIC-2 dry T (D7 atmPrf) at 36-40 km.

COSMIC-2 is a third instrument (neither MLS nor lidar), but its dry T above ~35 km leans on the retrieval's climatological
initialisation and it stops at 40 km, so this is a weak sanity check of the first 6 km above the 34 km knot, not a picker.
Knot = the profile's own T at 34 km (oracle, as e12a / e12f). COSMIC-2 covers |lat| < ~45.

Rule (set before): the shipped blend40_e10 is kept if its DEV 2022 MAE at 36-40 km is not worse than msis_e10 by more than
the paired 95 % bootstrap CI (i.e. not a CI > 0 loss). Fit days 2020-21 are reported alongside.

    PYTHONPATH=. python scripts/global/e12g_upper_T_cosmic2.py --test
    PYTHONPATH=. python scripts/global/e12g_upper_T_cosmic2.py [--clim data/kit/v3/e12/e12e_mls_v3_clim.npz]
"""
import argparse
import glob
import importlib.util
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ZS = np.array([36_000.0, 38_000.0, 40_000.0])
FIT = (2020, 2021)
DEV = (2022, 2022)
LAST_YEAR = 2023
NAMES = ("msis_e10", "blend40_e10", "clim_e10", "held")


def _mod(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, name + ".py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


F = _mod("e12f_mls_clim_vs_lidar")
A, E = F.A, F.E


def day_files(src, years):
    if years[1] > LAST_YEAR:
        raise ValueError(f"years after {LAST_YEAR} are refused")
    out = []
    for p in sorted(glob.glob(os.path.join(src, "[12][0-9][0-9][0-9]_[0-3][0-9][0-9].npz"))):
        y = int(os.path.basename(p)[:4])
        if years[0] <= y <= years[1]:
            out.append(p)
    return out


def truth_at(z, T, zq):
    """Profile T (on z) at zq and at the knot; NaN where missing."""
    ok = np.isfinite(T)
    if ok.sum() < 3 or z[ok].min() > A.ZK or z[ok].max() < zq.max():
        return None, None
    return np.interp(zq, z[ok], T[ok]), float(np.interp(A.ZK, z[ok], T[ok]))


def pick4(c, tk):
    """Candidates on A.Z -> the four scored ones at ZS (held = knot T)."""
    idx = [int(np.flatnonzero(A.Z == zz)[0]) for zz in ZS]
    out = {k: c[k][idx] for k in NAMES if k != "held"}
    out["held"] = np.full(ZS.size, tk)
    return out


def boot_ci(d, n=2000, seed=0):
    rng = np.random.default_rng(seed)
    m = np.array([d[rng.integers(0, d.size, d.size)].mean() for _ in range(n)])
    return float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))


def run(files, per_day, C, zc, column, rng):
    err = {k: [] for k in NAMES}
    for p in files:
        with np.load(p, allow_pickle=False) as d:
            z, T, lat, lon = d["z"].astype(float), d["T"].astype(float), d["lat"], d["lon"]
            y, mo, dy, hr = d["year"], d["month"], d["day"], d["hour"]
        sel = rng.choice(lat.size, min(per_day, lat.size), replace=False)
        for i in sel:
            g, tk = truth_at(z, T[i], ZS)
            if g is None or not np.isfinite(lat[i]):
                continue
            t = np.datetime64(f"{int(y[i]):04d}-{int(mo[i]):02d}-{int(dy[i]):02d}T{int(hr[i]):02d}:00", "s")
            mT = column(A.Z, float(lat[i]), float(lon[i]), t, None)["T"]
            cT = F.clim_on_a(C, zc, int(mo[i]) - 1, float(lat[i]))
            if not np.isfinite(cT).all():
                continue
            for k, v in pick4(F.candidates(tk, mT, cT), tk).items():
                err[k].append(np.abs(v - g))
        print(f"{os.path.basename(p)}: {len(err['held'])} profiles", flush=True)
    return {k: np.array(v) for k, v in err.items()}


def summarise(err):
    out = {"n": int(err["held"].shape[0])}
    for k, e in err.items():
        out[k] = {"by_z": [float(x) for x in e.mean(0)], "36-40": float(e.mean())}
    d = err["blend40_e10"].mean(1) - err["msis_e10"].mean(1)
    out["blend40_minus_msis"] = {"mean": float(d.mean()), "ci95": boot_ci(d)}
    return out


def selftest():
    z = np.arange(30_000.0, 40_001.0, 500.0)
    g, tk = truth_at(z, 200.0 + z / 1000.0, ZS)
    assert np.allclose(g, [236.0, 238.0, 240.0]) and abs(tk - 234.0) < 1e-9
    assert truth_at(z[z < 39_000], 200.0 + z[z < 39_000] / 1000.0, ZS)[0] is None
    m = np.linspace(235, 250, len(A.Z))
    c = pick4(F.candidates(240.0, m, m + 3), 240.0)
    assert set(c) == set(NAMES) and np.allclose(c["held"], 240.0)
    lo, hi = boot_ci(np.full(50, 0.3))
    assert abs(lo - 0.3) < 1e-12 and abs(hi - 0.3) < 1e-12
    try:
        day_files(".", (2022, 2024))
        raise AssertionError("2024 must be refused")
    except ValueError:
        pass
    print("selftest ok")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--src", default="data/raw/ro_d7_40km/cosmic2")
    ap.add_argument("--clim", default="data/kit/v3/e12/e12e_mls_v3_clim.npz")
    ap.add_argument("--out", default="data/kit/v3/e12/e12g_cosmic2_v1.json")
    ap.add_argument("--per-day", type=int, default=150)
    ap.add_argument("--test", action="store_true")
    a = ap.parse_args()
    selftest()
    if a.test:
        return
    if os.path.exists(a.out):
        sys.exit(f"{a.out} exists; pick a new tag")
    cz = np.load(a.clim)
    assert int(cz["fit_years"][1]) <= 2021
    C, zc = cz["T"].astype(float), cz["z_m"].astype(float)
    from tempest.output.upper_msis import column
    rng = np.random.default_rng(11)
    res = {}
    for tag, yrs in (("fit", FIT), ("dev", DEV)):
        files = day_files(a.src, yrs)
        if not files:
            sys.exit(f"no {tag} files {yrs}")
        res[tag] = summarise(run(files, a.per_day, C, zc, column, rng))
        res[tag]["days"] = len(files)
        print(f"{tag} {yrs}: {len(files)} days, {res[tag]['n']} profiles", flush=True)
        for k in NAMES:
            r = res[tag][k]
            print(f"  {k:12s} 36-40 {r['36-40']:.2f}  by z " + " ".join(f"{x:.2f}" for x in r["by_z"]), flush=True)
        b = res[tag]["blend40_minus_msis"]
        print(f"  blend40_e10 - msis_e10: {b['mean']:+.3f} K CI [{b['ci95'][0]:+.3f}, {b['ci95'][1]:+.3f}]", flush=True)
    lo = res["dev"]["blend40_minus_msis"]["ci95"][0]
    res["verdict"] = "KEEP blend40_e10" if lo <= 0 else "FLAG: blend40_e10 worse than msis_e10 (CI > 0)"
    print(res["verdict"])
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    with open(a.out, "w") as f:
        json.dump(res, f, indent=1)
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
