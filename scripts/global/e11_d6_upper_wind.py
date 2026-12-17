"""V3 E11 (wind part): 36-76 km winds above the 34 km knot vs MERRA-2 D6 days, by latitude band. The question: is the
MLS balance-wind climatology (0q4/0q7 bundle, |lat| < 15 only filled linearly in latitude) beaten near the equator by the
MERRA-2 fit-year climatology (build_d6_clim.py, fit <= 2021)?

Truth: MERRA-2 D6 day files (00Z / 12Z) of the DEV years 2022-23 (and fit days 2019-21 for the e-fold pick), columns
sampled area-weighted (seeded). Knot = the truth at 34 km (oracle, as e12d). Candidates for (u, v) at z > 34 km:
  zero, held (knot value), mls_e30 (served: MLS / TIDI bundle + knot offset e-fold 30 km),
  m2_eH (MERRA-2 clim month x hour x cell + knot offset e-fold H), eq_eH (m2_eH for |lat| <= 15, MLS beyond 25, linear in
  between: the flip candidate).
Score: mean vector-error magnitude (m/s) per latitude band (|lat| < 15, 15-45, >= 45) x height band (36-50, 52-64, 66-76 km).
Caveat: DEV truth is MERRA-2 itself, so m2_* shares the reanalysis' own biases; outside the tropics MLS / WIRA-C (0q3) stay
the independent check, and only the |lat| < 15 band is used for a decision.

Rule (set before): adopt eq (MERRA-2 for the tropics) if its DEV |lat| < 15 error beats mls_e30 in every height band, and
the 15-45 band is not worse by more than 2 %.

    python -I scripts/global/e11_d6_upper_wind.py --test
    python -I scripts/global/e11_d6_upper_wind.py [--clim data/kit/v3/d6/merra2_clim.npz] [--out data/kit/v3/e11/e11_wind_v1.json]
"""
import argparse
import glob
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))

ZK = 34000.0
LAT_BANDS = ((0.0, 15.0), (15.0, 45.0), (45.0, 90.1))
Z_BANDS = ((36000.0, 50000.0), (52000.0, 64000.0), (66000.0, 76000.0))
HS = (10.0, 20.0, 30.0, 60.0)
EQ_TAPER = (15.0, 25.0)
FIT_PICK = (2019, 2021)
DEV = (2022, 2023)
LAST_YEAR = 2023


def relax(clim_z, clim_k, knot, dz, h_km):
    """clim(z) + (knot - clim(z_k)) * exp(-dz / H); H = inf -> constant offset."""
    keep = np.exp(-dz / (h_km * 1000.0)) if np.isfinite(h_km) else np.ones_like(dz)
    return clim_z + (knot - clim_k)[..., None] * keep


def eq_weight(lat):
    """1 at |lat| <= 15, 0 at >= 25, linear between."""
    a, b = EQ_TAPER
    return np.clip((b - np.abs(lat)) / (b - a), 0.0, 1.0)


def band_err(err, lat, z):
    """err (N, Z) vector error magnitude -> {lat band: [mean per z band]}."""
    out = {}
    for lo, hi in LAT_BANDS:
        r = (np.abs(lat) >= lo) & (np.abs(lat) < hi)
        out[f"{lo:g}-{hi:g}"] = [float(np.nanmean(err[r][:, (z >= a) & (z <= b)])) if r.any() else float("nan")
                                 for a, b in Z_BANDS]
    return out


def day_list(src, y0, y1):
    if y1 > LAST_YEAR:
        raise ValueError(f"years after {LAST_YEAR} are refused")
    out = []
    for p in sorted(glob.glob(os.path.join(src, "[12][0-9][0-9][0-9][01][0-9][0-3][0-9].nc4"))):
        y = int(os.path.basename(p)[:4])
        if y0 <= y <= y1:
            out.append(p)
    return out


def load_clim(path):
    with np.load(path, allow_pickle=False) as z:
        if int(z["fit_last"]) > 2021:
            raise ValueError("MERRA-2 climatology is not fit-year only")
        vs = [str(v) for v in z["vars"]]
        iu, iv = vs.index("U"), vs.index("V")
        mean = z["mean"]
        return dict(u=mean[:, :, iu].copy(), v=mean[:, :, iv].copy(), z=z["z"].astype(float), lat=z["lat"].astype(float),
                    lon=z["lon"].astype(float))


def mls_clim(lat, lon, t, zs):
    """Served MLS / TIDI bundle climatology at (lat, lon, t) -> (u, v) on zs and at ZK."""
    import pandas as pd
    from tempest_arknet import api
    f, _ = api._upper_wind_clim(api.LaunchSite("e11", float(lat), float(lon), 0.0), pd.Timestamp(t, tz="UTC"))
    uz, vz = f(zs)
    uk, vk = f(np.array([ZK]))
    return uz, vz, uk[0], vk[0]


def sample_cols(lat_g, n, rng):
    """Area-weighted column indices on the (lat, lon) grid flattened lat-major."""
    nlat = lat_g.size
    w = np.cos(np.deg2rad(lat_g)).clip(1e-3)
    return rng.choice(nlat, n, p=w / w.sum())


def score_days(files, C, per_time, rng, read_day):
    zg = C["z"]
    k = int(np.flatnonzero(np.isclose(zg, ZK))[0])
    hi = zg > ZK
    zs, dz = zg[hi], zg[hi] - ZK
    names = ["zero", "held", "mls_e30"] + [f"m2_e{h:g}" for h in HS] + [f"eq_e{h:g}" for h in HS]
    err = {c: [] for c in names}
    lats = []
    nlon = C["lon"].size
    for p in files:
        b = os.path.basename(p)
        try:
            r, lat_g, lon_g = read_day(p)
        except Exception as e:  # noqa: BLE001 - a truncated file is skipped and logged
            print(f"skip {b}: {type(e).__name__}: {e}", flush=True)
            continue
        y, m, d = int(b[:4]), int(b[4:6]), int(b[6:8])
        vu, vv = 1, 2                                  # build_d6_clim VARS = T, U, V, O3, QV, lnp
        for ti, hour in enumerate((0, 12)):
            jl = sample_cols(lat_g, per_time, rng)
            il = rng.integers(0, nlon, per_time)
            col = jl * nlon + il
            tu, tv = r[ti, vu][:, col].T, r[ti, vv][:, col].T          # (n, Z)
            ok = np.isfinite(tu).all(1) & np.isfinite(tv).all(1)
            col, jl, il, tu, tv = col[ok], jl[ok], il[ok], tu[ok], tv[ok]
            lat, lon = lat_g[jl], lon_g[il]
            ku, kv = tu[:, k], tv[:, k]
            Tu, Tv = tu[:, hi], tv[:, hi]
            cu, cv = C["u"][m - 1, ti][:, col].T.astype(float), C["v"][m - 1, ti][:, col].T.astype(float)
            mz = [mls_clim(a, o, np.datetime64(f"{y:04d}-{m:02d}-{d:02d}T{hour:02d}:00"), zs) for a, o in zip(lat, lon)]
            mu = np.array([q[0] for q in mz]); mv = np.array([q[1] for q in mz])
            muk = np.array([q[2] for q in mz]); mvk = np.array([q[3] for q in mz])
            pu_m, pv_m = relax(mu, muk, ku, dz, 30.0), relax(mv, mvk, kv, dz, 30.0)
            cand = {"zero": (0 * Tu, 0 * Tv), "held": (np.repeat(ku[:, None], hi.sum(), 1), np.repeat(kv[:, None], hi.sum(), 1)),
                    "mls_e30": (pu_m, pv_m)}
            we = eq_weight(lat)[:, None]
            for h in HS:
                pu, pv = relax(cu[:, hi], cu[:, k], ku, dz, h), relax(cv[:, hi], cv[:, k], kv, dz, h)
                cand[f"m2_e{h:g}"] = (pu, pv)
                cand[f"eq_e{h:g}"] = (we * pu + (1 - we) * pu_m, we * pv + (1 - we) * pv_m)
            for c, (pu, pv) in cand.items():
                err[c].append(np.hypot(pu - Tu, pv - Tv))
            lats.append(lat)
        print(f"{b}: {sum(len(x) for x in lats)} columns", flush=True)
    lat = np.concatenate(lats)
    return {c: band_err(np.concatenate(e), lat, zs) for c, e in err.items()}, int(lat.size)


def selftest():
    dz = np.array([0.0, 10000.0, 1e9])
    r = relax(np.array([[5.0, 5.0, 5.0]]), np.array([3.0]), np.array([7.0]), dz, 10.0)
    assert np.allclose(r, [[9.0, 5.0 + 4.0 * np.exp(-1.0), 5.0]]), r
    assert np.allclose(relax(np.array([[5.0]]), np.array([3.0]), np.array([7.0]), np.array([5e4]), np.inf), [[9.0]])
    assert np.allclose(eq_weight(np.array([0.0, -15.0, 20.0, 25.0, -60.0])), [1, 1, 0.5, 0, 0])
    err = np.array([[1.0, 2.0, 3.0], [10.0, 20.0, 30.0]])
    b = band_err(err, np.array([5.0, -50.0]), np.array([36000.0, 60000.0, 70000.0]))
    assert b["0-15"] == [1.0, 2.0, 3.0] and b["45-90.1"] == [10.0, 20.0, 30.0] and np.isnan(b["15-45"][0])
    try:
        day_list(".", 2022, 2024)
        raise AssertionError("2024 must be refused")
    except ValueError:
        pass
    print("selftest ok")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--src", default="data/raw/merra2_d6")
    ap.add_argument("--clim", default="data/kit/v3/d6/merra2_clim.npz")
    ap.add_argument("--out", default="data/kit/v3/e11/e11_wind_v1.json")
    ap.add_argument("--per-time", type=int, default=150)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--test", action="store_true")
    a = ap.parse_args()
    selftest()
    if a.test:
        return
    if os.path.exists(a.out):
        sys.exit(f"{a.out} exists; pass a new --out")
    from build_d6_clim import read_day
    C = load_clim(a.clim)
    rng = np.random.default_rng(a.seed)
    res = {}
    for tag, (y0, y1) in (("fit", FIT_PICK), ("dev", DEV)):
        files = day_list(a.src, y0, y1)
        if not files:
            sys.exit(f"no {tag} day files {y0}-{y1}")
        res[tag], n = score_days(files, C, a.per_time, rng, read_day)
        res[f"n_{tag}"] = n
    tro = lambda s, c: float(np.mean(res[s][c]["0-15"]))
    pick = min((c for c in res["fit"] if c.startswith("eq_")), key=lambda c: tro("fit", c))
    eq_d, mls_d = res["dev"][pick]["0-15"], res["dev"]["mls_e30"]["0-15"]
    mid_d, mid_m = np.mean(res["dev"][pick]["15-45"]), np.mean(res["dev"]["mls_e30"]["15-45"])
    ok = all(e < m for e, m in zip(eq_d, mls_d)) and mid_d <= 1.02 * mid_m
    res.update(pick=pick, verdict="PASS" if ok else "FAIL")
    for c in res["dev"]:
        print(f"{c:9s} fit tropics {tro('fit', c):6.2f}  DEV " +
              "  ".join(f"{k} " + " ".join(f"{x:5.1f}" for x in v) for k, v in res["dev"][c].items()), flush=True)
    print(f"pick (fit tropics) {pick}: DEV |lat|<15 {eq_d} vs mls_e30 {mls_d}; 15-45 {mid_d:.2f} vs {mid_m:.2f} -> {res['verdict']}")
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    with open(a.out, "w") as f:
        json.dump(res, f, indent=1)
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
