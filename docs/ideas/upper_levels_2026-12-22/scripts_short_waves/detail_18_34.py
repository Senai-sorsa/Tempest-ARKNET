"""Reference detail layer 18-34 km (row s1.186, opt-in). Turns straight lines between served heights into profiles with real local shear and
stability every 50 m. Table: detail_grad.npz (y4_gradient.py, judge year 0). Only numpy.
draw(b, lat, u, v, T, rng, noise=None) : u, v, T (n, 14) at b["served"] (18...30 km each km, 32, 34 km); returns z (321,), u, v, T (n, 321).
Served heights stay exact; T never falls faster than g/cp where the served layer itself is stable. A layer that is unstable as served stays straight.
noise = (a (n, 320), w (n, 2, 320)) standard normal, to share or correlate draws along a track.
pressure(z, T, p18): hydrostatic, dry. Self-check: python detail_18_34.py"""
import os

import numpy as np

GAM, RD, G0 = 9.80665 / 1004., 287.05, 9.80665


def load(path=None):
    b = dict(np.load(path or os.path.join(os.path.dirname(os.path.abspath(__file__)), "detail_grad.npz")))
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
    r = np.random.default_rng(1)                         # size of a sheet-weighted normal, per belt
    b["sheet"] = [np.quantile(np.abs(r.standard_normal(400000) * np.exp(q * r.standard_normal(400000))), np.linspace(0, 1, 2001)) for q in b["rho"]]
    return b


def draw(b, lat, u, v, T, rng, noise=None):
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
    q = G0 / RD * np.diff(z) * .5 * (1 / T[:, 1:] + 1 / T[:, :-1])
    return p18[:, None] * np.exp(-np.concatenate([np.zeros((len(T), 1)), np.cumsum(q, 1)], 1))


if __name__ == "__main__":
    b = load()
    H = b["served"]
    n, r = 3000, np.random.default_rng(0)
    T = 215 + 1.0 * (H - 18000) / 1000 + r.normal(0, 2, (n, 1)) + r.normal(0, .5, (n, len(H)))
    u, v = (np.cumsum(r.normal(0, 2, (n, len(H))), 1) for _ in range(2))
    z, U, V, TT = draw(b, r.uniform(-90, 90, n), u, v, T, r)
    j = (H - 18000) // 50
    assert np.abs(U[:, j] - u).max() < 1e-9 and np.abs(TT[:, j] - T).max() < 1e-9 and np.abs(V[:, j] - v).max() < 1e-9
    g = np.diff(TT, axis=1) / 50
    assert (g > -GAM).all() and np.isfinite(U).all()
    a, c = pressure(z, TT, np.full(n, 7500.)), pressure(z, np.stack([np.interp(z, H, t) for t in T]), np.full(n, 7500.))
    d = r.permutation(n)
    print("ok: served heights exact, no unstable cell; 100 m step rms wind %.2f m/s (straight %.2f), T %.2f K (straight %.2f); pressure change by the detail: rms %.4f %%"
          % (np.std(U[:, 2::2] - U[:, :-2:2]), np.std(np.diff(u, axis=1)[:, :12] / 10), np.std(TT[:, 2::2] - TT[:, :-2:2]), np.std(np.diff(T, axis=1)[:, :12] / 10), 100 * np.std(a / c - 1)))
