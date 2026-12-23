"""V3 s1.186 opt-in: real detail between the served heights, 18-34 km above ground.

The served column is a straight line between heights 1-2 km apart (18...30 km each km, then 32, 34 km). This draws the local shear and the
local stability every 50 m with the distribution and height links of raw 1-2 s balloons (2017-19), keeps every served height exact and never
makes T fall faster than g/cp where the served layer itself is stable. A served layer that is unstable stays straight.
Port of docs/ideas/upper_levels_2026-12-22/scripts_short_waves/detail_18_34.py (draw, pressure), table detail_grad.npz (y4_gradient.py,
judge year 0). numpy only.

apply(b, cols, zq, lat, seed): cols on zq (m above ground) -> (cols, flag). Adds the departure from the straight line to u, v, temp in
18-34 km; rho follows at fixed p (ideal gas), sos ~ sqrt(T); p is kept (the hydrostatic change at 34 km is < .3 % rms, judged).
Own random stream [seed, 1186]. Columns that do not reach 34 km above ground are returned unchanged, flagged.
"""
import functools

import numpy as np

GAM, RD, G0 = 9.80665 / 1004., 287.05, 9.80665
STREAM = 1186
FLAG = "strat-detail-18-34km-s1186-raw-balloon-shear-stability-statistical-not-model-output"
FLAG_SKIP = "strat-detail-s1186-not-applied-column-below-34km-agl"


@functools.lru_cache(maxsize=4)
def load(path):
    with np.load(path, allow_pickle=False) as z:
        b = {k: z[k] for k in z.files}
    for k in ("QP", "k", "z", "served", "qT", "qW", "acT", "acW", "rho"):
        if k not in b:
            raise ValueError(f"strat detail table {path} lacks {k}")
    zc, H = b["z"][:-1], b["served"]
    b["seg"] = np.searchsorted(H, zc, side="right") - 1
    b["band"] = np.searchsorted([24000, 30000], zc, side="right")
    n, up = len(zc), zc >= 30000
    lag = np.abs(np.subtract.outer(np.arange(n), np.arange(n)))
    two = up[:, None].astype(int) + up

    def root(ac):
        lo, hi = (np.r_[a, np.zeros(n)][:n][lag] for a in ac)
        w, V = np.linalg.eigh(np.where(two == 0, lo, np.where(two == 2, hi, 0.)))
        L = V * np.sqrt(np.maximum(w, 1e-6))
        return L / np.sqrt((L ** 2).sum(1))[:, None]
    b["rT"], b["rW"] = [root(a) for a in b["acT"]], [root(a) for a in b["acW"]]
    b["xs"] = np.linspace(-6, 6, 2401)
    pdf = np.exp(-b["xs"] ** 2 / 2)
    c = np.cumsum(pdf)
    b["ps"] = (c - pdf / 2) / c[-1]
    r = np.random.default_rng(1)                         # size of a sheet-weighted normal, per belt (fixed, as the reference)
    b["sheet"] = [np.quantile(np.abs(r.standard_normal(400000) * np.exp(q * r.standard_normal(400000))), np.linspace(0, 1, 2001))
                  for q in b["rho"]]
    return b


def draw(b, lat, u, v, T, rng, noise=None):
    """u, v, T (n, 15) at b["served"] -> z (321,), u, v, T (n, 321) on the 50 m grid (reference draw, unchanged)."""
    H, seg, n, nc = b["served"], b["seg"], len(T), len(b["seg"])
    belt = (np.abs(lat) >= 25).astype(int) + (np.abs(lat) >= 50)
    a0, w0 = noise if noise is not None else (rng.standard_normal((n, nc)), rng.standard_normal((n, 2, nc)))
    cnt = np.bincount(seg)

    def lm(x):
        return (np.add.reduceat(x, np.r_[0, np.cumsum(cnt)[:-1]], -1) / cnt)[..., seg]
    X = np.stack([u, v, T], 1).astype("f8")
    gm = (np.diff(X, axis=2) / np.diff(H))[..., seg]
    f, e = np.empty((n, nc)), np.empty((n, 2, nc))
    for c in np.unique(belt):
        i = np.where(belt == c)[0]
        a, w = a0[i] @ b["rT"][c].T, w0[i] @ b["rW"][c].T
        w = w * np.exp(b["rho"][c] * a)[:, None]
        w = np.sign(w) * np.interp(np.interp(np.abs(w), b["sheet"][c], .5 + np.linspace(0, 1, 2001) / 2 * .99998), b["ps"], b["xs"])
        for d in range(3):
            k = b["band"] == d
            f[np.ix_(i, k)] = np.interp(np.interp(a[:, k], b["xs"], b["ps"]), b["QP"], b["qT"][c, d])
            e[np.ix_(i, [0, 1], k)] = np.interp(np.interp(w[:, :, k], b["xs"], b["ps"]), b["QP"], b["qW"][c, d])
    k = b["k"][belt][:, :, b["band"]]
    f = np.maximum(1 + k[:, 1] * (f / lm(f) - 1), .02)
    f /= lm(f)
    e = (e - lm(e)) * k[:, :1]
    e -= lm(e)
    st = gm[:, 2] + GAM
    g = np.concatenate([gm[:, :2] + e, np.where(st > 0, st * f - GAM, gm[:, 2])[:, None]], 1)
    Y = np.concatenate([X[:, :, :1], X[:, :, :1] + np.cumsum(g * np.diff(b["z"]), -1)], -1)
    return b["z"], Y[:, 0], Y[:, 1], Y[:, 2]


def pressure(z, T, p18):
    """Hydrostatic, dry: p (n, len(z)) from p18 (n,) at z[0] (reference)."""
    q = G0 / RD * np.diff(z) * .5 * (1 / T[:, 1:] + 1 / T[:, :-1])
    return p18[:, None] * np.exp(-np.concatenate([np.zeros((len(T), 1)), np.cumsum(q, 1)], 1))


def _rows(x, xp, fp):
    return np.stack([np.interp(x, xp, r) for r in fp])


def apply(b, cols, zq, lat, seed):
    """cols {u, v, temp, (rho, sos, ...)}: (n, k) on zq (k,) m above ground -> (new cols, flag); input not modified."""
    zq = np.asarray(zq, float)
    H = b["served"].astype(float)
    if zq.size == 0 or zq.max() < H[-1] - 1e-6 or zq.min() > H[0] + 1e-6:
        return cols, FLAG_SKIP
    u, v, T = (np.asarray(cols[k], float) for k in ("u", "v", "temp"))
    n = len(T)
    uH, vH, TH = (_rows(H, zq, x) for x in (u, v, T))
    rng = np.random.default_rng([int(seed), STREAM])
    z, U, V, TT = draw(b, np.full(n, float(lat)), uH, vH, TH, rng)
    z = z.astype(float)
    inside = (zq >= H[0]) & (zq <= H[-1])
    zi = zq[inside]
    out = dict(cols)
    T1 = T.copy()
    for key, X, Y, XH in (("u", u, U, uH), ("v", v, V, vH), ("temp", T, TT, TH)):
        d = Y - _rows(z, H, XH)                          # departure from the straight line, 0 at the served heights
        new = X.copy()
        new[:, inside] = X[:, inside] + _rows(zi, z, d)
        out[key] = new
        if key == "temp":
            T1 = new
    if "rho" in cols:
        out["rho"] = np.asarray(cols["rho"], float) * T / T1
    if "sos" in cols:
        out["sos"] = np.asarray(cols["sos"], float) * np.sqrt(T1 / T)
    if "speed" in cols:
        out["speed"] = np.hypot(out["u"], out["v"])
    return out, FLAG
