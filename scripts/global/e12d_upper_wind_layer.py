"""V3 E12d (0q4): 34-80 km wind layer candidates vs MLS v5 balance winds (truth checked against WIRA-C in 0q3).

Points: every 5 deg band with balance winds (|lat| >= 15) x 12 longitudes, every MLS day. The 34 km wind of the same day
is the knot (an oracle, as in E12a: the balloon top wind stands in for it at run time).
Candidates for u, v on 36-80 km:
  zero        no wind
  held        knot wind held constant (the shipped V3 behaviour above the 34 km model top)
  clim        fit-year (<= 2021) month x band climatology of the balance-wind Fourier coefficients (waves 0-2)
  clim_off    clim + (knot - clim(34)) at every height
  clim_eH     clim + (knot - clim(34)) * exp(-(z - 34) / H), H = 5, 10, 15, 20, 30 km
Pick on fit years (selection band 36-80 km, mean of u and v MAE), report DEV 2022-23. Bands 36-50 / 50-60 / 60-70 / 70-80 km.
Years after 2023 are refused.

Run: python -I scripts/global/e12d_upper_wind_layer.py --bal <balance npz> [<more npz> ...] [--out ...json]
     python -I scripts/global/e12d_upper_wind_layer.py --test
"""
import argparse
import json
import os
import sys

import numpy as np

ZK = 34.0
ZG = np.arange(36.0, 80.1, 2.0)
HS = (5.0, 10.0, 15.0, 20.0, 30.0)   # v1; v2 adds 40 / 60 km (--hs)
BANDS = ((36, 50), (50, 60), (60, 70), (70, 80))
FIT = (2004, 2021)
DEV = (2022, 2023)
LONS = np.deg2rad(np.arange(0.0, 360.0, 30.0))
BASIS = np.stack([np.ones_like(LONS), np.cos(LONS), np.sin(LONS), np.cos(2 * LONS), np.sin(2 * LONS)], -1)  # (12, 5)


def month_of(yyyyddd):
    y, d = divmod(int(yyyyddd), 1000)
    return int((np.datetime64(f"{y}-01-01") + np.timedelta64(d - 1, "D")).astype("datetime64[M]").astype(int) % 12)


def interp_z(z, x, zt):
    """z, x: (nlev,) -> values at zt (NaN outside or where missing)."""
    o = np.isfinite(z) & np.isfinite(x)
    if o.sum() < 3:
        return np.full(np.shape(zt), np.nan)
    s = np.argsort(z[o])
    return np.interp(zt, z[o][s], x[o][s], left=np.nan, right=np.nan)


def day_profiles(uc, vc, zk):
    """uc, vc: (nlev, nlat, 5), zk: (nlev, nlat) -> u, v on [ZK] + ZG: (nlat, 12, 1 + nZ)."""
    zt = np.concatenate([[ZK], ZG])
    nlat = uc.shape[1]
    U = np.full((nlat, len(LONS), len(zt)), np.nan)
    V = np.full_like(U, np.nan)
    for j in range(nlat):
        cu = np.array([interp_z(zk[:, j], uc[:, j, k], zt) for k in range(5)])   # (5, nz)
        cv = np.array([interp_z(zk[:, j], vc[:, j, k], zt) for k in range(5)])
        U[j] = BASIS @ cu
        V[j] = BASIS @ cv
    return U, V


def build(B, years):
    keep = [i for i, d in enumerate(B["day"]) if years[0] <= int(d) // 1000 <= years[1] and int(d) // 1000 <= 2023]
    U, V, M = [], [], []
    for i in keep:
        u, v = day_profiles(B["uc"][i].astype(float), B["vc"][i].astype(float), B["z_km"][i].astype(float))
        U.append(u); V.append(v); M.append(month_of(B["day"][i]))
    return np.array(U), np.array(V), np.array(M, int)


def climatology(U, M):
    C = np.full((12,) + U.shape[1:], np.nan)
    for m in range(12):
        o = M == m
        if o.sum() >= 3:
            C[m] = np.nanmean(U[o], 0)
    return C


def candidates(X, M, C):
    knot = X[..., :1]
    c = C[M]
    off = knot - c[..., :1]
    dz = (ZG - ZK)[None, None, None, :]
    out = {"zero": np.zeros_like(X[..., 1:]), "held": np.broadcast_to(knot, X[..., 1:].shape),
           "clim": c[..., 1:], "clim_off": c[..., 1:] + off}
    for H in HS:
        out[f"clim_e{H:g}"] = c[..., 1:] + off * np.exp(-dz / H)
    return out


def score(U, V, M, CU, CV):
    res = {}
    PU, PV = candidates(U, M, CU), candidates(V, M, CV)
    ok = np.isfinite(U[..., 1:]) & np.isfinite(V[..., 1:]) & np.isfinite(U[..., :1]) & np.isfinite(PU["clim"]) & np.isfinite(PV["clim"])
    for nm in PU:
        r = {}
        for c, P, X in (("u", PU, U), ("v", PV, V)):
            e = np.abs(P[nm] - X[..., 1:])
            for lo, hi in BANDS + ((36, 80),):
                b = (ZG >= lo) & (ZG <= hi if hi == 80 else ZG < hi)
                g = ok[..., b]
                r[f"{c}_{lo}-{hi}"] = float(np.mean(e[..., b][g])) if g.any() else None
        r["sel"] = 0.5 * (r["u_36-80"] + r["v_36-80"])
        res[nm] = r
    return res


def selftest():
    # synthetic: truth = clim + anomaly that decays with an e-fold of 10 km above 34 km -> clim_e10 must be best
    rng = np.random.default_rng(3)
    nday, nlat = 240, 4
    M = np.arange(nday) % 12
    zt = np.concatenate([[ZK], ZG])
    base = 20 * np.sin(2 * np.pi * M / 12)[:, None, None, None] * (zt / 50.0)[None, None, None, :]
    anom = rng.normal(0, 10, (nday, nlat, len(LONS), 1)) * np.exp(-(zt - ZK) / 10.0)
    U = np.broadcast_to(base, (nday, nlat, len(LONS), len(zt))) + anom
    V = U * 0.3
    CU, CV = climatology(U, M), climatology(V, M)
    s = score(U, V, M, CU, CV)
    best = min(s, key=lambda k: s[k]["sel"])
    assert best in ("clim_e10", "clim_e5", "clim_e15"), (best, {k: round(v["sel"], 2) for k, v in s.items()})
    assert s["held"]["sel"] > s["clim_e10"]["sel"] and s["zero"]["sel"] > s["clim"]["sel"]
    assert month_of(2022001) == 0 and month_of(2022335) == 11
    # day_profiles: a pure wave-0 coefficient comes back the same at every longitude
    uc = np.zeros((5, 1, 5)); uc[:, 0, 0] = 7.0
    zk = np.linspace(20, 90, 5)[:, None]
    u, v = day_profiles(uc, uc * 0, zk)
    assert np.allclose(u, 7.0) and np.allclose(v, 0.0)
    print("selftest ok")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bal", nargs="+", default=["data/kit/v3/d8/balance_wind_v1.npz"])
    ap.add_argument("--out", default="data/kit/v3/e12/e12d_wind_v1.json")
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--hs", type=float, nargs="+", default=None, help="e-fold heights km (default HS)")
    a = ap.parse_args()
    if a.hs:
        global HS
        HS = tuple(a.hs)
    if a.test:
        selftest()
        return
    if os.path.exists(a.out):
        sys.exit(f"{a.out} exists; pick a new tag")
    parts = [dict(np.load(f, allow_pickle=False)) for f in a.bal]
    B = {k: np.concatenate([q[k] for q in parts]) for k in ("day", "uc", "vc", "z_km")}
    B["lat"] = parts[0]["lat"]
    assert all(np.array_equal(q["lat"], B["lat"]) and np.array_equal(q["p_hpa"], parts[0]["p_hpa"]) for q in parts)
    if int(np.max(B["day"])) // 1000 > 2023:
        sys.exit("balance file holds days after 2023; refusing")
    FU, FV, FM = build(B, FIT)
    DU, DV, DM = build(B, DEV)
    print(f"fit days {len(FM)}, dev days {len(DM)}", flush=True)
    if len(DM) == 0:
        sys.exit("no DEV days")
    CU, CV = climatology(FU, FM), climatology(FV, FM)
    sf = score(FU, FV, FM, CU, CV)
    sd = score(DU, DV, DM, CU, CV)
    pick = min((k for k in sf if k not in ("zero",)), key=lambda k: sf[k]["sel"])
    for nm in sf:
        print(f"{nm:10s} fit sel {sf[nm]['sel']:5.2f}  DEV sel {sd[nm]['sel']:5.2f}  DEV u " +
              " ".join(f"{sd[nm][f'u_{lo}-{hi}']:5.1f}" for lo, hi in BANDS) + "  v " +
              " ".join(f"{sd[nm][f'v_{lo}-{hi}']:5.1f}" for lo, hi in BANDS), flush=True)
    print(f"pick (fit) {pick}: DEV {sd[pick]['sel']:.2f} vs held {sd['held']['sel']:.2f}")
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    with open(a.out, "w") as f:
        json.dump(dict(fit_days=len(FM), dev_days=len(DM), pick=pick, fit=sf, dev=sd), f, indent=1)
    np.savez_compressed(a.out.replace(".json", "_clim.npz"), z_km=np.concatenate([[ZK], ZG]), lat=B["lat"],
                        lon_deg=np.rad2deg(LONS), u=CU, v=CV, fit_years=np.array(FIT))
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
