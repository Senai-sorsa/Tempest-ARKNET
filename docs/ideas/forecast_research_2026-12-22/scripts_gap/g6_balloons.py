"""B4 (balloon truth): served net + rep_bias, rep_sd against the balloons at the sample's places, 2021 and 2022 (00/12 UTC valid times, launch within 1 h).
Sample places hold no held-out station. Heights: balloon above the station, shifted to the grid ground by the elevation difference, no launch with |dz| > 150 m.
Place offsets: 2021 mean of z per station x column (lead group), shrunk by split-half covariance, tested in 2022.
Kill rule (before the run): worth having at <= -1 % CRPS with a 95 % interval below 0."""
import numpy as np, os
from gap import *
from tempest.geo import global_store as gs
from tempest.ingest.igra_to_heights import load as igra
A, B = load(2021), load(2022); lat, lon, oro = A["lat"], A["lon"], A["oro"]; t = np.load("models/global/modeF_v2_full/tables.npz")
FCD = os.environ["FC"]; pt = np.load(f"{FCD}/cube_202201.npz")["point"]; d = np.load(gs.HRES + "/points.npz"); st = d["igra"][pt]; held = set(d["held_igra"].tolist()); assert not held & set(st.tolist())
H = np.asarray(HEIGHTS, float)
def obs(S, yr):
    o = np.full((len(S["valid"]), 400, 176), np.nan, np.float32); v = S["valid"].astype("datetime64[h]")
    for p, s in enumerate(st):
        f = f"data/igra_heights/{s}.npz"
        if not os.path.exists(f): continue
        q = igra(f); tm = np.asarray(q["time"]).astype("datetime64[h]"); y = np.flatnonzero(tm.astype("datetime64[Y]").astype(int) + 1970 == yr)
        if not len(y): continue
        for i, w in enumerate(v):
            k = y[np.abs((tm[y] - w).astype(int)) <= 1]
            if not len(k): continue
            k = k[np.argmin(np.abs((tm[k] - w).astype(int)))]; dz = float(q["elev"][k]) - float(oro[p])
            if not abs(dz) <= 150: continue
            for n, c in enumerate("u v T RH".split()):
                x = np.asarray(q[c][k, :44], float); ok = np.isfinite(x)
                if ok.sum() < 5: continue
                z = np.interp(H - dz, H[ok], x[ok], left=np.nan, right=np.nan); near = np.array([np.abs(H[ok] - h).min() <= max(300, .1 * h) for h in H - dz]); z[~near] = np.nan
                if dz > 0: z[(H < dz + 10)] = np.nan
                o[i, p, n * 44:(n + 1) * 44] = z
    return o
OB = [obs(S, y) for S, y in ((A, 2021), (B, 2022))]
MAXD = np.repeat([40, 40, 20, 200], 44)
print("soundings", [int(np.isfinite(o[:, :, 88:132]).any(-1).sum()) for o in OB], "stations", [int(np.isfinite(o[:, :, 88:132]).any((0, 2)).sum()) for o in OB])
rs = [(S["obs"][:, None] + S["err"] + S["mu"] + t["rep_bias"].astype(np.float32) - o[:, None]) for S, o in zip((A, B), OB)]
for r, S in zip(rs, (A, B)): r[np.abs(S["obs"][:, None] - 0) > 1e9] = np.nan
gross = [np.abs(S["obs"] - o) > MAXD for S, o in zip((A, B), OB)]
for r, q in zip(rs, gross): r[np.broadcast_to(q[:, None], r.shape)] = np.nan
sd = [np.sqrt(S["sd"] ** 2 + t["rep_sd"].astype(np.float32) ** 2) for S in (A, B)]
print("gross balloon-ERA5 differences dropped, share", [f"{q.mean():.5f}" for q in gross])
for ln, ls in {"d1": [0], "d2-3": [1, 2], "d4-6": [3, 4, 5], "d7-10": [6, 7, 8, 9]}.items():
    ra, rb, sa, sb = rs[0][:, ls], rs[1][:, ls], sd[0][:, ls], sd[1][:, ls]; za = np.nanmean(ra / sa, 1); c0 = crps(rb, sb)
    n = np.isfinite(za).sum(0); m = np.nanmean(za, 0); w0 = np.nansum(za, (0,)).sum(0) / n.sum(0); dd = np.nan_to_num(m - w0); off = np.zeros((400, 176)); sh = {}
    h = [np.nanmean(za[s::4], 0) if False else np.nanmean(za[np.arange(len(za)) // 2 % 2 == s], 0) for s in (0, 1)]
    for c, j in CO.items():
        a, b = h[0][:, j] - np.nanmean(h[0][:, j], 0), h[1][:, j] - np.nanmean(h[1][:, j], 0); tau = max(np.nanmean(a * b), 0); vn = np.nanmean(np.nanvar(za[:, :, j], 0))
        k = tau / (tau + vn / np.maximum(n[:, j], 1)); off[:, j] = dd[:, j] * k; sh[c] = (np.sqrt(tau), k[n[:, j] > 5].mean())
    c1 = crps(rb - off * sb, sb); cg = crps(rb - w0 * sb, sb)
    for c, j in CO.items():
        q = np.isfinite(rb[..., j]); print(f"{ln:6s} {c:8s} CRPS {np.nanmean(c0[..., j]):6.3f} mean z {np.nanmean(rb[..., j]/sb[..., j]):+.3f} spread/err {np.sqrt(np.nanmean(np.where(q, sb[..., j]**2, np.nan))/np.nanmean(rb[..., j]**2)):.2f} | global shift {g(boot(cg[..., j], c0[..., j]))} | + place {g(boot(c1[..., j], c0[..., j]))} | place sd {sh[c][0]:.2f} of a sd, weight {sh[c][1]:.2f}")
