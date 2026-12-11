"""Opt-in sub-grid wind (GX21 arm P, docs/results/REBUILD_LOCAL_EXPERIMENTS.md): fine-scale u, v structure between the
44 model heights, for flight-sim output grids finer than the model grid. Off by default (monte_carlo/profile subgrid=True).

delta = w - (w linearly interpolated through the model nodes), so every model-height value is untouched; w is a 1-D
fBm-like spectral draw on a 10 m grid (structure function ~ dz^beta) times a per-segment lognormal amplitude exp(s xi - s^2)
(E m^2 = 1, "patchy"). beta, amp (m/s) and s per band are the GX21 fit on GRUAN RS41 2017-21 (wind smoothed ~100 m by GRUAN,
so amplitudes at scales < 100 m are likely low: shortcut, refit on raw 1 s winds if sub-100 m structure matters).
Below 10 m and above 18 km above ground nothing is added. u and v get independent draws.
"""
import numpy as np

from tempest_weather import _core

BANDS = ((0.0, 2000.0), (2000.0, 10000.0), (10000.0, 18000.0))
PARAMS = ((1.04, 0.279, 0.6), (0.89, 0.408, 0.4), (1.18, 0.211, 0.4))   # (beta, amp, s) per band, GX21 P fit
H = _core.HEIGHTS.astype(np.float64)
FINE = np.arange(10.0, 18000.1, 10.0)
SEG = np.clip(np.searchsorted(H, FINE, side="right") - 1, 0, len(H) - 2)
NODE = np.searchsorted(FINE, H)
BAND_OF_FINE = np.searchsorted([b for _, b in BANDS[:-1]], 0.5 * (H[SEG] + H[SEG + 1]), side="right")


def _node_interp(x):
    t = (FINE - H[SEG]) / (H[SEG + 1] - H[SEG]); xn = x[..., NODE]
    return xn[..., SEG] * (1 - t) + xn[..., SEG + 1] * t


def _spectral(beta, n, rng):
    N = 4096; k = np.fft.rfftfreq(N, d=10.0); a = np.zeros_like(k); a[1:] = k[1:] ** (-(beta + 1) / 2)
    z = (rng.standard_normal((n, len(k))) + 1j * rng.standard_normal((n, len(k)))) * a
    return np.fft.irfft(z, n=N)[:, :len(FINE)]


def draw(n, rng, params=PARAMS):
    """n sub-grid draws (n, len(FINE)) in m/s on FINE (m above ground), zero at every model height."""
    d = np.zeros((n, len(FINE)))
    for b, (beta, amp, s) in enumerate(params):
        w = _spectral(beta, n, rng); w = (w - _node_interp(w)) * amp
        if s > 0:
            w = w * np.exp(s * rng.standard_normal((n, len(H) - 1)) - s * s)[:, SEG]
        sel = BAND_OF_FINE == b; d[:, sel] = w[:, sel]
    return d


def add(cols, zq, seed):
    """cols {"u", "v": (n, len(zq))} on zq (m above ground) -> same dict with sub-grid u, v added (new arrays)."""
    rng = np.random.default_rng([int(seed), 21]); n = cols["u"].shape[0]
    zc = np.clip(zq, FINE[0], FINE[-1]); inside = (zq >= FINE[0]) & (zq <= FINE[-1])
    out = dict(cols)
    for c in ("u", "v"):
        d = draw(n, rng)
        out[c] = cols[c] + np.where(inside, np.stack([np.interp(zc, FINE, r) for r in d]), 0.0)
    return out


def _check():
    rng = np.random.default_rng(0); d = draw(300, rng)
    assert np.allclose(d[:, NODE], 0, atol=1e-12)                                   # model heights untouched
    assert BAND_OF_FINE[FINE < 1900].max() == 0 and BAND_OF_FINE[FINE > 10600].min() == 2
    k = 20; m = (FINE[:-k] >= 2000) & (FINE[:-k] + 200 <= 10000)                        # 200 m increments, 2-10 km
    sd = np.std((d[:, k:] - d[:, :-k])[:, m]); assert abs(sd / 1.44 - 1) < 0.1, sd   # GX21 P: 1.743 sqrt(1.018^2 - 0.596^2) = 1.44 m/s
    zq = np.array([0.0, 5.0, 10.0, 75.0, 2250.0, 18000.0, 18500.0]); c = {"u": np.zeros((3, 7)), "v": np.ones((3, 7))}
    o = add(c, zq, 1); o2 = add(c, zq, 1)
    assert np.array_equal(o["u"], o2["u"]) and np.all(o["u"][:, [0, 1, 2, 5, 6]] == 0) and np.all(o["u"][:, [3, 4]] != 0)
    assert np.all(c["u"] == 0)                                                        # input not modified


if __name__ == "__main__":
    _check(); print("tempest_arknet.subgrid self-check ok")
