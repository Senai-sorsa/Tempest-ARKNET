"""Which step of the V3 recipe makes the T shape fault seen in f6? Same measures, DEV 2022-23, look only, one row per step. Also what the balloons really hold near the ground."""
import sys
exec(open("docs/ideas/upper_levels_2026-12-22/scripts_flight/f1_landing.py", encoding="utf8").read().split("arms = sys.argv")[0])
b = "lr4nf4k_msw3a"; P = b + "_lqm70s50"; arms = ["dev_clim", "gxs_lr4nf4k_s100", b, P, P + "_sshigh_uv", P + "_sshigh_uv_a16bl", P + "_sshigh_uv_a16blro", P + "_sshigh_uv_a16blrocap"]; K = 40
print("heights", H.astype(int).tolist()); us = np.unique(st); rng = np.random.default_rng(0); Tt = y["T"][dev].astype(float); X = {}
for a in arms:
    x = np.load(f"data/kit/rebuild/{a}.npz")["T"][dev].astype(float); X[a] = x
okm = np.isfinite(X["dev_clim"]).all(2); ok = (okm.sum(1) >= K) & np.all([np.isfinite(X[a]).all((1, 2)) for a in arms[1:]], 0); n = np.where(ok)[0]; s = st[n]; t = Tt[n]; print("cases", len(n))
for a in arms: X[a] = np.stack([X[a][j][rng.permutation(np.where(okm[j])[0] if a == "dev_clim" else X[a].shape[1])[:K]] for j in n])
def crps(x, t):
    x = np.sort(x, 1); M = x.shape[1]; w = 2 * np.arange(1, M + 1) - M - 1; return abs(x - t[:, None]).mean(1) - (w * x).sum(1) / (M * (M - 1))
at = lambda x, z: x[..., int(np.argmin(abs(H - z)))]; g = lambda x: 1e3 * np.diff(x, axis=-1) / np.diff(H); lo = H[1:] <= 3000; mid = (H[:-1] >= 300) & (H[1:] <= 3000); up = H[:-1] >= 5000
Ms = {"T60-T10": lambda x: at(x, 60) - at(x, 10), "T300-T60": lambda x: at(x, 300) - at(x, 60), "T1000-T300": lambda x: at(x, 1000) - at(x, 300), "max grad 0-3": lambda x: g(x)[..., lo].max(-1), "min grad 0-3": lambda x: g(x)[..., lo].min(-1), "max grad .3-3": lambda x: g(x)[..., mid].max(-1), "min grad .3-3": lambda x: g(x)[..., mid].min(-1), "max grad 5-18": lambda x: g(x)[..., up].max(-1), "min grad 5-18": lambda x: g(x)[..., up].min(-1), "rough T": lambda x: abs(np.diff(x, 2, axis=-1)).mean(-1)}
for k, f in Ms.items():
    tt = f(t); q = np.isfinite(tt); base = None; print(k, "seen mean %.2f sd %.2f, 5/50/95 %s" % (tt[q].mean(), tt[q].std(), np.round(np.quantile(tt[q], [.05, .5, .95]), 2)))
    for a in arms:
        z = f(X[a])[q]; cr = crps(z, tt[q]); base = cr if base is None else base; print(f"    {a[-34:]:34s} CRPS vs own past {100 * (cr.sum() / base.sum() - 1):+6.1f} %  mean {z.mean():6.2f} total sd {z.std():5.2f} in-case sd {z.std(1).mean():5.2f} in 5-95 {np.mean((tt[q] >= np.quantile(z, .05, 1)) & (tt[q] <= np.quantile(z, .95, 1))):.3f}")
d = at(Tt, 60) - at(Tt, 10); hh = pd.to_datetime(c.time_utc).dt.hour.to_numpy()[dev]; lon = c.lon.to_numpy()[dev]; lt = (hh + lon / 15) % 24
print("seen T60-T10 by local time:"); [print("  lt %2d-%2d n %4d seen %.2f recipe %.2f" % (a, a + 6, q.sum(), np.nanmean(d[q]), (at(X[arms[-1]], 60) - at(X[arms[-1]], 10))[np.isin(n, np.where(q)[0])].mean())) for a in (0, 6, 12, 18) for q in [(lt >= a) & (lt < a + 6)] if q.any()]
lv = [i for i in range(len(H)) if H[i] <= 1000]; print("seen gradient K/km per low step", [(int(H[i]), round(float(np.nanmean(g(Tt)[:, i])), 1), round(float(np.nanstd(g(Tt)[:, i])), 1)) for i in lv]); z = g(X[arms[-1]]); print("recipe", [(int(H[i]), round(float(z[..., i].mean()), 1), round(float(z[..., i].std()), 1)) for i in lv])
print("seen: share with the 10-30, 30-60 m gradients equal (one straight line drawn across):", np.round([np.nanmean(abs(g(Tt)[:, i] - g(Tt)[:, i + 1]) < .3) for i in lv[:6]], 2))
