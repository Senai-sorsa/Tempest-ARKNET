"""Opt-in sub-grid wind (GX21 arm P, docs/results/REBUILD_LOCAL_EXPERIMENTS.md): fine-scale u, v structure between the
44 model heights, for flight-sim output grids finer than the model grid. Off by default (monte_carlo/profile subgrid=True).

delta = w - (w linearly interpolated through the model nodes), so every model-height value is untouched; w is a 1-D
fBm-like spectral draw on a 10 m grid (structure function ~ dz^beta) times a per-segment lognormal amplitude exp(s xi - s^2)
(E m^2 = 1, "patchy"). beta, amp (m/s) and s per band are the GX21 fit on GRUAN RS41 2017-21 (wind smoothed ~100 m by GRUAN,
so amplitudes at scales < 100 m are likely low: shortcut, refit on raw 1 s winds if sub-100 m structure matters).
Below 10 m and above 18 km above ground nothing is added. u and v get independent draws.
kind="raw" (FR-3/FR-6 opt-in): broken power-law spectrum refit on raw 1-2 s BUFR sondes (2017-18), so it already holds
every scale a balloon sees down to ~20 m: pair it with Dryden high-passed at 20 m (engine dryden_highpass_m=20).
"""
import numpy as np

from tempest_weather import _core

BANDS = ((0.0, 2000.0), (2000.0, 10000.0), (10000.0, 18000.0))
PARAMS = ((1.04, 0.279, 0.6), (0.89, 0.408, 0.4), (1.18, 0.211, 0.4))   # (beta, amp, s) per band, GX21 P fit
PARAMS_RAW = ((3.1, 1.5, 1500.0, 0.134, 0.6), (2.8, 1.5, 400.0, 0.047, 0.6), (3.1, 1.2, 800.0, 0.248, 0.3))   # (slope < break, slope > break, break wavelength m, amp, s); FR-6 dev
FLAG = {"gx21": "subgrid-wind-gx21-statistical-not-model-output", "raw": "subgrid-wind-gx21raw-statistical-not-model-output"}
H = _core.HEIGHTS.astype(np.float64)
FINE = np.arange(10.0, 18000.1, 10.0)
SEG = np.clip(np.searchsorted(H, FINE, side="right") - 1, 0, len(H) - 2)
NODE = np.searchsorted(FINE, H)
BAND_OF_FINE = np.searchsorted([b for _, b in BANDS[:-1]], 0.5 * (H[SEG] + H[SEG + 1]), side="right")


def _node_interp(x):
    t = (FINE - H[SEG]) / (H[SEG + 1] - H[SEG]); xn = x[..., NODE]
    return xn[..., SEG] * (1 - t) + xn[..., SEG + 1] * t


def _spectral(beta, n, rng, bl=None, lb=None):
    N = 4096; k = np.fft.rfftfreq(N, d=10.0); a = np.zeros_like(k); a[1:] = k[1:] ** (-(beta + 1) / 2)
    if lb:                                                       # broken law: slope bl above the break wavelength lb, beta below
        kb = 1.0 / lb; a[1:] = np.where(k[1:] <= kb, k[1:] ** (-(bl + 1) / 2), kb ** (-(bl + 1) / 2) * (k[1:] / kb) ** (-(beta + 1) / 2))
    z = (rng.standard_normal((n, len(k))) + 1j * rng.standard_normal((n, len(k)))) * a
    return np.fft.irfft(z, n=N)[:, :len(FINE)]


def draw(n, rng, params=PARAMS):
    """n sub-grid draws (n, len(FINE)) in m/s on FINE (m above ground), zero at every model height."""
    d = np.zeros((n, len(FINE)))
    for b, p in enumerate(params):
        beta, amp, s = (p[0], p[3], p[4]) if len(p) == 5 else p
        w = _spectral(beta, n, rng, *(p[1:3] if len(p) == 5 else ())); w = (w - _node_interp(w)) * amp
        if s > 0:
            w = w * np.exp(s * rng.standard_normal((n, len(H) - 1)) - s * s)[:, SEG]
        sel = BAND_OF_FINE == b; d[:, sel] = w[:, sel]
    return d


def add(cols, zq, seed, kind="gx21"):
    """cols {"u", "v": (n, len(zq))} on zq (m above ground) -> same dict with sub-grid u, v added (new arrays). kind "gx21" or "raw"."""
    params = {"gx21": PARAMS, "raw": PARAMS_RAW}[kind]
    rng = np.random.default_rng([int(seed), 21]); n = cols["u"].shape[0]
    zc = np.clip(zq, FINE[0], FINE[-1]); inside = (zq >= FINE[0]) & (zq <= FINE[-1])
    out = dict(cols)
    for c in ("u", "v"):
        d = draw(n, rng, params)
        out[c] = cols[c] + np.where(inside, np.stack([np.interp(zc, FINE, r) for r in d]), 0.0)
    return out


G0, GAMMA_D = 9.80665, 0.0098
T_A = (0.375, 0.268)        # 0m9 / FR-10 R1-S5 shear-sheet T' (K rms) for 0-2 and 2-10 km, fit 2017-18 raw BUFR, judged 2019 (0m9 row)
T_W = (0.95, 0.85)          # sheet weight per band; the rest is an incoherent draw
T_BETA = (None, 2.3)        # own small-scale slope of the incoherent part (None = Hilbert of an independent raw wind draw)
T_TOP = 10000.0             # 10-18 km failed its judge: straight-line T kept above


def _nz(x):
    return x - _node_interp(x)


def _hilbert(x):
    F = np.fft.rfft(x, axis=-1); F[..., 1:] *= -1j; F[..., 0] = 0
    if x.shape[-1] % 2 == 0:
        F[..., -1] = 0
    return np.fft.irfft(F, n=x.shape[-1], axis=-1)


def tprime(u, v, Tl, rng):
    """Opt-in shear-sheet T' (n, len(FINE)) in K below T_TOP, zero at every model height and above. u, v = full fine-grid wind
    (straight-line + raw sub-grid), Tl = straight-line T on FINE. Port of data/kit/rebuild/fr10_tsub.py tprime (sheet arm)."""
    n = len(u); d2 = draw(n, rng, PARAMS_RAW); d3 = draw(n, rng, PARAMS_RAW); phi = rng.uniform(0, np.pi, (n, 3))
    sc = Tl * np.sqrt(np.maximum(G0 / Tl * (np.gradient(Tl, FINE, axis=-1) + GAMMA_D), 1e-5)) / G0   # T N / g
    s2 = np.gradient(u, FINE, axis=-1) ** 2 + np.gradient(v, FINE, axis=-1) ** 2
    sh = _nz(np.cumsum(_nz(s2), -1) * 10.0 * Tl / G0)
    unit = lambda x, sel: x / np.sqrt(np.mean(x[:, sel] ** 2))
    out = np.zeros_like(u)
    for b in range(2):
        sel = BAND_OF_FINE == b
        if T_BETA[b] is not None:
            p = PARAMS_RAW[b]; d2[:, sel] = _nz(_spectral(T_BETA[b], n, rng, p[1], p[2]))[:, sel]; inc = unit(sc * d2, sel)
        else:
            inc = unit(sc * _nz(_hilbert(d2 * np.cos(phi[:, b])[:, None] + d3 * np.sin(phi[:, b])[:, None])), sel)
        out[:, sel] = (T_A[b] * (T_W[b] * unit(sh, sel) + np.sqrt(1 - T_W[b] ** 2) * inc))[:, sel]
    out[:, FINE >= T_TOP] = 0.0
    return out


def add_t(cols, zq, seed):
    """0m9 opt-in: cols after add(..., "raw") plus the un-perturbed wind base -> temp with T' below 10 km; rho rescaled at fixed p
    (ideal gas), sos ~ sqrt(T). cols needs "u", "v", "temp" (K) on zq (m above ground).
    shortcut: the straight-line base is re-sampled from zq, so zq coarser than the model heights loses node detail; use step_m <= 50."""
    rng = np.random.default_rng([int(seed), 109]); inside = (zq >= FINE[0]) & (zq < T_TOP)
    f = lambda x: np.stack([np.interp(FINE, zq, r) for r in x])
    u, v, Tl = f(cols["u"]), f(cols["v"]), _node_interp(f(cols["temp"]))
    tp = tprime(u, v, Tl, rng)
    d = np.where(inside, np.stack([np.interp(np.clip(zq, FINE[0], FINE[-1]), FINE, r) for r in tp]), 0.0)
    out = dict(cols); T1 = cols["temp"] + d
    out["temp"] = T1
    if "rho" in cols:
        out["rho"] = cols["rho"] * cols["temp"] / T1
    if "sos" in cols:
        out["sos"] = cols["sos"] * np.sqrt(T1 / cols["temp"])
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
    r = draw(200, np.random.default_rng(0), PARAMS_RAW); assert np.allclose(r[:, NODE], 0, atol=1e-12)
    import importlib.util, pathlib                                                    # raw kind = the FR-3 kit generator (delta2, no patches) on the same draws
    kit = pathlib.Path(__file__).resolve().parents[1] / "data" / "kit" / "rebuild" / "gx21_raw_refit.py"
    if kit.exists():
        import sys; sys.path.insert(0, str(kit.parent)); spec = importlib.util.spec_from_file_location("rr", kit); rr = importlib.util.module_from_spec(spec); spec.loader.exec_module(rr)
        p0 = tuple(tuple(q[:4]) + (0.0,) for q in PARAMS_RAW)
        assert np.allclose(draw(5, np.random.default_rng(3), p0), rr.delta2([list(q) for q in p0], 5, np.random.default_rng(3), False))
    assert add(c, zq, 1, "raw")["u"][0, 3] != o["u"][0, 3]
    # 0m9 T': zero at nodes and >= 10 km, band rms = T_A, deterministic, input untouched
    rng = np.random.default_rng(5); n = 200
    Tl = np.tile(288.0 - 0.0065 * np.minimum(FINE, 11000.0), (n, 1)); Tl = _node_interp(Tl)
    u = _node_interp(np.tile(5 + FINE / 1000.0, (n, 1))) + draw(n, rng, PARAMS_RAW); v = draw(n, rng, PARAMS_RAW)
    tp = tprime(u, v, Tl, rng)
    assert np.allclose(tp[:, NODE], 0, atol=1e-9) and np.all(tp[:, FINE >= T_TOP] == 0)
    for b in range(2):
        sel = (BAND_OF_FINE == b) & (FINE < T_TOP); assert abs(np.sqrt(np.mean(tp[:, sel] ** 2)) / T_A[b] - 1) < 0.05
    zq = np.arange(0.0, 12001.0, 20.0); ct = {"u": u[:3, ::2][:, :len(zq)], "v": v[:3, ::2][:, :len(zq)], "temp": np.interp(zq, FINE, Tl[0])[None].repeat(3, 0),
          "rho": np.ones((3, len(zq))), "sos": np.full((3, len(zq)), 340.0)}
    ct["u"] = np.stack([np.interp(zq, FINE, r) for r in u[:3]]); ct["v"] = np.stack([np.interp(zq, FINE, r) for r in v[:3]])
    keep = {k: x.copy() for k, x in ct.items()}; a1 = add_t(ct, zq, 7); a2 = add_t(ct, zq, 7)
    assert all(np.array_equal(ct[k], keep[k]) for k in ct) and np.array_equal(a1["temp"], a2["temp"])
    dT = a1["temp"] - ct["temp"]; assert np.all(dT[:, zq >= T_TOP] == 0) and np.all(dT[:, zq < FINE[0]] == 0) and np.abs(dT[:, (zq > 100) & (zq < 9000)]).max() > 0
    assert np.allclose(a1["rho"] * a1["temp"], ct["rho"] * ct["temp"])
    ts = pathlib.Path(__file__).resolve().parents[1] / "data" / "kit" / "rebuild" / "fr10_tsub.py"
    if ts.exists() and kit.exists():                                                  # bit-exact vs the kit sheet arm below 10 km
        spec = importlib.util.spec_from_file_location("ts", ts); tk = importlib.util.module_from_spec(spec); spec.loader.exec_module(tk)
        ref = tk.tprime(u, v, Tl, np.array(T_A + (0.432,)), None, np.random.default_rng(9), 0.0, np.array(T_W + (0.95,)), (u, v), [None, 2.3, 0.6])
        sel = FINE < T_TOP; assert np.array_equal(ref[:, sel], tprime(u, v, Tl, np.random.default_rng(9))[:, sel])


if __name__ == "__main__":
    _check(); print("tempest_arknet.subgrid self-check ok")
