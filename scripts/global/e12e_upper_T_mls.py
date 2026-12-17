"""V3 E12e (0q5): 34-80 km temperature layer candidates vs Aura MLS v5 T (data/raw/sat_d8/mls/<yyyy>_<ddd>.npz), global.

As E12a (NDACC lidar, 7 sites) but over the whole globe: oracle knot = MLS T at 34 km, then
  msis_raw       NRLMSIS 2.1, no offset
  msis_off       MSIS + constant knot offset (pre-0q1 default)
  msis_eH        MSIS + offset * exp(-(z - 34 km) / H)       (0q1 default: H = 10 km)
  clim_raw       fit-year MLS climatology (month x 5 deg band x 2 km, years <= 2021), no offset
  clim_eH        climatology + offset * exp(-dz / H), H also inf (offset kept)
H picked per family on fit days (2004-2021), confirmed on DEV 2022-23; days after 2023 are never read.
MLS T is a ~4-8 km-resolution retrieval: this scores the smooth layer, not gravity waves.
The climatology is written next to the json (<out>_clim.npz) for a later runtime bundle.

Run: PYTHONPATH=. python scripts/global/e12e_upper_T_mls.py [--per-day 200] [--out data/kit/v3/e12/e12e_mls_v1.json]
     PYTHONPATH=. python scripts/global/e12e_upper_T_mls.py --test
"""
import argparse
import glob
import json
import os
import sys

import numpy as np

Z = np.arange(34_000.0, 80_000.0 + 1, 2_000.0)
ZK = 34_000.0
HS = (5_000.0, 10_000.0, 20_000.0, 30_000.0, 50_000.0)
BLEND_W = (0.3, 0.4, 0.5, 0.6, 0.7)
FIT = (2004, 2021)
DEV = (2022, 2023)
LAT_E = np.arange(-90.0, 90.1, 5.0)
BANDS = ((36_000.0, 50_000.0), (50_000.0, 60_000.0), (60_000.0, 70_000.0), (70_000.0, 80_000.0))
SEL = (36_000.0, 80_000.0)
R_GEOID = 6356766.0
TAI93 = np.datetime64("1993-01-01T00:00:00", "s")


def screen(d):
    """MLS v5 T / GPH data-quality mask (as build_d8_balance_wind.screen)."""
    ok = (d["gph_status"] % 2 == 0) & (d["gph_quality"] > 0.7)
    ok &= (d["status"] % 2 == 0) & (d["convergence"] < 1.03)
    return ok & np.isfinite(d["lat"]) & np.isfinite(d["lon"])


def on_grid(gph, T, prec):
    """One profile (geopotential m, K, precision K) -> T on Z (NaN outside, bad precision or out of range)."""
    z = R_GEOID * gph / (R_GEOID - gph)
    ok = np.isfinite(z) & np.isfinite(T) & (prec > 0) & (T > 120) & (T < 360)
    if ok.sum() < 5:
        return np.full(len(Z), np.nan)
    o = np.argsort(z[ok])
    return np.interp(Z, z[ok][o], T[ok][o], left=np.nan, right=np.nan)


def day_info(path):
    b = os.path.basename(path)[:-4]
    y, d = int(b[:4]), int(b[5:8])
    return y, d, int((np.datetime64(f"{y}-01-01") + np.timedelta64(d - 1, "D")).astype("datetime64[M]").astype(int) % 12)


def load(src, years, per_day, seed=5):
    """-> list of (year, month, lat, lon, time, T on Z) for screened profiles, per_day random per file."""
    rng = np.random.default_rng(seed)
    out = []
    for f in sorted(glob.glob(os.path.join(src, "*.npz"))):
        y, _, m = day_info(f)
        if not (years[0] <= y <= years[1]) or y > 2023:
            continue
        z = np.load(f, allow_pickle=False)
        if "T" not in z.files:
            continue
        d = {k: z[k] for k in z.files}                                      # decompress each array once
        idx = np.flatnonzero(screen(d))
        if len(idx) > per_day:
            idx = np.sort(rng.choice(idx, per_day, replace=False))
        for i in idx:
            g = on_grid(d["gph_m"][i].astype(float), d["T"][i].astype(float), d["T_prec"][i].astype(float))
            if np.isfinite(g[0]) and np.isfinite(g[1:]).sum() >= 10:
                t = TAI93 + np.timedelta64(int(d["time_tai93"][i]), "s")
                out.append((y, m, float(d["lat"][i]), float(d["lon"][i]), t, g))
    return out


def build_clim(rows):
    """Month x 5 deg band x Z mean T (cells with < 30 profiles NaN, then filled in latitude)."""
    nb = len(LAT_E) - 1
    S = np.zeros((12, nb, len(Z))); N = np.zeros((12, nb, len(Z)))
    for y, m, la, _lo, _t, g in rows:
        if y > 2021:
            raise ValueError("climatology must use fit years only")
        j = min(int((la + 90.0) // 5.0), nb - 1)
        ok = np.isfinite(g)
        S[m, j, ok] += g[ok]; N[m, j, ok] += 1
    with np.errstate(invalid="ignore"):
        C = np.where(N >= 30, S / np.maximum(N, 1), np.nan)
    lat_c = 0.5 * (LAT_E[1:] + LAT_E[:-1])
    for m in range(12):
        for k in range(len(Z)):
            x = C[m, :, k]
            g = np.isfinite(x)
            if 2 <= g.sum() < nb:
                C[m, :, k] = np.interp(lat_c, lat_c[g], x[g])
    return C, N


def clim_at(C, m, la):
    lat_c = 0.5 * (LAT_E[1:] + LAT_E[:-1])
    j = np.clip(np.searchsorted(lat_c, la) - 1, 0, len(lat_c) - 2)
    w = np.clip((la - lat_c[j]) / (lat_c[j + 1] - lat_c[j]), 0, 1)
    return (1 - w) * C[m, j] + w * C[m, j + 1]


def candidates(tk, msis_T, clim_T):
    dz = Z - ZK
    om, oc = tk - msis_T[0], tk - clim_T[0]
    c = {"msis_raw": msis_T, "msis_off": msis_T + om, "clim_raw": clim_T, "clim_einf": clim_T + oc}
    for H in HS:
        c[f"msis_e{int(H / 1000)}"] = msis_T + om * np.exp(-dz / H)
        c[f"clim_e{int(H / 1000)}"] = clim_T + oc * np.exp(-dz / H)
    for w in BLEND_W:                                                     # MSIS / MLS-climatology blend (E12f: MLS cold vs lidar)
        b = (1 - w) * msis_T + w * clim_T
        for H in (10_000.0, 15_000.0):
            c[f"blend{int(round(w * 100))}_e{int(H / 1000)}"] = b + (tk - b[0]) * np.exp(-dz / H)
    return c


def score(rows, C, msis_col):
    acc = {}
    for _y, m, la, lo, t, g in rows:
        mT = msis_col(Z, la, lo, t)["T"]
        c = candidates(g[0], mT, clim_at(C, m, la))
        for nm, p in c.items():
            e = p[1:] - g[1:]
            a = acc.setdefault(nm, [[] for _ in range(len(BANDS) + 1)])
            for b, (lo_, hi_) in enumerate(BANDS + (SEL,)):
                k = (Z[1:] > lo_ - 1) & (Z[1:] < hi_ + 1) & np.isfinite(e)
                a[b].append(e[k])
    out = {}
    for nm, a in acc.items():
        r = {}
        for b, (lo_, hi_) in enumerate(BANDS + (SEL,)):
            e = np.concatenate(a[b]) if a[b] else np.array([])
            r[f"{lo_ / 1000:.0f}-{hi_ / 1000:.0f}"] = (float(np.mean(np.abs(e))) if len(e) else None,
                                                     float(np.mean(e)) if len(e) else None, int(len(e)))
        out[nm] = r
    return out


def pick(fit, family):
    key = f"{SEL[0] / 1000:.0f}-{SEL[1] / 1000:.0f}"
    names = [n for n in fit if n.startswith(family)]
    return min(names, key=lambda n: fit[n][key][0])


def selftest():
    # profile T = 250 + 0.5 lat on Z, clim from it reproduces; offset e-fold algebra
    rows = [(2010, 0, la, 0.0, np.datetime64("2010-01-05"), np.full(len(Z), 250.0 + 0.5 * la))
            for la in np.repeat(np.arange(-87.5, 88, 5.0), 30)]
    C, N = build_clim(rows)
    assert np.allclose(clim_at(C, 0, 42.5), 250 + 0.5 * 42.5) and np.isnan(C[1]).all()
    try:
        build_clim([(2022,) + rows[0][1:]])
        raise AssertionError("DEV day used in climatology")
    except ValueError:
        pass
    m = np.full(len(Z), 240.0)
    c = candidates(250.0, m, m)
    assert np.isclose(c["msis_e10"][0], 250) and np.isclose(c["msis_e10"][5], 240 + 10 * np.exp(-1.0))
    assert np.allclose(c["clim_einf"], 250) and np.allclose(c["msis_raw"], 240)
    g = on_grid(np.array([30e3, 40e3, 50e3, 60e3, 70e3, 80e3, 90e3]), np.full(7, 250.0), np.ones(7))
    assert np.allclose(g, 250)
    fake = lambda z, la, lo, t: {"T": np.full(len(z), 250.0 + 0.5 * la)}   # noqa: E731
    s = score(rows[:60], C, fake)
    assert s["clim_raw"]["36-80"][0] < 1e-9 and s["msis_raw"]["36-80"][0] < 1e-9
    assert pick(s, "msis") in s
    print("selftest ok")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default="data/raw/sat_d8/mls")
    ap.add_argument("--per-day", type=int, default=200)
    ap.add_argument("--out", default="data/kit/v3/e12/e12e_mls_v1.json")
    ap.add_argument("--test", action="store_true")
    a = ap.parse_args()
    if a.test:
        selftest()
        return
    if os.path.exists(a.out):
        sys.exit(f"{a.out} exists; pick a new tag")
    from tempest.output import upper_msis as um
    msis_col = lambda z, la, lo, t: um.column(z, la, lo, t)                 # noqa: E731  "mean" space weather preset
    fit = load(a.src, FIT, a.per_day)
    dev = load(a.src, DEV, a.per_day)
    print(f"profiles fit {len(fit)}, dev {len(dev)}", flush=True)
    C, N = build_clim(fit)
    sf = score(fit, C, msis_col)
    sd = score(dev, C, msis_col)
    key = f"{SEL[0] / 1000:.0f}-{SEL[1] / 1000:.0f}"
    for nm in sf:
        print(f"{nm:10s} fit {sf[nm][key][0]:6.2f}  DEV {sd[nm][key][0]:6.2f}  DEV bands "
              + " ".join(f"{sd[nm][f'{lo / 1000:.0f}-{hi / 1000:.0f}'][0]:5.2f} ({sd[nm][f'{lo / 1000:.0f}-{hi / 1000:.0f}'][1]:+.2f})"
                         for lo, hi in BANDS), flush=True)
    pm, pc = pick(sf, "msis"), pick(sf, "clim")
    best = pm if sf[pm][key][0] <= sf[pc][key][0] else pc
    print(f"pick (fit): msis family {pm}, clim family {pc}, overall {best}: DEV {sd[best][key][0]:.2f} vs msis_e10 {sd['msis_e10'][key][0]:.2f}")
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    json.dump(dict(fit=sf, dev=sd, pick_msis=pm, pick_clim=pc, pick=best, n_fit=len(fit), n_dev=len(dev),
                   per_day=a.per_day), open(a.out, "w"), indent=1)
    np.savez_compressed(a.out[:-5] + "_clim.npz", z_m=Z, lat_edges=LAT_E, T=C.astype(np.float32), n=N.astype(np.int32),
                        fit_years=np.array(FIT))
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
