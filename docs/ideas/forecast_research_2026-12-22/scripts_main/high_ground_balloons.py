"""High ground against balloons (follow-up of verify_high_ground.py). Columns the tool refuses, fill = last valid value, present nets unchanged.
Truth = balloons at every usable station above 1.5 km (build_high.py), 00/12 UTC, launch within 1 h, station within 150 m of the grid ground, no held-out station (asserted).
Arms: 0 = net + rep_bias, rep_sd (as served); N = net without the balloon layer; base = raw forecast with shift and sd per level x lead fitted on the same kind of
cases against 2021 balloons. Scored in 2022 at 0-12 km.
RULE (before the run): balloons agree when 0 or N beats base for u, v and T (interval below 0 in at least two of them, none worse with the interval above 0)
and the 90 % coverage of arm 0 is .84-.94. Fewer than 300 soundings in 2022 = weak evidence, whatever the numbers say."""
import os
import numpy as np
import fclib as F
import contextlib, io
with contextlib.redirect_stdout(io.StringIO()):
    from verify_high_ground import run, hold
from tempest.geo import global_store as gs
from tempest.ingest.igra_to_heights import load as igra

HG = os.environ["FC"] + "_high"   # build_high.py: the shared 400 places hold no usable high station (run 1, void)
H = np.asarray(F.HEIGHTS, float); MAXD = np.repeat([40, 40, 20, 200], 44).astype(float)
d = np.load(gs.HRES + "/points.npz")
with np.load(f"{HG}/cube_202201.npz") as z:
    pt, oro = z["point"], z["oro"]
st = d["igra"][pt]; assert not set(d["held_igra"].tolist()) & set(st.tolist())
t = np.load("models/global/modeF_v2_full/tables.npz")


def balloon(s, when, ground):
    f = f"data/igra_heights/{s}.npz"
    if not os.path.exists(f): return None
    q = igra(f); tm = np.asarray(q["time"]).astype("datetime64[h]"); out = {}
    for w in when:
        k = np.flatnonzero(np.abs((tm - w).astype(int)) <= 1)
        if not len(k): continue
        k = k[0]; dz = float(q["elev"][k]) - ground
        if not abs(dz) <= 150: continue
        o = np.full(176, np.nan)
        for n, c in enumerate(("u", "v", "T", "RH")):
            x = np.asarray(q[c][k, :44], float); ok = np.isfinite(x)
            if ok.sum() < 5: continue
            y = np.interp(H - dz, H[ok], x[ok], left=np.nan, right=np.nan)
            y[[np.abs(H[ok] - h).min() > max(300, .1 * h) for h in H - dz]] = np.nan
            if dz > 0: y[H < dz + 10] = np.nan
            o[n * 44:(n + 1) * 44] = y
        out[w] = o
    return out


R = {}
for y in (2021, 2022):
    P = []
    for mo in range(1, 13):
        with np.load(f"{HG}/cube_{y}{mo:02d}.npz") as z:
            ref = np.isnan(z["mu"]).any(-1); k, p = np.nonzero(ref); vi, lead, valid = z["vi"], z["lead_h"], z["valid"].astype("datetime64[h]")
            era = z["obs"][vi[k], p]; P.append((z["err"][k, p].astype("f4") + era, era, p, valid[vi[k]], lead[k])); lat, lon = z["lat"], z["lon"]
    fc, era, p, v, lead = (np.concatenate(c) for c in zip(*P))
    ob = np.full(fc.shape, np.nan)
    for s in np.unique(p):
        j = np.flatnonzero(p == s); b = balloon(st[s], np.unique(v[j]), float(oro[s]))
        for w, o in (b or {}).items(): ob[j[v[j] == w]] = o
    ob[np.abs(ob - era) > MAXD] = np.nan
    ok = np.isfinite(ob).any(-1); fc, ob, p, v, lead = fc[ok], ob[ok], p[ok], v[ok], lead[ok]
    mu, sd = run(hold(fc), lat[p], lon[p], oro[p], v, lead)
    R[y] = (fc - ob, mu, sd, p, v, np.round(lead / 24).astype(int) - 1)
    print(y, "soundings", len(set(zip(p.tolist(), v.tolist()))), "stations", len(np.unique(p)), "ground", np.round(np.sort(oro[np.unique(p)])).astype(int).tolist())
low = np.tile(H <= 12000, 4); e, _, _, _, _, L = R[2021]
bias = np.stack([np.nanmean(e[L == i], 0) for i in range(10)]); s0 = np.stack([np.nanstd(e[L == i], 0) for i in range(10)])
e, mu, sd, p, v, L = R[2022]; vt, iv = np.unique(v, return_inverse=True); sw = np.sqrt(sd ** 2 + t["rep_sd"] ** 2)
base = F.crps(e - bias[L], s0[L]); arms = {"0": (e + mu + t["rep_bias"], sw), "N": (e + mu, sd)}
for gn, w in (("all", oro[p] > -999), ("ground 1.5-3 km", (oro[p] >= 1500) & (oro[p] <= 3000)), ("ground > 3 km", oro[p] > 3000)):
    for tx, a, b in (("d1-10", 0, 9), ("d1-3", 0, 2), ("d4-6", 3, 5), ("d7-10", 6, 9)):
        q = w & (L >= a) & (L <= b)
        if q.sum() < 50: continue
        for k, (r, s) in arms.items():
            c = F.crps(r, s); out = []
            for n, sl in F.VAR.items():
                j = np.arange(sl.start, sl.stop)[low[sl]]; ok = np.isfinite(c[:, j][q]) & np.isfinite(base[:, j][q])
                A = np.bincount(iv[q], np.where(ok, c[:, j][q], 0).sum(1), len(vt)); B = np.bincount(iv[q], np.where(ok, base[:, j][q], 0).sum(1), len(vt))
                g = 100 * (np.array(F.boot(A, B)) - 1); z = (np.abs(r) / s)[:, j][q]
                out.append(f"{n} {g[0]:+.1f} [{g[1]:+.1f},{g[2]:+.1f}] cov {(z[np.isfinite(z)] < 1.645).mean():.3f}")
            print(f"{gn:16s} {tx:6s} arm {k} n={q.sum():5d}", " | ".join(out), flush=True)
