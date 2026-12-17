"""PARKED 2026-12-16 (user: no more climatology work before the stage 2 rebuild; not run). V3 S2-2 / E13b: the E13a spread layer (sd and rho fitted on fit-year MLS residuals about blend40_e10, k = 1.0) judged on
independent NDACC lidar T (7 sites, E12a loader), same oracle 34 km knot. Also writes the spread bundle the api reads.

Rule (set before): DEV 2022-23 lidar 36-70 km fair CRPS of the 20-member layer beats no spread with paired bootstrap CI < 0,
and spread / skill in every lidar band 36-50 / 50-60 / 60-70 km is in 0.7-1.3 (wider than E13a: lidar noise differs
from MLS noise, which is inside the fitted sd). Lidar fit years 2016-21 are printed too, not used to pick anything.

    PYTHONPATH=. python scripts/global/e13b_upper_T_spread_lidar.py --test
    PYTHONPATH=. python scripts/global/e13b_upper_T_spread_lidar.py --bundle-out models/global/upper_T_spread_v1
"""
import argparse
import importlib.util
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
K = 1.0                                                          # E13a pick on fit odd years
NMEM = 20


def _mod(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, name + ".py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


S = _mod("e13a_upper_T_spread")
F = _mod("e12f_mls_clim_vs_lidar")
A, E = F.A, S.E
NZ = A.Z.size
assert np.allclose(E.Z[:NZ], A.Z)


def score(rows, meta, sd, rho, rng):
    cr, c0, sp, se = [], [], [], []
    for (g, mu), (s, b) in zip(rows, meta):
        ok = np.isfinite(g)
        ens = mu + K * sd[s, b, :NZ] * S.ar1(NMEM, NZ, rho[s, b], rng)
        cr.append(np.where(ok, S.crps_fair(ens, np.nan_to_num(g)), np.nan))
        c0.append(np.where(ok, np.abs(mu - g), np.nan))
        sp.append(np.where(ok, ens.std(0, ddof=1), np.nan))
        se.append(np.where(ok, (ens.mean(0) - g) ** 2, np.nan))
    cr, c0, sp, se = map(np.array, (cr, c0, sp, se))
    out = {}
    for lo, hi in A.BANDS[:3] + (A.SEL_BAND,):
        k = (A.Z > lo - 1) & (A.Z < hi + 1) & (A.Z > A.ZK)
        with np.errstate(invalid="ignore"):
            a, b = np.nanmean(cr[:, k], 1), np.nanmean(c0[:, k], 1)
        ok = np.isfinite(a) & np.isfinite(b)
        d = (a - b)[ok]
        out[f"{lo / 1000:.0f}-{hi / 1000:.0f}"] = {
            "crps": float(np.nanmean(cr[:, k])), "crps_nospread": float(np.nanmean(c0[:, k])),
            "ss": float(np.nanmean(sp[:, k]) / np.sqrt(np.nanmean(se[:, k]))), "n": int(ok.sum()),
            "ci95": list(S.boot_ci(d)) if d.size else [None, None]}
    return out


def selftest():
    S.selftest()
    rng = np.random.default_rng(1)
    nb = len(S.LAT_B) - 1
    sd = np.ones((4, nb, E.Z.size)); sd[:, :, 0] = 0
    rows = [(np.r_[np.nan, rng.standard_normal(NZ - 1)], np.zeros(NZ)) for _ in range(300)]
    sc = score(rows, [(1, 5)] * 300, sd, np.full((4, nb), 0.5), rng)["36-70"]
    assert sc["crps"] < sc["crps_nospread"] and 0.85 < sc["ss"] < 1.15 and sc["ci95"][1] < 0, sc
    print("e13b selftest ok")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--src", default="data/raw/sat_d8/mls")
    ap.add_argument("--lidar", default="data/raw/ndacc_lidar_T.npz")
    ap.add_argument("--clim", default="data/kit/v3/e12/e12e_mls_v3_clim.npz")
    ap.add_argument("--out", default="data/kit/v3/e13/e13b_T_spread_lidar_v1.json")
    ap.add_argument("--bundle-out", default=None, help="write upper_T_spread.npz here (new dir only)")
    ap.add_argument("--test", action="store_true")
    a = ap.parse_args()
    selftest()
    if a.test:
        return
    if os.path.exists(a.out):
        sys.exit(f"{a.out} exists; pick a new tag")
    if a.bundle_out and os.path.exists(a.bundle_out):
        sys.exit(f"{a.bundle_out} exists; pick a new tag")
    cz = np.load(a.clim)
    assert int(cz["fit_years"][1]) <= 2021
    C, zc = cz["T"].astype(float), cz["z_m"].astype(float)
    from tempest.output.upper_msis import column
    fit = S.residuals(E.load(a.src, E.FIT, 20, seed=21), C, lambda z, la, lo, t: column(z, la, lo, t))
    sd, rho = S.fit_spread(fit)
    print(f"spread fitted on {len(fit)} fit-year MLS profiles", flush=True)
    if a.bundle_out:
        os.makedirs(a.bundle_out)
        np.savez(os.path.join(a.bundle_out, "upper_T_spread.npz"), sd=sd.astype(np.float32), rho=rho.astype(np.float32),
                 lat_b=S.LAT_B, z_m=E.Z, k=np.float32(K), season_of_month=S.SEASON,
                 fit_years=np.array(E.FIT), source=np.array("E13a: fit-year Aura MLS v5 T residual about blend40_e10, oracle 34 km knot"))
        print(f"wrote {a.bundle_out}/upper_T_spread.npz", flush=True)
    lid = A.load_lidar(a.lidar)
    rng = np.random.default_rng(13)
    res = {"k": K, "nmem": NMEM}
    for tag, yrs in (("fit", A.FIT), ("dev", A.DEV)):
        sel = np.flatnonzero((lid["year"] >= yrs[0]) & (lid["year"] <= yrs[1]))
        rows, meta = [], []
        for i in sel:                                          # same screen as F.run, keeping the site's season / band
            g = A.on_grid(lid["z"][lid["s"][i]:lid["e"][i]], lid["T"][lid["s"][i]:lid["e"][i]])
            tk = g[A.Z == A.ZK][0]
            la, lo = lid["lat"][i], lid["lon"][i]
            if not np.isfinite(tk) or np.isfinite(g[1:]).sum() < 5 or not (np.isfinite(la) and np.isfinite(lo)):
                continue
            t = lid["time"][i].astype("datetime64[s]")
            m = int(t.astype("datetime64[M]").astype(int) % 12)
            cT = F.clim_on_a(C, zc, m, float(la))
            if not np.isfinite(cT).all():
                continue
            mu = F.candidates(tk, column(A.Z, la, lo, t, None)["T"], cT)["blend40_e10"]
            g[A.Z == A.ZK] = np.nan
            rows.append((g, mu)); meta.append((int(S.SEASON[m]), S.band(float(la))))
        res[tag] = score(rows, meta, sd, rho, rng)
        for nm, b in res[tag].items():
            print(f"lidar {tag} {nm} km: crps {b['crps']:.3f} vs no spread {b['crps_nospread']:.3f} CI {b['ci95']} "
                  f"ss {b['ss']:.2f} n {b['n']}", flush=True)
    dv = res["dev"]
    ok = dv["36-70"]["ci95"][1] is not None and dv["36-70"]["ci95"][1] < 0
    ok &= all(0.7 <= dv[b]["ss"] <= 1.3 for b in ("36-50", "50-60", "60-70"))
    res["verdict"] = "PASS" if ok else "FAIL"
    print(f"E13b lidar: {res['verdict']}")
    with open(a.out, "w") as f:
        json.dump(res, f, indent=1)
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
