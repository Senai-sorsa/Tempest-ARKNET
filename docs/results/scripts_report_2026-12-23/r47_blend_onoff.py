"""Round 9: what does the served climatology blend do to shear, the warm top and the limits? Served global model on bench balloons (2022-23,
look only), same seeds, three arms: served (blend on), raw (blend weight 0, spread calibration on), raw0 (no calibration either).
Arguments: part, parts, out.npz; or 'read' and npz files."""
import sys, time; sys.path[:0] = [".", "scripts/global"]
import numpy as np, pandas as pd, rebuild_bench as RB, earthgram_global as EG
H = np.asarray(EG.heights(), float); c, y, *_ = RB.load(); c = c.reset_index(drop=True); y = np.asarray(y, float) if not isinstance(y, dict) else y
G = np.arange(1000, 18001, 500.); jj = [int(np.argmin(abs(H - g))) for g in G]; HT = (2000, 5000, 9000, 12000, 14000, 16000, 17000, 18000); jt = [int(np.argmin(abs(H - h))) for h in HT]
ARMS = ("served", "raw", "raw0")
if sys.argv[1] != "read":
    import tempest.output.global_atmosphere as M
    p, P = int(sys.argv[2 - 1]), int(sys.argv[2]); ga = M.GlobalAtmosphere(threads=2); cal, bb = ga.cal, M.blend_block
    def off(x, q, r, f, e, cb): return x, np.zeros(len(f))
    I = np.random.default_rng(4).permutation(np.flatnonzero(c.year.isin([2022, 2023]).to_numpy()))[p::P]; t0 = time.time(); X, J, W = [], [], []
    for i in I:
        if time.time() - t0 > 85: break
        r = []
        for a in ARMS:
            M.blend_block = bb if a == "served" else off; ga.cal = None if a == "raw0" else cal
            s, info = ga.sample(float(c.lat[i]), float(c.lon[i]), pd.Timestamp(c.time_utc[i]).tz_localize(None), 100, int(i), elevation=max(float(c.elev[i]), 0.)); r.append(np.asarray(s, np.float32)[:, :132])
            if a == "served": W.append([info["blend_w"][k] for k in sorted(info["blend_w"])]); names = sorted(info["blend_w"])
        X.append(r); J.append(i)
    np.savez(sys.argv[3], X=np.array(X), J=np.array(J), W=np.array(W, float), names=np.array([str(n) for n in names])); print("cases", len(J)); sys.exit()
zs = [dict(np.load(f)) for f in sys.argv[2:]]; X, J, W = (np.concatenate([z[k] for z in zs]) for k in ("X", "J", "W"))
if isinstance(y, dict): Y = np.concatenate([np.asarray(y[k], float)[J] for k in "uvT"], 1)
else: Y = y[J][:, :132]
K = lambda a: a + (273.15 if np.nanmedian(a) < 100 else 0); X = X.astype(float); X[..., 88:] = K(X[..., 88:]); Y = Y.copy(); Y[:, 88:] = K(Y[:, 88:]); st = c.station.to_numpy()[J]
print("cases", len(J), "stations", len(np.unique(st)), "| mean climatology share of the blend, per band"); print("  ", {str(n): round(float(w), 2) for n, w in zip(zs[0]["names"], W.mean(0))})
rng = np.random.default_rng(0); ids = np.unique(st); ix = [np.flatnonzero(st == s) for s in ids]; B = [np.concatenate([ix[j] for j in rng.integers(len(ids), size=len(ids))]) for _ in range(500)]
sh = lambda u, v: np.hypot(np.diff(u[..., jj]), np.diff(v[..., jj])); ys = sh(Y[:, :44], Y[:, 44:88]); ok = np.isfinite(ys).all(1)
ci = lambda a: "%.1f [%.1f, %.1f]" % (np.nanmean(a), *np.nanpercentile([np.nanmean(a[b]) for b in B], [2.5, 97.5]))
print("balloons: strongest / typical change over 500 m, 1-18 km: %.2f / %.2f m/s, cases %d" % (np.median(ys[ok].max(1)), np.sqrt((ys[ok] ** 2).mean()), ok.sum()))
def crps(x, y): m = x.shape[1]; s = np.sort(x, 1); w = (2 * np.arange(1, m + 1) - m - 1)[None, :, None] / (m * (m - 1)); return np.abs(x - y[:, None]).mean(1) - (w * s).sum(1)
C = {}
for a, n in enumerate(ARMS):
    x = X[:, a]; s = sh(x[..., :44], x[..., 44:88]); ab = np.where(ok, 100. * ((s.max(-1) >= np.where(ok, ys.max(1), 0)[:, None]).sum(1) < 5), np.nan)
    print(f"{n:7s} strongest / typical %.2f / %.2f | balloons above the 95 %% shear limit %s" % (np.median(s.max(-1)[ok]), np.sqrt((s[ok] ** 2).mean()), ci(ab)))
    T, YT = x[..., 88:132], Y[:, 88:132]; print("        T, balloon minus mean, at km", [h // 1000 for h in HT], np.round(np.nanmean(YT[:, jt] - T[..., jt].mean(1), 0), 2))
    kt = np.isfinite(YT[:, jj]).all(1); print("        coldest 1-18 km above the 95 % limit", ci(np.where(kt, 100. * ((T[..., jj].min(-1) <= np.where(kt, YT[:, jj].min(1), 999)[:, None]).sum(1) < 5), np.nan)))
    C[n] = crps(x, Y)
bands = {"0-1 km": H < 1000, "1-6 km": (H >= 1000) & (H < 6000), "6-12 km": (H >= 6000) & (H < 12000), "12-18 km": H >= 12000}
print("score (CRPS) against served, %, minus is better")
for n in ARMS[1:]:
    for v, o in zip("uvT", (0, 44, 88)):
        r = []
        for q in bands.values():
            k = o + np.flatnonzero(q); a, b = np.nanmean(C[n][:, k], 1), np.nanmean(C["served"][:, k], 1); f = lambda i: 100 * (np.nanmean(a[i]) / np.nanmean(b[i]) - 1); r.append("%+.1f [%+.1f, %+.1f]" % (f(slice(None)), *np.percentile([f(i) for i in B], [2.5, 97.5])))
        print(f"  {n:5s} {v}", dict(zip(bands, r)))
