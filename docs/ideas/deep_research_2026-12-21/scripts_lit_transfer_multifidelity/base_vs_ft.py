"""Read-only: per-cell base (i5e_base) vs fine-tuned bench members on DEV 2022-23, and the fine-tuned arm on 2019-21 (training years)."""
import os, sys
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import numpy as np, pandas as pd
from tempest.profiles.to_heights import HEIGHTS
O = "data/kit/rebuild/"; H = np.asarray(HEIGHTS, float)
BANDS = [(0, 1000), (1000, 5000), (5000, 12000), (12000, 18001)]

def get(tag, name, years):
    c = pd.read_csv(O + tag + "_cases.csv"); k = c.year.isin(years).to_numpy()
    z = np.load(O + name + ".npz"); assert list(z["case"]) == c.case.tolist()
    t = np.load(O + tag + "_truth.npz"); assert list(t["case"]) == c.case.tolist()
    return c[k].reset_index(drop=True), {v: t[v][k].astype(float) for v in "uvT"}, {v: z[v][k].astype(float) for v in "uvT"}

def crps(x, y):                      # fair, (n, M, h), (n, h)
    M = x.shape[1]; s = np.sort(x, 1); w = (2 * np.arange(1, M + 1) - M - 1)[None, :, None]
    return np.abs(x - y[:, None]).mean(1) - (w * s).sum(1) / (M * (M - 1))

def cell(x, y, b):
    j = (H >= b[0]) & (H < b[1]); x, y = x[..., j], y[:, j]
    ok = np.isfinite(y) & np.isfinite(x).all(1)
    e = np.where(ok, y - x.mean(1), np.nan); v = np.where(ok, x.var(1, ddof=1), np.nan)
    cr = np.where(ok, crps(x, y), np.nan); M = x.shape[1]
    return dict(crps=np.nanmean(cr), rat=np.sqrt(np.nanmean(e ** 2) / (np.nanmean(v) * (M + 1) / M)), sd=np.sqrt(np.nanmean(v)), bias=np.nanmean(e), per=np.nanmean(cr, 1))

if __name__ == "__main__":
    c, y, B = get("dev", "i5e_base", (2022, 2023)); st = c.station.to_numpy(); us, inv = np.unique(st, return_inverse=True)
    rng = np.random.default_rng(0); W = np.stack([np.bincount(rng.integers(0, len(us), len(us)), minlength=len(us)) for _ in range(500)])
    print("DEV cases", len(c), "members", B["T"].shape[1])
    F = {s: get("dev", f"gxs_lr4nf4k_s{s}", (2022, 2023))[2] for s in (100, 200, 300)}
    F["b16_100"] = get("dev", "gxs_lr4nf4kb16_s100", (2022, 2023))[2]
    F["sb4_ee"] = get("dev", "sb4_ee", (2022, 2023))[2] if os.path.exists(O + "sb4_ee.npz") else None
    print("var band | arm crps, % vs base [95% station CI], err/spread, spread, bias(obs-mean)")
    for v in "uvT":
        for b in BANDS:
            r0 = cell(B[v], y[v], b); print(f"{v} {b[0]//1000}-{b[1]//1000} base {r0['crps']:.3f} ratio {r0['rat']:.3f} sd {r0['sd']:.2f} bias {r0['bias']:+.2f}")
            for s, m in F.items():
                if m is None: continue
                r = cell(m[v], y[v], b); d = r["per"] - r0["per"]; ok = np.isfinite(d)
                num = np.bincount(inv[ok], d[ok], len(us)); den = np.bincount(inv[ok], r0["per"][ok], len(us)); q = np.percentile((W @ num) / (W @ den), [2.5, 97.5]) * 100
                print(f"      {s}: {r['crps']:.3f} {100*(num.sum()/den.sum()):+.1f}% [{q[0]:+.1f},{q[1]:+.1f}] ratio {r['rat']:.3f} sd {r['sd']:.2f} bias {r['bias']:+.2f}")
    cb, yb, Fb = get("b5", "b5_gxs_lr4nf4k_s100", (2019, 2020, 2021))
    print("\nfine-tuned s100: training years 2019-21 (b5) vs DEV: err/spread by height, T then u")
    for v in "Tu":
        for h in (10, 500, 1500, 5000, 9000, 11000, 12000, 14000, 16000, 17000, 18000):
            j = int(np.flatnonzero(H == h)[0]) if (H == h).any() else None
            if j is None: continue
            out = []
            for x, t in ((Fb[v], yb[v]), (F[100][v], y[v]), (B[v], y[v])):
                x, t = x[..., j], t[:, j]; ok = np.isfinite(t) & np.isfinite(x).all(1); e = t[ok] - x[ok].mean(1); s2 = x[ok].var(1, ddof=1)
                out.append(f"{np.sqrt((e**2).mean()/(s2.mean()*1.01)):.3f} (bias {e.mean():+.2f} sd {np.sqrt(s2.mean()):.2f} n {ok.sum()})")
            print(v, h, "| b5 ft", out[0], "| DEV ft", out[1], "| DEV base", out[2])
    # which part of the 12-18 km T misfit is a slow (zone x season x year) mean shift
    print("\nDEV T 12-18 km z^2 split: zone x season x year cell-mean part (noise-corrected) of the band-mean error")
    j = (H >= 12000)
    for nm, x in (("base", B["T"]), ("ft", F[100]["T"])):
        bm = np.nanmean(np.where(np.isfinite(y["T"][:, j]), y["T"][:, j], np.nan), 1); xm = x[..., j].mean(2); ok = np.isfinite(bm) & np.isfinite(y["T"][:, j]).all(1)
        e = (bm - xm.mean(1))[ok]; s2 = xm.var(1, ddof=1)[ok]; cc = c[ok]; mon = pd.to_datetime(cc.time_utc).dt.month.to_numpy()
        z = np.clip((cc.lat.to_numpy() + 90) // 30, 0, 5) * 100 + (mon % 12) // 3 * 10 + (cc.year.to_numpy() - 2022)
        uz, iz = np.unique(z, return_inverse=True); n = np.bincount(iz); mu = np.bincount(iz, e) / n
        within = np.bincount(iz, (e - mu[iz]) ** 2).sum() / (len(e) - len(uz)); tot = (e ** 2).mean()
        print(nm, f"n {len(e)} MSE {tot:.2f} mean var {s2.mean():.2f} ratio {np.sqrt(tot/s2.mean()):.3f}; within-cell var {within:.2f} (ratio {np.sqrt(within/s2.mean()):.3f}); slow part {tot-within:.2f} = {100*(tot-within)/tot:.0f}% of MSE; cells {len(uz)}")
        for zz in range(6):
            q = np.clip((cc.lat.to_numpy() + 90) // 30, 0, 5) == zz
            if q.sum() > 20: print("   zone", -90 + 30 * zz, "n", q.sum(), f"ratio {np.sqrt((e[q]**2).mean()/s2[q].mean()):.3f} bias {e[q].mean():+.2f} sd {np.sqrt(s2[q].mean()):.2f}")
