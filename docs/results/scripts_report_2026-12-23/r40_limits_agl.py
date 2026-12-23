"""Round 7: corrects r36. The heights in data/igra_heights are above GROUND; r36 read them as above sea level. Same draws as r36
(seeds, stations, days), balloon levels put at station height + level. Adds limits at 0.5-18 km at the same stations. 2022-23, look only.
Arguments: part number, output csv; or 'read' and the csv files."""
import sys, glob, os, time
import numpy as np, pandas as pd
sys.path.insert(0, ".")
if sys.argv[1] == "read":
    d = pd.concat([pd.read_csv(f) for f in sys.argv[2:]]).reset_index(drop=True); ids = d.st.unique(); ix = [np.flatnonzero(d.st == i) for i in ids]; rng = np.random.default_rng(0)
    B = [np.concatenate([ix[j] for j in rng.integers(len(ids), size=len(ids))]) for _ in range(1000)]; print("cases", len(d), "stations", len(ids), "| share of balloons above the members' 95 / 99 % limit (honest 5 / 1), station bootstrap")
    def line(k, m, tag):
        n = d[k].to_numpy(float); n = np.where(m, n, np.nan); q = lambda e: "%.1f [%.1f, %.1f]" % (np.nanmean(e), *np.nanpercentile([np.nanmean(e[i]) for i in B], [2.5, 97.5]))
        print(f"{tag:8s}{k:12s} n {int(np.isfinite(n).sum()):5d}  95 %: {q(np.where(np.isfinite(n), 100. * (n < 5), np.nan)):18s} 99 %: {q(np.where(np.isfinite(n), 100. * (n < 1), np.nan))}")
    for k in d.columns[4:]: line(k, np.ones(len(d), bool), "all"); line(k, (d.elev < 300).to_numpy(), "<300 m"); line(k, (d.elev >= 300).to_numpy(), ">=300 m")
    sys.exit()
from tempest.geo import holdout
from tempest_arknet import api
part = int(sys.argv[1]); rng = np.random.default_rng(100 + part); files = sorted(glob.glob("data/igra_heights/*.npz")); t0 = time.time(); rows = []
while time.time() - t0 < 88:
    f = files[rng.integers(len(files))]
    if os.path.getsize(f) < 200000: continue
    z = dict(np.load(f)); la, lo, el = (float(np.ravel(z[k])[0]) for k in ("lat", "lon", "elev"))
    if bool(np.any(holdout.locked_mask(np.array([la]), np.array([lo])))) or not np.isfinite(el): continue
    t = z["time"].astype("datetime64[h]"); hh = np.asarray(z["heights"], float); k = [int(np.argmin(abs(hh - q))) for q in (20000, 22000, 24000, 26000, 28000, 30000)]
    kl = [int(np.argmin(abs(hh - q))) for q in range(500, 18001, 500)]; zl = hh[kl]
    yr = (t >= np.datetime64("2022-01-01")) & (t < np.datetime64("2024-01-01")); good = yr & np.all([(z[c][:, k] > -9000).all(1) for c in "uvT"], 0)
    if good.sum() < 30: continue
    for i in rng.choice(np.flatnonzero(good), 2, replace=False):
        e0 = max(el, 0.0)
        try: m = api.monte_carlo(api.LaunchSite("s", la, lo, e0), str(pd.Timestamp(t[i])), "UTC", n=100, seed=int(rng.integers(1 << 30)), top_m=e0 + 30500, step_m=500)
        except Exception as e: print("skip", type(e).__name__, str(e)[:80]); continue
        A = m.mean.alt_m.to_numpy(float) - e0; q = lambda c, kk: np.array([np.interp(hh[kk], A, r) for r in m.values(c)]); K = lambda y: y + (273.15 if np.nanmax(y) < 100 else 0)
        def ob(c, kk): a = z[c][i, kk].astype(float); return np.where(a > -9000, a / 10., np.nan)
        def f_(u, v, T, uy, vy, Ty):
            s, ys = np.hypot(u, v), np.hypot(uy, vy); return s, ys, [(a >= b).sum() if np.isfinite(b) else np.nan for a, b in ((s.max(1), ys.max()), (T.max(1), Ty.max()), (-T.min(1), -Ty.min()), (abs(v).max(1), abs(vy).max()))]
        hi = f_(q("u", k), q("v", k), q("temp", k), ob("u", k), ob("v", k), K(ob("T", k)))[2]
        u, v, T = q("u", kl), q("v", kl), q("temp", kl); uy, vy, Ty = ob("u", kl), ob("v", kl), K(ob("T", kl)); s, ys, lo4 = f_(u, v, T, uy, vy, Ty)
        sh = lambda a, b: np.hypot(np.diff(a), np.diff(b))[..., 1:].max(-1); ld = lambda w: (np.exp(-zl / 7500.) * .61 * (450 * (zl / 12000) ** .75) ** 2 * np.degrees(np.arctan(w / (450 * (zl / 12000) ** .75))))[..., zl >= 2000].max(-1)
        ex = [(a >= b).sum() if np.isfinite(b) else np.nan for a, b in ((sh(u, v), sh(uy, vy)), (ld(s), ld(ys)))]
        rows.append([os.path.basename(f)[:11], la, pd.Timestamp(t[i]).month, el, *hi, *lo4, *ex])
pd.DataFrame(rows, columns="st lat mon elev wind warm cold v wind18 warm18 cold18 v18 shear18 load18".split()).to_csv(sys.argv[2], index=False); print("cases", len(rows))
