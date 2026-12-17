"""V3 E12f (0q5 check): the E12e fit-year MLS T climatology (+ 34 km knot offset e-fold) vs NDACC lidar (independent truth).

E12e scored the MLS climatology against MLS itself, so an MLS instrument bias cannot show there. This re-scores the
climatology candidates against the E12a lidar profiles (7 NDACC sites), with the same oracle 34 km knot,
next to the shipped msis_e10 (0q1). Pick on lidar fit years 2016-2021, confirm on DEV 2022-23.

Run: PYTHONPATH=. python scripts/global/e12f_mls_clim_vs_lidar.py [--clim data/kit/v3/e12/e12e_mls_v2_clim.npz]
     PYTHONPATH=. python scripts/global/e12f_mls_clim_vs_lidar.py --test
"""
import argparse
import importlib.util
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
HS = (5_000.0, 10_000.0, 15_000.0, 20_000.0, 30_000.0)
BLEND_W = (0.3, 0.4, 0.5, 0.6, 0.7)   # weight on the MLS climatology (1 - w on MSIS)


def _mod(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, name + ".py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


A = _mod("e12a_upper_T_lidar")
E = _mod("e12e_upper_T_mls")


def clim_on_a(C, zc, m, la):
    """Climatology (month m, lat la) on the E12a grid A.Z."""
    return np.interp(A.Z, zc, E.clim_at(C, m, la))


def candidates(tk, msis_T, clim_T):
    i0 = int(np.flatnonzero(A.Z == A.ZK)[0])
    dz = A.Z - A.ZK
    om, oc = tk - msis_T[i0], tk - clim_T[i0]
    c = {"msis_e10": msis_T + om * np.exp(-dz / 10_000.0), "clim_raw": clim_T}
    for H in HS:
        c[f"clim_e{int(H / 1000)}"] = clim_T + oc * np.exp(-dz / H)
    # blend: half MSIS half climatology (hedge against an MLS mesosphere bias)
    for w in BLEND_W:
        b = (1 - w) * msis_T + w * clim_T
        for H in (10_000.0, 15_000.0):
            c[f"blend{int(round(w * 100))}_e{int(H / 1000)}"] = b + (tk - b[i0]) * np.exp(-dz / H)
    return c


def run(lid, years, msis_col, C, zc):
    rows = []
    sel = np.flatnonzero((lid["year"] >= years[0]) & (lid["year"] <= years[1]))
    for i in sel:
        g = A.on_grid(lid["z"][lid["s"][i]:lid["e"][i]], lid["T"][lid["s"][i]:lid["e"][i]])
        tk = g[A.Z == A.ZK][0]
        if not np.isfinite(tk) or np.isfinite(g[1:]).sum() < 5 or not (np.isfinite(lid["lat"][i]) and np.isfinite(lid["lon"][i])):
            continue
        t = lid["time"][i].astype("datetime64[s]")
        m = int(t.astype("datetime64[M]").astype(int) % 12)
        mT = msis_col(A.Z, lid["lat"][i], lid["lon"][i], t, None)["T"]
        cT = clim_on_a(C, zc, m, float(lid["lat"][i]))
        if not np.isfinite(cT).all():
            continue
        g[A.Z == A.ZK] = np.nan
        rows.append((g, candidates(tk, mT, cT)))
    return rows


def selftest():
    m = np.linspace(235, 250, len(A.Z))
    c = candidates(240.0, m, m + 3)
    i0 = int(np.flatnonzero(A.Z == A.ZK)[0])
    for k, v in c.items():
        if k != "clim_raw":
            assert abs(v[i0] - 240.0) < 1e-9, k
    assert np.allclose(c["clim_raw"], m + 3)
    C = np.full((12, len(E.LAT_E) - 1, len(E.Z)), 250.0)
    assert np.allclose(clim_on_a(C, E.Z, 3, 40.0), 250.0)
    print("selftest ok")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lidar", default="data/raw/ndacc_lidar_T.npz")
    ap.add_argument("--clim", default="data/kit/v3/e12/e12e_mls_v2_clim.npz")
    ap.add_argument("--out", default="data/kit/v3/e12/e12f_v1.json")
    ap.add_argument("--test", action="store_true")
    a = ap.parse_args()
    if a.test:
        selftest()
        return
    if os.path.exists(a.out):
        sys.exit(f"{a.out} exists; pick a new tag")
    cz = np.load(a.clim)
    assert int(cz["fit_years"][1]) <= 2021
    C, zc = cz["T"].astype(float), cz["z_m"].astype(float)
    from tempest.output.upper_msis import column
    lid = A.load_lidar(a.lidar)
    res = {}
    for tag, yrs in (("fit", A.FIT), ("dev", A.DEV)):
        rows = run(lid, yrs, column, C, zc)
        res[tag] = {"n_profiles": len(rows), "years": yrs, "score": A.score(rows)}
        print(f"{tag} {yrs}: {len(rows)} profiles", flush=True)
        for nm, r in res[tag]["score"].items():
            print(f"  {nm:10s} " + "  ".join(f"{b} {v[0]:.2f}/{v[1]:+.2f}" if v[0] is not None else f"{b} -"
                                          for b, v in r.items()), flush=True)
    fit = res["fit"]["score"]
    pick = min(fit, key=lambda k: fit[k]["36-70"][0])
    base = res["dev"]["score"]["msis_e10"]["36-70"][0]
    dv = res["dev"]["score"][pick]["36-70"][0]
    res["choice"] = {"picked_on_fit": pick, "dev_mae_36_70": dv, "dev_mae_shipped_msis_e10": base,
                     "dev_change_pct": 100 * (dv - base) / base}
    print(f"picked on lidar fit years: {pick}; DEV 36-70 km MAE {dv:.2f} vs shipped msis_e10 {base:.2f} "
          f"({res['choice']['dev_change_pct']:+.1f} %)")
    with open(a.out, "w") as f:
        json.dump(res, f, indent=1)
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
