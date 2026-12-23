"""V3 0r3: outside check of the 0r1 tropical MERRA-2 wind blend (api.UPPER_WIND_EQ) against WIRA-C (D32), not MERRA-2.

WIRA-C at Maido, La Reunion (21.08 S, 55.38 E, 2160 m), 2017 Apr-Jun (a fit year: an outside check of the method, not a
DEV score; the blend weight there is 0.4). For each Maido day the WIRA-C profiles of that day are averaged (tides average
out) and compared with the api ensemble mean u, v (12:00 UTC, n 12) with the blend off and on, on 1 km heights 36-70 km.
Score: per-day MAE over the heights, paired difference on - off with a day bootstrap CI.

Rule (set before, 0r3): the 0r1 default flip stands unless u MAE on - off has CI lower > 0 (blend clearly worse against
independent truth); then UPPER_WIND_EQ goes back to opt-in. v is reported only (WIRA-C v is weak and noisy, see E12c).

0r4 (--knob f1a): the same check for the 0qy default F1A_WIND_W (0.5, 0) vs (0, 0) at both sites. Rule (set before):
revert to (0, 0) only if half_u u MAE d CI lower > 0 at both sites; one site worse -> logged, default kept.

Run: python scripts/global/upper_wind_eq_wira_check.py --out data/kit/v3/e11/upper_wind_eq_wira_0r3.json
     python scripts/global/upper_wind_eq_wira_check.py --test
"""
import argparse
import json
import os
import sys

import numpy as np
import pandas as pd

ZG = np.arange(36_000.0, 70_001.0, 1000.0)
SITES = {"MAIDO": ("Maido", -21.08, 55.38, 2160.0), "ALOMAR": ("ALOMAR", 69.28, 16.01, 380.0)}


def day_means(d, site="MAIDO"):
    """{date: (u (ZG), v (ZG))} daily mean WIRA-C profiles on ZG (NaN where no retrieval)."""
    k = np.flatnonzero(d["site"] == site)
    days = pd.to_datetime(d["time"][k], unit="s", utc=True).floor("D")
    out = {}
    for day in sorted(set(days)):
        kk = k[days == day]
        U, V = [], []
        for i in kk:
            for comp, zc, acc in (("u", "z_u", U), ("v", "z_v", V)):
                z, x = d[zc][i].astype(float), d[comp][i].astype(float)
                ok = np.isfinite(z) & np.isfinite(x)
                y = np.full(ZG.size, np.nan)
                if ok.sum() >= 2:
                    zs, xs = z[ok], x[ok]
                    o = np.argsort(zs)
                    zs, xs = zs[o], xs[o]
                    m = (ZG >= zs[0]) & (ZG <= zs[-1])
                    y[m] = np.interp(ZG[m], zs, xs)
                acc.append(y)
        with np.errstate(all="ignore"):
            out[day] = (np.nanmean(U, 0), np.nanmean(V, 0))
    return out


def boot(d, n=2000, seed=0):
    d = np.asarray(d, float)
    r = np.random.default_rng(seed)
    b = d[r.integers(0, d.size, (n, d.size))].mean(1)
    return [float(d.mean()), float(np.quantile(b, 0.025)), float(np.quantile(b, 0.975))]


def verdict(du_ci):
    return not (du_ci[1] > 0)


def selftest():
    t0 = int(pd.Timestamp("2017-04-02 03:00", tz="UTC").timestamp())
    z = np.tile(np.linspace(30_000, 75_000, 10), (3, 1)).astype(np.float32)
    d = {"site": np.array(["MAIDO", "MAIDO", "ALOMAR"]), "time": np.array([t0, t0 + 3600, t0]),
         "u": np.stack([np.full(10, 10.0), np.full(10, 20.0), np.full(10, 99.0)]).astype(np.float32),
         "v": np.zeros((3, 10), np.float32), "z_u": z, "z_v": z}
    m = day_means(d)
    assert len(m) == 1
    (u, v), = m.values()
    assert np.allclose(u, 15.0) and np.allclose(v, 0.0)
    assert verdict([0.1, -0.1, 0.3]) and not verdict([0.5, 0.1, 0.9])
    print("selftest ok")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--wira", default="data/raw/wira_d32.npz")
    ap.add_argument("--out")
    ap.add_argument("--n", type=int, default=12)
    ap.add_argument("--knob", default="eq", choices=("eq", "f1a"))
    ap.add_argument("--site", default="MAIDO", choices=tuple(SITES))
    ap.add_argument("--test", action="store_true")
    a = ap.parse_args()
    if a.test:
        return selftest()
    if not a.out or os.path.exists(a.out):
        sys.exit("give a new --out")
    from tempest_arknet import api
    D = day_means(np.load(a.wira), a.site)
    site = api.LaunchSite(*SITES[a.site])
    w0 = api.F1A_WIND_W
    rows = []
    for day, (tu, tv) in D.items():
        if np.isfinite(tu).sum() < 10:
            continue
        t = day + pd.Timedelta(hours=12)
        res = {}
        for arm in (False, True):
            if a.knob == "eq":
                api.UPPER_WIND_EQ = arm
            else:
                api.F1A_WIND_W = w0 if arm else (0.0, 0.0)
            try:
                p = api.profile(site, t, tz="UTC", n=a.n, seed=0, step_m=1000, top_m=80_000)
            finally:
                api.UPPER_WIND_EQ, api.F1A_WIND_W = False, w0
            z = p.mean.alt_m.to_numpy()
            res[arm] = {c: np.interp(ZG, z, p.mean[c].to_numpy()) for c in ("u", "v")}
            res[arm]["flag"] = a.knob == "f1a" or any("tropics-merra2" in q for q in p.info["quality"])
        rows.append((day, tu, tv, res))
    print(f"{len(rows)} {a.site} days, knob {a.knob}, flag on: {all(r[3][True]['flag'] for r in rows)}", flush=True)
    out = {"days": len(rows), "site": a.site, "knob": a.knob}
    for c, k in (("u", 1), ("v", 2)):
        e_off = np.array([np.nanmean(np.abs(r[3][False][c] - r[k])) for r in rows])
        e_on = np.array([np.nanmean(np.abs(r[3][True][c] - r[k])) for r in rows])
        b_off = np.array([np.nanmean(r[3][False][c] - r[k]) for r in rows])
        b_on = np.array([np.nanmean(r[3][True][c] - r[k]) for r in rows])
        ci = boot(e_on - e_off)
        out[c] = {"mae_off": float(e_off.mean()), "mae_on": float(e_on.mean()), "d_ci": ci,
                  "bias_off": float(b_off.mean()), "bias_on": float(b_on.mean())}
        print(f"{c}: MAE off {e_off.mean():.2f} on {e_on.mean():.2f} d {ci[0]:+.2f} [{ci[1]:+.2f}, {ci[2]:+.2f}]  "
              f"bias off {b_off.mean():+.2f} on {b_on.mean():+.2f} m/s", flush=True)
    out["pass"] = verdict(out["u"]["d_ci"])
    with open(a.out, "w") as f:
        json.dump(out, f, indent=1)
    print("verdict", "PASS (flip stands)" if out["pass"] else "FAIL (back to opt-in)", "->", a.out, flush=True)


if __name__ == "__main__":
    main()
