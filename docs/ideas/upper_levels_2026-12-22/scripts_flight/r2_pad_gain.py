"""Where the 10 -> 100 m wind gain and light winds miss (DEV 2022-23, look only): by sun (local hour) and by station; largest balloon 10 m winds listed to find bad surface reports."""
import sys, os; sys.path[:0] = [".", "scripts/global"]
exec(open(os.path.join(os.path.dirname(__file__), "f1_landing.py"), encoding="utf8").read().split("arms = sys.argv")[0].split('sys.path[:0] = [".", "scripts/global"]')[1])
sp = lambda q: np.hypot(q[..., 0], q[..., 1]); d = c[dev].reset_index(drop=True) if hasattr(c, "columns") and len(c) != len(Y) else c; print(list(d.columns))
z = np.load(f"data/kit/rebuild/{sys.argv[1]}.npz"); x = np.stack([z["u"][dev], z["v"][dev]], -1).astype(float); s, t = sp(x), sp(Y)
o = np.argsort(-np.nan_to_num(t[:, 0] - t[:, 1]))[:12]; print("largest balloon 10 m minus 50 m"); [print("  ", st[i], np.round(t[i, :5], 1), "runs 10 m max", round(s[i, :, 0].max(), 1)) for i in o]
lon = np.asarray(d["lon"], float); hr = np.asarray(d["hour"] if "hour" in d else pd.to_datetime(d["time_utc"]).dt.hour, float); lt = (hr + lon / 15) % 24; night = (lt < 6) | (lt >= 19); ok = np.isfinite(t[:, :5]).all(1) & (t[:, 0] - t[:, 1] < 8)
rk = lambda p, q: ((p < q[:, None]).mean(1) + (p <= q[:, None]).mean(1)) / 2
for nm, k in (("all", ok), ("night", ok & night), ("day", ok & ~night)):
    for j, h in ((2, 100), (5, 300)):
        g, G = t[k, j] - t[k, 0], s[k][:, :, j] - s[k][:, :, 0]; r = rk(G, g); print(f"{nm:6s} n {k.sum()} gain 10-{h}: balloon {g.mean():.2f} sd {g.std():.2f} runs {G.mean():.2f} sd {G.std():.2f} below 5 % {np.mean(r < .05):.3f} above 95 % {np.mean(r > .95):.3f}")
    print(f"        10 m under .5 / 1 / 2 m/s: balloon {[round(float(np.mean(t[k, 0] < a)), 3) for a in (.5, 1, 2)]} runs {[round(float(np.mean(s[k][:, :, 0] < a)), 3) for a in (.5, 1, 2)]}; exactly 0: {np.mean(t[k, 0] < .05):.3f}; 1 km under 1 / 2: {np.mean(t[k, 8] < 1):.3f} {np.mean(t[k, 8] < 2):.3f} runs {np.mean(s[k][:, :, 8] < 1):.3f} {np.mean(s[k][:, :, 8] < 2):.3f}")
r = rk(s[:, :, 2] - s[:, :, 0], t[:, 2] - t[:, 0]); T = [(np.mean(r[ok & (st == q)] > .95), (ok & (st == q)).sum(), q) for q in np.unique(st)]; T.sort(reverse=True); print("stations above 95 %:", [(q, int(n), round(float(a), 2)) for a, n, q in T[:10]], "stations", len(T))
i = int(np.nanargmax(t[:, 0])); print("the impossible report:", st[i], d["time_utc"][i], np.round(Y[i, :4], 1).tolist()); e = np.array([EG.crps(x[:, :, 0, v][..., None], Y[:, 0, v][:, None])[:, 0] for v in (0, 1)]); g = np.isfinite(e).all(0); q = g.copy(); q[i] = False
for v, n in enumerate("uv"): print(n, "10 m: raises our mean error by", round(100 * (e[v, g].mean() / e[v, q].mean() - 1), 2), "%")
