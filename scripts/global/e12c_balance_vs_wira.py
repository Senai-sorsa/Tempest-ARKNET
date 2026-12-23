"""V3 E12c (0q3): MLS v5 balance winds (build_d8_balance_wind.py) vs WIRA-C microwave wind radiometer (D32), 35-75 km.

WIRA-C (Hagen et al. 2018): Maido 2017 Apr-Jun (21 S) and ALOMAR 2018 Sep-Nov (69 N); both are fit years, so this is an
outside check of the method, not a DEV score. For each MLS day (1st / 11th / 21st) inside a WIRA period the WIRA profiles
centred on that day (tides average out over the day) are averaged and compared with the balance wind at the site:
  zero        no wind
  bal_zonal   gradient-wind zonal mean only (wave 0)
  bal_full    zonal mean + geostrophic waves 1-2
Scores per 10 km band: MAE, bias, and the correlation of u over days. WIRA-C retrieves u best; v is weak (few m/s) and noisy.

Run: python -I scripts/global/e12c_balance_vs_wira.py --bal data/kit/v3/d8/balance_wind_wira_v1.npz [--out ...json]
     python -I scripts/global/e12c_balance_vs_wira.py --test
"""
import argparse
import importlib.util
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
BANDS = ((35, 45), (45, 55), (55, 65), (65, 75))
ZG = np.arange(35.0, 75.1, 1.0)


def _bw():
    spec = importlib.util.spec_from_file_location("bw", os.path.join(HERE, "build_d8_balance_wind.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def day_epoch(yyyyddd):
    y, d = divmod(int(yyyyddd), 1000)
    return int((np.datetime64(f"{y}-01-01") + np.timedelta64(d - 1, "D")).astype("datetime64[s]").astype(np.int64))


def bal_profile(B, i, lat, lon, zonal_only, bw):
    uc = B["uc"][i].astype(float)
    vc = B["vc"][i].astype(float)
    if zonal_only:
        uc = uc.copy(); vc = vc.copy()
        uc[..., 1:] = 0.0; vc[..., 1:] = 0.0
    u, v = bw.winds_at(uc, vc, B["lat"], lat, lon)
    j = int(np.argmin(abs(B["lat"] - lat)))
    z = B["z_km"][i][:, j].astype(float)
    o = np.isfinite(z) & np.isfinite(u[0]) & np.isfinite(v[0])
    if o.sum() < 3:
        return None
    s = np.argsort(z[o])
    zi = z[o][s]
    f = lambda x: np.interp(ZG, zi, x[o][s], left=np.nan, right=np.nan)
    return f(u[0]), f(v[0])


def wira_day(W, site, t0):
    o = (W["site"] == site) & (W["time"] >= t0) & (W["time"] < t0 + 86400)
    if o.sum() < 4:
        return None
    out = []
    for c in ("u", "v"):
        prof = []
        for k in np.where(o)[0]:
            z = W[f"z_{c}"][k] / 1000.0
            x = W[c][k]
            g = np.isfinite(z) & np.isfinite(x)
            prof.append(np.interp(ZG, z[g], x[g], left=np.nan, right=np.nan) if g.sum() >= 3 else np.full(ZG.shape, np.nan))
        out.append(np.nanmean(np.array(prof), 0))
    return out


def compare(B, W, bw):
    rows = []
    for site in np.unique(W["site"]):
        o = W["site"] == site
        lat, lon = float(W["lat"][o][0]), float(W["lon"][o][0])
        for i, d in enumerate(B["day"]):
            t0 = day_epoch(d)
            w = wira_day(W, site, t0)
            if w is None:
                continue
            pf = bal_profile(B, i, lat, lon, False, bw)
            pz = bal_profile(B, i, lat, lon, True, bw)
            if pf is None:
                continue
            rows.append(dict(site=str(site), day=int(d), wira=w, bal_full=pf, bal_zonal=pz))
    return rows


def score(rows):
    res = {}
    for site in sorted({r["site"] for r in rows} | {"ALL"}):
        R = [r for r in rows if site in ("ALL", r["site"])]
        if not R:
            continue
        res[site] = {"days": len(R)}
        for ci, c in enumerate(("u", "v")):
            obs = np.array([r["wira"][ci] for r in R])
            for nm in ("zero", "bal_zonal", "bal_full"):
                pred = np.zeros_like(obs) if nm == "zero" else np.array([r[nm][ci] for r in R])
                for lo, hi in BANDS:
                    b = (ZG >= lo) & (ZG < hi)
                    e = (pred - obs)[:, b]
                    g = np.isfinite(e)
                    if g.sum() < 5:
                        continue
                    om, pm = np.nanmean(np.where(g, obs[:, b], np.nan), 1), np.nanmean(np.where(g, pred[:, b], np.nan), 1)
                    k = np.isfinite(om) & np.isfinite(pm)
                    cor = float(np.corrcoef(om[k], pm[k])[0, 1]) if k.sum() >= 4 and np.std(pm[k]) > 0 else None
                    res[site][f"{c}_{nm}_{lo}-{hi}"] = dict(n=int(g.sum()), mae=float(np.mean(np.abs(e[g]))),
                                                            bias=float(np.mean(e[g])), r_days=cor)
    return res


def selftest():
    bw = _bw()
    nlev, lat_c = 6, np.arange(-82.5, 83, 5.0)
    uc = np.zeros((1, nlev, len(lat_c), 5), np.float32); vc = np.zeros_like(uc)
    uc[0, :, :, 0] = 30.0; uc[0, :, :, 1] = 10.0                     # u = 30 + 10 cos(lon)
    zk = np.broadcast_to(np.linspace(30, 80, nlev)[:, None], (nlev, len(lat_c)))[None].astype(np.float32)
    B = dict(day=np.array([2017100]), lat=lat_c, uc=uc, vc=vc, z_km=zk)
    t0 = day_epoch(2017100)
    n = 12
    W = dict(site=np.array(["TEST"] * n), lat=np.full(n, 40.0), lon=np.full(n, 0.0), time=t0 + 7200 * np.arange(n),
             u=np.full((n, 3), 40.0), v=np.zeros((n, 3)), z_u=np.tile([30e3, 55e3, 80e3], (n, 1)), z_v=np.tile([30e3, 55e3, 80e3], (n, 1)))
    rows = compare(B, W, bw)
    assert len(rows) == 1
    s = score(rows)["TEST"]
    assert abs(s["u_bal_full_45-55"]["mae"]) < 1e-6 and abs(s["u_bal_zonal_45-55"]["bias"] + 10) < 1e-6, s
    assert abs(s["u_zero_45-55"]["bias"] + 40) < 1e-6
    assert day_epoch(2018001) == 1514764800
    print("selftest ok")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bal", default="data/kit/v3/d8/balance_wind_wira_v1.npz")
    ap.add_argument("--wira", default="data/raw/wira_d32.npz")
    ap.add_argument("--out", default="data/kit/v3/e12/e12c_wira_v1.json")
    ap.add_argument("--test", action="store_true")
    a = ap.parse_args()
    if a.test:
        selftest()
        return
    if os.path.exists(a.out):
        sys.exit(f"{a.out} exists; pick a new tag")
    bw = _bw()
    B = dict(np.load(a.bal, allow_pickle=False))
    W = dict(np.load(a.wira, allow_pickle=False))
    rows = compare(B, W, bw)
    res = score(rows)
    for site, r in res.items():
        print(f"== {site}: {r['days']} days")
        for k, v in r.items():
            if k != "days":
                print(f"  {k:24s} mae {v['mae']:5.1f} bias {v['bias']:+5.1f} r {v['r_days'] if v['r_days'] is None else round(v['r_days'], 2)} n {v['n']}")
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    with open(a.out, "w") as f:
        json.dump(res, f, indent=1)
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
