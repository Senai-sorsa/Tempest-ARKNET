"""FR-11 R5-S5 (2026-12-11): nocturnal low-level-jet realism check at ARM SGP C1. Read-only.

DEV nights May-Sep 2022-23 at 04 UTC (the latest hour the climate generator serves). Climate members (n per night,
seed * 100003 + night index: no common random numbers across nights) vs the Doppler-lidar wind profile
(sgpdlprofwind4newsC1.c1, mean of the scans 03:45-04:15 UTC), both on H = 100-2000 m AGL.
LLJ (Bonner-Whiteman 0): max speed >= 10 m/s at <= 1500 m and a drop >= 5 m/s to the minimum above it (to 2000 m).
Pass rule in docs/plans/FINISHING_PLAN.md (FR-11).

  python -E -P -W ignore data/kit/rebuild/fr11_llj.py check
  python -E -P -W ignore data/kit/rebuild/fr11_llj.py run --tag dev
"""
import argparse
import datetime as dt
import glob
import os
import sys

import numpy as np

sys.path.insert(0, os.getcwd())
LAT, LON = 36.605, -97.485
LIDAR = "data/raw/arm_sgp/sgpdlprofwind4newsC1.c1"
H = np.array([100, 150, 200, 300, 500, 750, 1000, 1250, 1500, 2000], float)
HOUR = 4


def llj(s, vmin=10.0, drop=5.0, top=1500.0):
    """s (..., len(H)) speed -> (is_llj, nose height, vmax) per profile."""
    low = H <= top
    i = np.argmax(np.where(low, s, -np.inf), -1)
    vmax = np.take_along_axis(s, i[..., None], -1)[..., 0]
    above = np.where(np.arange(H.size) > i[..., None], s, np.inf).min(-1)
    return (vmax >= vmin) & (vmax - above >= drop), H[i], vmax


def obs(day):
    import xarray as xr
    f = glob.glob(os.path.join(LIDAR, f"*.{day:%Y%m%d}.*.nc"))
    if not f:
        return None
    with xr.open_dataset(f[0]) as d:
        t = d.time.values
        t0 = np.datetime64(f"{day:%Y-%m-%d}T{HOUR:02d}:00")
        k = np.abs(t - t0) <= np.timedelta64(15, "m")
        if not k.any():
            return None
        u, v, z = d.u.values[k], d.v.values[k], d.height.values
    with np.errstate(invalid="ignore"):
        u, v = np.nanmean(u, 0), np.nanmean(v, 0)
    ok = np.isfinite(u) & np.isfinite(v) & (np.hypot(u, v) < 60)
    zz = z[ok]
    if zz.size < 10 or zz.min() > 120 or zz.max() < 2000 or np.max(np.diff(np.r_[zz[zz <= 2050]])) > 300:
        return None
    return np.interp(H, zz, u[ok]), np.interp(H, zz, v[ok])


def members(when, n, seed):
    from tempest_arknet import api
    from tempest.profiles.to_heights import HEIGHTS
    df, _ = api.global_atmosphere(LAT, LON, when, n=n, seed=seed)
    x = df.to_numpy(np.float64)
    nh = len(HEIGHTS)
    idx = [int(np.flatnonzero(HEIGHTS == h)[0]) for h in H]
    return x[:, idx], x[:, [nh + i for i in idx]]


def nights():
    out = []
    for y in (2022, 2023):
        d = dt.date(y, 5, 1)
        while d <= dt.date(y, 9, 30):
            out.append(d)
            d += dt.timedelta(days=1)
    return out


def summary(L_o, L_m, nose_o, nose_m, vx_o, vx_m):
    fo, fm = L_o.mean(), L_m.mean()
    dn = float(np.median(nose_m[L_m]) - np.median(nose_o[L_o])) if L_m.any() and L_o.any() else np.nan
    rv = float(np.median(vx_m[L_m]) / np.median(vx_o[L_o])) if L_m.any() and L_o.any() else np.nan
    return fo, fm, dn, rv


def run(args):
    from tempest.geo.holdout import locked_mask
    assert not bool(np.any(locked_mask(np.array([LAT]), np.array([LON])))), "SGP must not be a holdout"
    days, O = [], []
    for d in nights():
        o = obs(d)
        if o is not None:
            days.append(d)
            O.append(o)
    print(f"valid lidar nights {len(days)} / {len(nights())} (May-Sep 2022-23, {HOUR:02d} UTC, 100-2000 m)", flush=True)
    uo, vo = np.array([o[0] for o in O]), np.array([o[1] for o in O])
    L_o, nose_o, vx_o = llj(np.hypot(uo, vo))
    week = np.array([(d - days[0]).days // 7 for d in days])
    res = {}
    for seed in (0, 1):
        S = []
        for j, d in enumerate(days):
            when = dt.datetime(d.year, d.month, d.day, HOUR, tzinfo=dt.timezone.utc)
            um, vm = members(when, args.n, seed * 100003 + j)
            S.append(np.hypot(um, vm))
        S = np.array(S)                                          # (nights, n, H)
        L_m, nose_m, vx_m = llj(S)
        fo, fm, dn, rv = summary(L_o, L_m.ravel(), nose_o, nose_m.ravel(), vx_o, vx_m.ravel())
        b, uw, rat = np.random.default_rng(11), np.unique(week), []
        for _ in range(2000):
            i = np.concatenate([np.flatnonzero(week == w) for w in b.choice(uw, uw.size)])
            rat.append(L_m[i].mean() / max(L_o[i].mean(), 1e-9))
        ci = np.percentile(rat, [5, 95])
        cells = dict(freq=0.8 <= fm / fo <= 1.25, nose=abs(dn) <= 250, vmax=0.9 <= rv <= 1.1)
        res[seed] = all(cells.values())
        sm, so = S.mean((0, 1)), np.hypot(uo, vo).mean(0)
        print(f"seed {seed}: LLJ freq obs {fo:.3f} members {fm:.3f} ratio {fm / fo:.2f} [90% {ci[0]:.2f}, {ci[1]:.2f}]  "
              f"nose median obs {np.median(nose_o[L_o]):.0f} m members {np.median(nose_m[L_m]):.0f} m (diff {dn:+.0f})  "
              f"Vmax median ratio {rv:.2f}  {cells} -> {'PASS' if res[seed] else 'FAIL'}", flush=True)
        print("   mean speed by height obs/members: " + "  ".join(f"{h:.0f}:{a:.1f}/{c:.1f}" for h, a, c in zip(H, so, sm)), flush=True)
        np.savez(f"data/kit/rebuild/fr11_llj_{args.tag}_s{seed}.npz", S=S, uo=uo, vo=vo, days=np.array(days, "datetime64[D]"))
    print(f"verdict: {'PASS' if res[0] and res[1] else 'FAIL'} (seed-1 twin {'same' if res[0] == res[1] else 'differs'})")


def _check():
    s = np.array([[3, 8, 12, 14, 11, 8, 7, 7, 8, 9],          # jet: 14 at 300 m, min above 7 -> drop 7
                  [3, 5, 7, 9, 11, 12, 13, 14, 15, 16],       # monotonic: no drop
                  [2, 4, 6, 8, 9, 8, 6, 5, 5, 5]], float)     # drop but vmax < 10
    L, nose, vx = llj(s)
    assert L.tolist() == [True, False, False], L
    assert nose[0] == 300 and vx[0] == 14
    assert len(nights()) == 2 * 153
    print("self-check ok")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["check", "run"])
    ap.add_argument("--tag", default="dev")
    ap.add_argument("--n", type=int, default=50)
    a = ap.parse_args()
    _check() if a.cmd == "check" else run(a)
