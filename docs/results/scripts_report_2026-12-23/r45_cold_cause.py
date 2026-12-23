"""Round 8: why are cold limits at 20-30 km passed too often (S10)? Default call, balloons (heights above ground) 2012-2021 (inside the
served upper model's training years) against 2022-23 (look only). Keeps members' T at six heights.
Arguments: part number, first year, last year, output npz; or 'read' and npz files."""
import sys, glob, os, time
import numpy as np, pandas as pd
sys.path.insert(0, ".")
HK = np.array([20, 22, 24, 26, 28, 30])
if sys.argv[1] == "read":
    zs = [dict(np.load(f)) for f in sys.argv[2:]]; Z = {k: np.concatenate([z[k] for z in zs]) for k in zs[0]}
    T, Y, lat, mon, yr, st = (Z[k] for k in ("T", "Y", "lat", "mon", "yr", "st")); new = yr >= 2022; al = abs(lat)
    belt = np.digitize(al, [23, 50]); rng = np.random.default_rng(0)
    def sh(M, y, m):
        n = (M.min(-1) <= y.min(-1)[:, None]).sum(1)[m]; x = (~(n >= 5)).astype(float) * 100; w = (n < 1) * 100.
        s = st[m]; ids = np.unique(s); ix = [np.flatnonzero(s == i) for i in ids]
        b = [np.mean(x[np.concatenate([ix[j] for j in rng.integers(len(ids), size=len(ids))])]) for _ in range(400)]
        return "%5.1f [%.1f, %.1f] / %.1f" % (x.mean(), *np.percentile(b, [2.5, 97.5]), w.mean())
    mu, sd = T.mean(1), T.std(1, ddof=1); e = Y - mu
    for tag, m in (("2012-21", ~new), ("2022-23", new)):
        print("\n==", tag, "cases", int(m.sum()), "stations", len(np.unique(st[m])), "| cold peak above the 95 % / 99 % limit (honest 5 / 1)")
        print("as served            ", sh(T, Y, m))
        for b, n in enumerate(("0-23", "23-50", "50-90")):
            q = m & (belt == b)
            if q.sum() < 30: continue
            print(f"  belt {n:6s} n {int(q.sum()):4d}", sh(T, Y, q))
            print("     mean error K   ", np.round(e[q].mean(0), 2)); print("     error sd / spread", np.round(e[q].std(0) / np.sqrt((sd[q] ** 2).mean(0)), 2))
            print("     single level cold share", np.round([100 * ((T[q][..., k] <= Y[q][:, k, None]).sum(1) < 5).mean() for k in range(6)], 1),
                  "warm", np.round([100 * ((T[q][..., k] >= Y[q][:, k, None]).sum(1) < 5).mean() for k in range(6)], 1))
            D1 = lambda a: np.sqrt((np.diff(a, axis=-1) - np.diff(a, axis=-1).mean(0)) ** 2).mean()
            print("     2 km step size, balloon / member", round(float(np.std(np.diff(e[q], axis=-1)) / np.std(np.diff(T[q] - mu[q][:, None], axis=-1))), 2))
        # repairs, each removed in turn; the correction comes from the OTHER half of the stations
        h = np.array([hash(int(x)) % 2 for x in pd.factorize(st)[0]]); T1 = T.copy(); T2 = T.copy(); T3 = T.copy()
        for b in range(3):
            for g in (0, 1):
                a, o = m & (belt == b) & (h != g), m & (belt == b) & (h == g)
                if a.sum() < 20 or not o.any(): continue
                bi = e[a].mean(0); r = (e[a] - bi).std(0) / np.sqrt((sd[a] ** 2).mean(0) * 1.01); D_ = T[o] - mu[o][:, None]
                T1[o] = T[o] + bi; T2[o] = mu[o][:, None] + D_ * r; T3[o] = mu[o][:, None] + bi + D_ * r
        print("mean error removed   ", sh(T1, Y, m)); print("spread set right     ", sh(T2, Y, m)); print("both                 ", sh(T3, Y, m))
    sys.exit()
from tempest.geo import holdout
from tempest_arknet import api
part, y0, y1 = map(int, sys.argv[1:4]); assert y1 <= 2023
rng = np.random.default_rng(500 + part); files = sorted(glob.glob("data/igra_heights/*.npz")); t0 = time.time(); O = {k: [] for k in ("T", "Y", "lat", "mon", "yr", "st")}
while time.time() - t0 < 88:
    f = files[rng.integers(len(files))]
    if os.path.getsize(f) < 200000: continue
    z = dict(np.load(f)); la, lo, el = (float(np.ravel(z[k])[0]) for k in ("lat", "lon", "elev"))
    if bool(np.any(holdout.locked_mask(np.array([la]), np.array([lo])))) or not np.isfinite(el): continue
    t = z["time"].astype("datetime64[h]"); hh = np.asarray(z["heights"], float); k = [int(np.argmin(abs(hh - q))) for q in HK * 1000]
    good = (t >= np.datetime64(f"{y0}-01-01")) & (t < np.datetime64(f"{y1 + 1}-01-01")) & (z["T"][:, k] > -9000).all(1)
    if good.sum() < 30: continue
    for i in rng.choice(np.flatnonzero(good), 2, replace=False):
        e0 = max(el, 0.0)
        try: m = api.monte_carlo(api.LaunchSite("s", la, lo, e0), str(pd.Timestamp(t[i])), "UTC", n=100, seed=int(rng.integers(1 << 30)), top_m=e0 + 30500, step_m=500)
        except Exception as e: print("skip", type(e).__name__, str(e)[:80]); continue
        K = lambda y: y + (273.15 if np.nanmax(y) < 100 else 0)
        A = m.mean.alt_m.to_numpy(float) - e0; O["T"].append(K(np.array([np.interp(hh[k], A, r) for r in m.values("temp")])))
        O["Y"].append(K(z["T"][i, k] / 10.)); O["lat"].append(la); O["mon"].append(pd.Timestamp(t[i]).month); O["yr"].append(pd.Timestamp(t[i]).year); O["st"].append(os.path.basename(f)[:11])
np.savez(sys.argv[4], **{a: np.array(b) for a, b in O.items()}); print("cases", len(O["st"]))
