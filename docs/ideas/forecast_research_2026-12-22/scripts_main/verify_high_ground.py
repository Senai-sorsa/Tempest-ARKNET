"""Independent check of F1 in math_probability.md: can the tool serve the columns it refuses (missing top levels)?
Own code; only the loader arithmetic and crps are shared. Fill = hold the last valid value. Baseline = raw forecast with shift and sd per place group x
level x lead fitted on the refused cases of 2021 (group = ground below or above 3 km, so the baseline may adapt to the highest places).
New here: split at 1.5 and 3 km ground, the lowest missing level, and how the same net does on complete columns (does the gain look normal?).
RULE (before the run): confirmed when u, v, T at 0-12 km are each >= 3 % better in 2022 with the interval below 0, in the group above 3 km ground too,
and the 90 % coverage is .86-.94 there."""
import os
import numpy as np
import onnxruntime as ort
import fclib as F
from tempest.forecast import modeF_global as mf

H = F.HEIGHTS
B = "models/global/modeF_v2_full/"
t = np.load(B + "tables.npz")
o = ort.SessionOptions(); o.intra_op_num_threads = 3
nets = [ort.InferenceSession(B + f, o, providers=["CPUExecutionProvider"]) for f in ("corrector.onnx", "corrector_m1.onnx")]


def run(fc, lat, lon, oro, valid, lead):
    x = ((mf.inputs(dict(fc=fc, lat=lat, lon=lon, oro=oro, valid=valid, lead_h=lead)) - t["xm"]) / t["xs"]).astype("f4")
    q = [s.run(None, {"x": x})[0] for s in nets]
    m = [a[:, :176] * t["ys"] for a in q]; s = [np.exp(np.clip(a[:, 176:], -7, 5)) * t["ys"] for a in q]
    return (m[0] + m[1]) / 2, np.sqrt((s[0] ** 2 + s[1] ** 2) / 2 + ((m[0] - m[1]) / 2) ** 2)


def hold(fc):
    a = fc.reshape(-1, 4, 44).copy()
    last = np.where(np.isfinite(a), np.arange(44), 0); last = np.maximum.accumulate(last, -1)
    return np.take_along_axis(a, last, -1).reshape(fc.shape)


rows = {2021: [], 2022: []}
lowest = 99999
for y in rows:
    for mo in range(1, 13):
        with np.load(f"{os.environ['FC']}/cube_{y}{mo:02d}.npz") as z:
            obs, err, vi, lead = z["obs"], z["err"].astype("f4"), z["vi"], z["lead_h"]; ref = np.isnan(z["mu"]).any(-1)
            lat, lon, oro, valid = z["lat"], z["lon"], z["oro"], z["valid"]
        k, p = np.nonzero(ref)   # refused = the served net got an incomplete forecast (run 1 also asked for complete truth: wrong filter, 300 cases)
        ob = obs[vi[k], p]; fc = err[k, p] + ob
        gap = np.isnan(fc).reshape(-1, 4, 44).any(1); lowest = min(lowest, H[gap.argmax(1)].min())
        assert (np.diff(gap.astype(int), axis=1) >= 0).all(), "gap is not at the top only"
        mu, sd = run(hold(fc), lat[p], lon[p], oro[p], valid[vi[k]], lead[k])
        rows[y].append((fc - ob, mu, sd, oro[p], np.round(lead[k] / 24).astype(int) - 1, valid[vi[k]]))
R = {y: [np.concatenate(c) for c in zip(*v)] for y, v in rows.items()}
print("refused cases", {y: len(v[0]) for y, v in R.items()}, "lowest missing level", lowest, "m")
grp = lambda oro: (oro > 3000).astype(int)
bias = np.full((2, 10, 176), np.nan); sdb = bias.copy()
e, _, _, oro, L, _ = R[2021]
for g in (0, 1):
    for d in range(10):
        q = e[(grp(oro) == g) & (L == d)]; bias[g, d] = np.nanmean(q, 0); sdb[g, d] = np.nanstd(q, 0)
e, mu, sd, oro, L, V = R[2022]
g = grp(oro); base = F.crps(e - bias[g, L], sdb[g, L]); net = F.crps(e + mu, sd); z = np.abs(e + mu) / sd
vt, iv = np.unique(V, return_inverse=True)


def rep(name, w):
    out = []
    for v, s in F.VAR.items():
        c = np.arange(s.start, s.stop)[H <= 12000]
        a, b = net[:, c][w], base[:, c][w]; ok = np.isfinite(a) & np.isfinite(b)
        A = np.bincount(iv[w], np.where(ok, a, 0).sum(1), len(vt)); Bb = np.bincount(iv[w], np.where(ok, b, 0).sum(1), len(vt))
        q = 100 * (np.array(F.boot(A, Bb)) - 1); zz = z[:, c][w]
        out.append(f"{v} {q[0]:+.1f} [{q[1]:+.1f},{q[2]:+.1f}] cov {(zz[np.isfinite(zz)] < 1.645).mean():.3f}")
    print(f"{name:28s} n={w.sum():6d} places={len(np.unique(oro[w])):3d}", " | ".join(out), flush=True)


bands = {"all": oro > -999, "ground < 1.5 km": oro < 1500, "1.5-3 km": (oro >= 1500) & (oro <= 3000), "> 3 km": oro > 3000}
for n, w in bands.items():
    rep(n, w)
for n, w in (("> 3 km", oro > 3000), ("<= 3 km", oro <= 3000)):
    for tx, a, b in (("d1-3", 0, 2), ("d4-6", 3, 5), ("d7-10", 6, 9)):
        rep(f"{n} {tx}", w & (L >= a) & (L <= b))
# the same net on complete columns, same kind of baseline (one group): is the gain on refused columns normal?
num = {v: [] for v in F.VAR}; den = {v: [] for v in F.VAR}; s1 = s2 = n1 = 0
for y in (2021, 2022):
    for mo in range(1, 13):
        with np.load(f"{os.environ['FC']}/cube_{y}{mo:02d}.npz") as z:
            err, mu, sd = (z[k].astype("f4") for k in ("err", "mu", "sd")); good = np.isfinite(mu).all((0, 2)) & np.isfinite(err).all((0, 2)); n = len(z["valid"])
        r = err[:, good].reshape(n, 10, -1, 176); m = mu[:, good].reshape(r.shape); s = sd[:, good].reshape(r.shape)
        if y == 2021:
            s1 = s1 + r.sum((0, 2), dtype=float); s2 = s2 + (r.astype(float) ** 2).sum((0, 2)); n1 += n * r.shape[2]
        else:
            b0 = s1 / n1; q0 = np.sqrt(s2 / n1 - b0 ** 2)
            a, b = F.crps(r + m, s), F.crps(r - b0[None, :, None], q0[None, :, None])
            for v, sl in F.VAR.items():
                c = np.arange(sl.start, sl.stop)[H <= 12000]; num[v].append(a[..., c].mean((1, 2, 3))); den[v].append(b[..., c].mean((1, 2, 3)))
print("complete columns, same net   ", " | ".join("%s %+.1f [%+.1f,%+.1f]" % (v, *(100 * (np.array(F.boot(np.concatenate(num[v]), np.concatenate(den[v]))) - 1))) for v in F.VAR))
