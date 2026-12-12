"""G6: dryden.synthesize(spectrum='karman') keeps the turbulence envelopes (sigma(z)) and gives a correlation that falls with separation; the default ('dryden') is unchanged."""
import numpy as np
import pytest

from tempest_weather.flight import dryden


def _inputs(n=400):
    z = np.array([10.0, 50, 100, 200, 300, 500, 750, 1000, 1500, 2000])
    u = np.tile(np.linspace(4, 14, len(z)), (n, 1))
    v = np.zeros_like(u)
    T = np.tile(np.linspace(300, 285, len(z)), (n, 1))
    return z, u, v, T


def test_karman_keeps_sigma_and_decorrelates():
    z, u, v, T = _inputs()
    out = dryden.synthesize(z, u, v, T, dz=5.0, seed=1, spectrum="karman")
    zf = out["z"]
    for comp, sig in (("w_turb", "sigma_w"), ("u_turb", "sigma_u")):
        x = out[comp]
        ratios = [x[:, int(np.argmin(np.abs(zf - h)))].std() / out[sig][:, int(np.argmin(np.abs(zf - h)))].mean() for h in (20, 100, 300, 500, 1500)]
        assert abs(np.mean(ratios) - 1.0) < 0.06                               # envelope kept on average (a per-row sample normalisation overstated it by about 10 %)
        i = int(np.argmin(np.abs(zf - 300.0)))
        c_near = np.corrcoef(x[:, i], x[:, i + 1])[0, 1]
        c_far = np.corrcoef(x[:, i], x[:, min(i + 200, x.shape[1] - 1)])[0, 1]
        assert c_near > 0.8 and c_far < c_near
    with pytest.raises(ValueError):
        dryden.synthesize(z, u, v, T, spectrum="nonsense")


def test_default_is_unchanged():
    z, u, v, T = _inputs(20)
    a = dryden.synthesize(z, u, v, T, dz=5.0, seed=3)
    b = dryden.synthesize(z, u, v, T, dz=5.0, seed=3, spectrum="dryden", uw_corr=None)
    assert all(np.array_equal(a[k], b[k]) for k in ("u_turb", "v_turb", "w_turb"))


def test_highpass_is_opt_in():
    """FR-6 scale ledger: highpass_m=None is bit-for-bit; highpass_m=20 removes horizontal turbulence wavelengths > 20 m, w untouched."""
    H = np.array([10.0, 500.0, 1500.0, 3000.0]); N = 4
    u = np.tile([2.0, 8.0, 12.0, 15.0], (N, 1)); T = np.tile([288.0, 285.0, 278.0, 268.0], (N, 1))
    a = dryden.synthesize(H, u, 0.3 * u, T, dz=2.0, seed=1, run_id=0, exact_ar=True)
    b = dryden.synthesize(H, u, 0.3 * u, T, dz=2.0, seed=1, run_id=0, exact_ar=True, highpass_m=None)
    c = dryden.synthesize(H, u, 0.3 * u, T, dz=2.0, seed=1, run_id=0, exact_ar=True, highpass_m=20)
    assert all(np.array_equal(a[k], b[k]) for k in a) and np.array_equal(a["w_turb"], c["w_turb"])
    F = np.abs(np.fft.rfft(c["u_turb"], axis=1)); k = np.fft.rfftfreq(c["u_turb"].shape[1], d=2.0)
    assert F[:, k < 1 / 20].max() < 1e-9 and c["u_turb"].std() < a["u_turb"].std()


def test_l_blend_is_opt_in_and_c1():
    """FR-8 R2-S4: l_blend=None is bit-for-bit; l_blend="pbl" removes the MIL slope breaks (304.8 m, 609.6 m) above 20 m."""
    H = np.array([10.0, 500.0, 1500.0, 3000.0]); N = 2
    u = np.tile([2.0, 8.0, 12.0, 15.0], (N, 1)); T = np.tile([288.0, 285.0, 278.0, 268.0], (N, 1))
    a = dryden.synthesize(H, u, 0.3 * u, T, dz=2.0, seed=1, run_id=0, exact_ar=True)
    b = dryden.synthesize(H, u, 0.3 * u, T, dz=2.0, seed=1, run_id=0, exact_ar=True, l_blend=None)
    c = dryden.synthesize(H, u, 0.3 * u, T, dz=2.0, seed=1, run_id=0, exact_ar=True, l_blend="pbl")
    assert all(np.array_equal(a[k], b[k]) for k in a)

    def breaks(L, z):                                                       # 2nd difference minus its local median: isolated slope break
        d2 = np.diff(np.diff(L)) / 2.0
        loc = np.median(np.lib.stride_tricks.sliding_window_view(np.pad(d2, 5, mode="edge"), 11), axis=1)
        return np.abs(d2 - loc)[z[1:-1] >= 20.0].max()
    assert breaks(a["L_u"][0], a["z"]) > 0.3 and max(breaks(c[k][0], c["z"]) for k in ("L_u", "L_w")) < 0.02
