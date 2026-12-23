"""NOTE: r18_limits_served.log used gx22h_ssruv, which is NOT the served model; see r43_limits.log.
Do the 95 % and 99 % limits read from the members hold in real balloons? certify.wilks_upper treats members as draws of the truth.
Recipe seed a, 100 members, 2022-23 (look only), 0-18 km. Station bootstrap. Also: the bound certify gives (largest of 300, pooling is not available: 100 here)."""
import sys; sys.path[:0] = [".", "scripts/global"]
import numpy as np
import earthgram_global as EG, rebuild_bench as RB
F = sys.argv[1]; print(F); H = np.asarray(EG.heights(), float); c, y, _, _ = RB.load(); s = c.year.isin([2022, 2023]).to_numpy()
z = dict(np.load(F)); X = [np.asarray(z[k])[s].astype(float) for k in "uvT"]; Y = [np.asarray(y[k])[s].astype(float) for k in "uvT"]; c = c[s].reset_index(drop=True)
ok = np.all([np.isfinite(a).all((1, 2)) for a in X] + [np.isfinite(a).all(1) for a in Y], 0); X = [a[ok] for a in X]; Y = [a[ok][:, None] for a in Y]; c = c[ok]
st = c[[k for k in ("station", "id", "site") if k in c][0]].to_numpy(); al = c.lat.abs().to_numpy(); rng = np.random.default_rng(0); V = 450 * (H / 12000) ** .75
def loads(u, v, T):
    w = np.hypot(u, v); k = (H >= 2000); r = np.exp(-H / 7500.) * 1.22; sh = np.hypot(np.diff(u), np.diff(v)) / np.diff(H) * 1000; hi = H[:-1] >= 1000
    return {"highest wind 0-18 km": w.max(-1), "wind at 10 m": w[..., 0], "highest wind 0-1 km": w[..., H <= 1000].max(-1), "wind load angle x pressure": (.5 * r * V**2 * np.degrees(np.arctan(w / V)))[..., k].max(-1),
            "strongest shear above 1 km (500 m)": sh[..., hi].max(-1), "strongest shear 0-1 km": sh[..., ~hi].max(-1), "warmest 0-2 km": T[..., H <= 2000].max(-1), "coldest 0-18 km": -T.min(-1), "- T 10 m (cold pad)": -T[..., 0]}
a, b = loads(*X), loads(*Y); print("cases", len(st), "stations", len(set(st))); print("share of balloons above the members' limit; honest: 5.0 % and 1.0 %"); ids = np.unique(st); ix = [np.flatnonzero(st == i) for i in ids]; B = [np.concatenate([ix[j] for j in rng.integers(len(ids), size=len(ids))]) for _ in range(1000)]
for k in a:
    n = (a[k] >= b[k]).sum(1) + rng.random(len(st)) * 0; e95, e99 = 100. * (n < 5), 100. * (n < 1); q = lambda e: "%.1f %% [%.1f, %.1f]" % (e.mean(), *np.percentile([e[i].mean() for i in B], [2.5, 97.5]))
    print(f"{k:36s} 95 %: {q(e95):22s} 99 %: {q(e99):20s} by belt 99 % (0-23, 23-50, 50-90):", [round(float(e99[(al >= l) & (al < h)].mean()), 1) for l, h in ((0, 23.5), (23.5, 50), (50, 91))])
