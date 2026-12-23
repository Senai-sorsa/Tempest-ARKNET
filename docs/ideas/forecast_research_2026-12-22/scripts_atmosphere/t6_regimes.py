"""T6: is the served net's mean / spread still conditionally wrong inside weather regimes read from the forecast column? One month in memory at a time.
Per zone x lead: 5 classes of each index (edges 2021), own shift and scale of z per variable x band, against one shift and scale. Placebo: index of another valid time."""
import numpy as np
from fclib import load, crps, boot, VAR, BANDS, HEIGHTS
H = np.asarray(HEIGHTS, float); g = 9.81


def at(z):
    return np.abs(H - z).argmin()


hs = {(v, b): np.arange(44)[(H >= lo) & (H <= hi)][::2] + 44 * i for i, v in enumerate(VAR) for b, (lo, hi) in BANDS.items()}
IDX = ("eady", "jet", "u5.5", "wcb", "lapse", "moist", "u17", "tropop", "inv", "llj", "richmin")


def index(c):
    f = np.nan_to_num((c["obs"][:, None] + c["err"]).astype(np.float32)); u, v, T, RH = (f[..., s] for s in VAR.values()); sp = np.hypot(u, v)
    th = T + g / 1004 * H                                            # static energy / cp, stands in for potential temperature
    a, b = at(1500), at(7000); N2 = np.clip(g / T[..., a] * (th[..., b] - th[..., a]) / (H[b] - H[a]), 2e-5, None)
    k = np.flatnonzero((H >= 5000) & (H <= 14000)); dz = np.diff(H[k])
    richardson = g / T[..., k[:-1]] * np.diff(th[..., k], axis=-1) / dz / ((np.diff(u[..., k], axis=-1) / dz) ** 2 + (np.diff(v[..., k], axis=-1) / dz) ** 2 + 1e-6)
    up = np.flatnonzero((H >= 6000) & (H <= 17900)); pole = v * np.sign(c["lat"])[:, None]
    return np.stack([np.hypot(u[..., b] - u[..., a], v[..., b] - v[..., a]) / (H[b] - H[a]) / np.sqrt(N2), sp[..., k].max(-1), u[..., at(5500)],
                     (pole * RH)[..., (H >= 1000) & (H <= 5000)].mean(-1), T[..., at(1000)] - T[..., at(8000)], RH[..., (H >= 1000) & (H <= 8000)].mean(-1), u[..., at(17000)],
                     H[up][np.argmax(np.diff(T[..., up], axis=-1) / np.diff(H[up]) > -.002, -1)], T[..., at(1000)] - T[..., at(100)],
                     sp[..., H <= 1500].max(-1) - sp[..., at(3000)], richardson.min(-1)], -1)


J = {y: np.concatenate([index(load(y, [m])) for m in range(1, 13)]) for y in (2021, 2022)}
lat = load(2021, [1])["lat"]; zone = np.digitize(np.abs(lat), [25, 60]); zn = ("tropics", "mid", "polar"); nJ = len(IDX)
Q = {}
for y in J:
    for pl in (0, 1):
        x = np.roll(J[y], pl, 0); q = np.zeros(x.shape, np.int8)
        for z in range(3):
            for l in range(10):
                ed = np.quantile(J[2021][:, l][:, zone == z], [.2, .4, .6, .8], axis=(0, 1))
                q[:, l][:, zone == z] = (x[:, l][:, zone == z][None] > ed[:, None, None]).sum(0)
        Q[y, pl] = q
cells = list(hs); A = np.zeros((2, nJ, len(cells), 3, 10, 5, 3)); t = 0
for m in range(1, 13):
    c = load(2021, [m]); z = np.clip((c["err"] + c["mu"]) / c["sd"], -8, 8); n = len(z)
    for ci, ce in enumerate(cells):
        x = z[..., hs[ce]]; ok = np.isfinite(x); x0 = np.where(ok, x, 0); s = np.stack([ok.sum(-1), x0.sum(-1), (x0 ** 2).sum(-1)], -1).astype(float)      # valid, lead, place, 3
        for pl in (0, 1):
            for j in range(nJ):
                k = (zone[None, None] * 50 + np.arange(10)[None, :, None] * 5 + Q[2021, pl][t:t + n, ..., j]).ravel()
                A[pl, j, ci] += np.stack([np.bincount(k, s[..., a].ravel(), 150) for a in range(3)], -1).reshape(3, 10, 5, 3)
    t += n


def ms(S):
    N = np.maximum(S[..., 0], 1); a = S[..., 1] / N
    return a, np.sqrt(np.maximum(S[..., 2] / N - a ** 2, .01))


B = ms(A.sum(-2, keepdims=True)); M = ms(A); tot = {}; t = 0
for m in range(1, 13):
    c = load(2022, [m]); r, sd = c["err"] + c["mu"], c["sd"]; n = len(r); zz = np.broadcast_to(zone[None, None], r.shape[:3]); ll = np.broadcast_to(np.arange(10)[None, :, None], r.shape[:3])
    for ci, ce in enumerate(cells):
        x, s = r[..., hs[ce]], sd[..., hs[ce]]

        def f(a, b):
            return np.nanmean(crps(x - s * a[..., None], s * b[..., None]), -1).astype(np.float32)
        tot.setdefault((ci, "b"), []).append(f(B[0][0, 0, ci][zz, ll, 0], B[1][0, 0, ci][zz, ll, 0]))
        for pl in (0, 1):
            for j in range(nJ):
                q = Q[2022, pl][t:t + n, ..., j]; tot.setdefault((ci, pl, j), []).append(f(M[0][pl, j, ci][zz, ll, q], M[1][pl, j, ci][zz, ll, q]))
    t += n
tot = {k: np.concatenate(v) for k, v in tot.items()}; best = []
print("CRPS change %, all places; index (placebo); * = interval below 0")
for gn, sl in (("d1-3", slice(0, 3)), ("d4-6", slice(3, 6)), ("d7-10", slice(6, 10))):
    print(gn + " " * 10 + "".join(f"{i:>14s}" for i in IDX))
    for ci, ce in enumerate(cells):
        b = tot[ci, "b"][:, sl]; o = f"{ce[0]:2s} {ce[1]:6s}   "
        for j in range(nJ):
            e, p = boot(tot[ci, 0, j][:, sl], b), boot(tot[ci, 1, j][:, sl], b); star = "*" if e[2] < 1 else " "
            o += f"{100 * (e[0] - 1):+7.2f}{star}({100 * (p[0] - 1):+.1f})"
            for z in range(3):
                w = zone == z; e, p = (boot(tot[ci, a, j][:, sl][:, :, w], b[:, :, w]) for a in (0, 1))
                best.append((100 * (e[0] - 1), 100 * (e[2] - 1), IDX[j], ce, gn, zn[z], 100 * (p[0] - 1)))
        print(o, flush=True)
print("\n15 largest single cells: change, upper end, index, cell, lead, zone, placebo")
for x in sorted(best, key=lambda x: x[0])[:15]:
    print(f"{x[0]:+.2f} {x[1]:+.2f}", *x[2:6], f"{x[6]:+.2f}")
