"""Test D: a forecast for high ground. The served tool refuses a place when any level is missing (forecast levels stop at 50 hPa, the
profile top is 18 km above ground), and such rows were dropped in training. Missing-data view (Rubin): the gap depends only on ground
height and pressure, both known, so the levels below can be served if the input gap is filled sensibly.
Fill the missing top input levels, run the two served nets unchanged, output valid levels only.
Fills: H = hold the last valid value; M = the net's own input mean; I = last valid value + mean 2021 step of complete places within 10 deg of latitude.
KILL RULE (before the run): dead unless one fill, on the places the tool refuses, 2022, all leads, beats the raw forecast with shift and
scale per level x lead fitted on THESE places in 2021 (dull) by >= 3 % CRPS with CI < 0 for u, v and T over 0-12 km, with 90 % coverage .86-.94 for each variable.
Control: complete places with the levels >= 14.5 km masked and filled, against the true served output (what the gap itself costs)."""
import os, numpy as np, onnxruntime as ort, fclib as F
from tempest.forecast import modeF_global as mf
H = F.HEIGHTS; K = len(H); B = "models/global/modeF_v2_full/"; t = np.load(B + "tables.npz"); xm, xs, ys = t["xm"], t["xs"], t["ys"]
o = ort.SessionOptions(); o.intra_op_num_threads = 3
S = [ort.InferenceSession(B + f, o, providers=["CPUExecutionProvider"]) for f in ("corrector.onnx", "corrector_m1.onnx")]


def net(fc, m):
    n, P = fc.shape[:2]; r = dict(fc=fc.reshape(-1, 176), lat=np.tile(m["lat"], n), lon=np.tile(m["lon"], n), oro=np.tile(m["oro"], n), valid=np.repeat(m["valid"], P), lead_h=np.repeat(m["lead_h"], P))
    x = ((mf.inputs(r) - xm) / xs).astype("f4"); q = [s.run(None, {"x": x})[0] for s in S]
    mu = np.stack([a[:, :176] * ys for a in q]); sd = np.stack([np.exp(np.clip(a[:, 176:], -7, 5)) * ys for a in q])
    return mu.mean(0).reshape(fc.shape), np.sqrt((sd ** 2).mean(0) + mu.var(0)).reshape(fc.shape)


def month(ym):
    with np.load(f"{os.environ['FC']}/cube_{ym}.npz") as z:
        c = len(z["valid"]); obs = np.repeat(z["obs"], 10, 0); m = dict(valid=np.repeat(z["valid"], 10), lead_h=z["lead_h"].ravel(), **{k: z[k] for k in ("lat", "lon", "oro")})
        return obs + z["err"].astype("f4"), obs, z["mu"].astype("f4"), z["sd"].astype("f4"), m, c


def fill(fc, kind, step=None):
    a = fc.reshape(*fc.shape[:2], 4, K).copy()
    for k in range(1, K):
        g = np.isnan(a[..., k])
        if kind == "M": a[..., k] = np.where(g, xm[7:183].reshape(4, K)[:, k], a[..., k])
        else: a[..., k] = np.where(g, a[..., k-1] + (step[:, :, k] if kind == "I" else 0), a[..., k])
    return a.reshape(fc.shape)


months = lambda y: [f"{y}{i:02d}" for i in range(1, 13)]
miss = None; ss = 0; nn = 0
for ym in months(2021):
    fc, obs, mu, sd, m, c = month(ym); b = np.isnan(fc).any((0, 2)); miss = b if miss is None else miss | b
    full = ~np.isnan(fc).any((0, 2)); W = (np.abs(m["lat"][:, None] - m["lat"]) < 10) & full; d = np.nan_to_num(np.diff(fc.reshape(*fc.shape[:2], 4, K), axis=-1, prepend=np.nan).mean(0))
    ss += np.einsum("pq,qvk->pvk", W.astype(float), d); nn += W.sum(1)
step = ss / np.maximum(nn, 1)[:, None, None]; bad = np.flatnonzero(miss); print("refused places (some or all times)", len(bad), "ground", np.round(np.quantile(m["oro"][bad], [0, .5, 1])), "smallest neighbour count", int(nn[bad].min()))
sub = lambda m, p: {**m, **{k: m[k][p] for k in ("lat", "lon", "oro")}}
fc, obs, mu, sd, m, c = month("202207"); good = np.setdiff1d(np.arange(400), bad); a, s = net(fc[:, good], sub(m, good)); print("check: my net run vs the stored output, max |mu diff| / ys", float(np.max(np.abs(a - mu[:, good]) / ys)), flush=True)
res = {}
for y in (2021, 2022):
    for ym in months(y):
        fc, obs, mu, sd, m, c = month(ym); e = fc[:, bad] - obs[:, bad]; gone = np.isnan(fc[:, bad]).any(-1); e[~gone] = np.nan      # only the cases the tool refuses
        res.setdefault((y, "raw"), []).append(e.reshape(c, 10, len(bad), 176))
        for k in "HMI":
            a, s = net(fill(fc[:, bad], k, step[bad]), sub(m, bad)); res.setdefault((y, k), []).append((e + a).reshape(c, 10, len(bad), 176)); res.setdefault((y, k, "s"), []).append(s.reshape(c, 10, len(bad), 176))
        if ym in ("202201", "202207"):
            hi = good[m["oro"][good] > 500]; x = fc[:, hi].copy(); x[..., np.tile(H >= 14500, 4)] = np.nan
            for k in "HMI":
                a, s = net(fill(x, k, step[hi]), sub(m, hi)); r0 = fc[:, hi] - obs[:, hi]; low = np.tile(H < 14500, 4)
                q, q0 = F.crps(r0 + a, s), F.crps(r0 + mu[:, hi], sd[:, hi]); q[..., ~low] = np.nan; q0[..., ~low] = np.nan
                print("control", ym, k, {v: round(100 * float(np.nanmean(q[..., w]) / np.nanmean(q0[..., w]) - 1), 2) for v, w in F.VAR.items()}, flush=True)
R = {k: np.concatenate(v).astype("f4") for k, v in res.items()}; res = None
ms = lambda a: np.nanmean(a, (0, 2), dtype=float)
b0 = ms(R[2021, "raw"]); s0 = np.sqrt(ms((R[2021, "raw"] - b0[None, :, None]) ** 2)); r = R[2022, "raw"] - b0[None, :, None]; dull = F.crps(r, np.broadcast_to(s0[None, :, None], r.shape).astype("f4"))
low = H <= 12000
def rep(name, r, sd):
    q = F.crps(r, sd)
    for L, tx in ((slice(0, 10), "d1-10"), (slice(0, 3), "d1-3"), (slice(3, 6), "d4-6"), (slice(6, 10), "d7-10")):
        out = []
        for v, w in F.VAR.items():
            i = np.arange(w.start, w.stop)[low]; g = F.boot(np.nanmean(q[:, L][..., i], (1, 2, 3)), np.nanmean(dull[:, L][..., i], (1, 2, 3))); z = (np.abs(r) / sd)[:, L][..., i]
            out.append(f"{v} {100*(g[0]-1):+.1f} [{100*(g[1]-1):+.1f},{100*(g[2]-1):+.1f}] cov {np.mean(z[np.isfinite(z)] < 1.645):.3f}")
        print(f"{name:26s} {tx:6s}", " | ".join(out), flush=True)
    c, d = F.cells(q), F.cells(dull); print("    cells %", {k: round(100 * (c[k] / d[k] - 1), 1) for k in c})
for k in "HMI":
    rep(f"net, fill {k}", R[2022, k], R[2022, k, "s"])
    b = ms(R[2021, k]); f = np.sqrt(ms(((R[2021, k] - b[None, :, None]) / R[2021, k, "s"]) ** 2)); rep(f"net, fill {k} + 2021 shift", R[2022, k] - b[None, :, None].astype("f4"), R[2022, k, "s"] * f[None, :, None].astype("f4"))
