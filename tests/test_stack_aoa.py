"""0ou (CON-02/03): StackAtmosphere keeps the base bundle's AOA flag per case; "flag" (default) warns on "outside" with the
numbers unchanged, "raise" refuses. The generator is stubbed (no model files needed)."""
import sys, types
import numpy as np, pandas as pd, pytest

from tempest.output import stack_atmosphere as SA


def _stub(monkeypatch, flags):
    rb = types.ModuleType("rebuild_bench")
    rb.pt_raw = lambda ga, c, pt, a, b: (None, lambda i, r: None)
    monkeypatch.setitem(sys.modules, "rebuild_bench", rb)
    sa = object.__new__(SA.StackAtmosphere)
    L = 4
    sa.cfg, sa.pt, sa.M, sa.w = {"ix_fill0": 0, "n_draw": 6, "min_launches": 10}, "x", 5, 1.0
    sa.col = {v: list(range(k * L, (k + 1) * L)) for k, v in enumerate(SA.VARS)}
    sa.k = {v: np.ones(L) for v in "uv"}

    class GA:
        def sample(self, lat, lon, t, n, seed, elevation):
            x = np.random.default_rng(seed).normal(size=(n, 3 * L)).astype(np.float32)
            return x, {"aoa": flags[seed], "aoa_r": 0.5 if flags[seed] == "inside" else 2.0}
    sa.ga = GA()
    nan = {v: np.full((len(flags), 5, L), np.nan) for v in SA.VARS}
    return sa, nan


def test_aoa_flag_and_raise(monkeypatch):
    cases = pd.DataFrame(dict(lat=[1.0, 2.0], lon=[3.0, 4.0], time_utc=["2023-06-01T12", "2023-06-01T12"], elev=[0.0, 0.0]))
    sa, C = _stub(monkeypatch, ["inside", "inside"])
    out, raw = sa.profiles(cases, clim=C)
    assert [a["aoa"] for a in sa.aoa] == ["inside", "inside"]
    sa2, C2 = _stub(monkeypatch, ["inside", "outside"])
    with pytest.warns(RuntimeWarning, match="outside"):
        out2, raw2 = sa2.profiles(cases, clim=C2)
    assert all(np.array_equal(out[v][0], out2[v][0]) and np.array_equal(raw[v], raw2[v]) for v in SA.VARS)   # numbers unchanged
    assert sa2.aoa[1] == {"aoa": "outside", "aoa_r": 2.0}
    with pytest.raises(ValueError, match="outside"):
        sa2.profiles(cases, clim=C2, aoa="raise")
    with pytest.raises(ValueError, match="aoa must"):
        sa2.profiles(cases, clim=C2, aoa="off")


def test_v3_10_ra28_turning_default_on(monkeypatch):
    """V3-10 / RA28 (0oz, default on since 0p9): turning=False is the old answer; turning=True (default) rotates member u / v departures by the table
    angle (veer for NH), keeps the ensemble mean and T, leaves the tropics and heights above the table alone; raw untouched."""
    H = [10.0, 500.0, 1500.0, 3000.0]
    t = {"heights_m": [10.0, 500.0, 1500.0], "nh": [0.0, 30.0, 90.0], "sh": [0.0, -30.0, -90.0]}
    X = {v: np.random.default_rng(k).normal(size=(3, 6, 4)) for k, v in enumerate(SA.VARS)}
    R = SA.ra28(X, np.array([45.0, 0.0, -45.0]), H, t)
    for v in SA.VARS:
        assert np.allclose(R[v].mean(1), X[v].mean(1))
    assert np.array_equal(R["T"], X["T"]) and all(np.array_equal(R[v][1], X[v][1]) for v in "uv")    # T, tropics
    assert all(np.array_equal(R[v][:, :, [0, 3]], X[v][:, :, [0, 3]]) for v in "uv")                  # 0 deg / above table
    du, dv = X["u"][0, :, 2] - X["u"][0, :, 2].mean(), X["v"][0, :, 2] - X["v"][0, :, 2].mean()
    ru, rv = R["u"][0, :, 2] - R["u"][0, :, 2].mean(), R["v"][0, :, 2] - R["v"][0, :, 2].mean()
    assert np.allclose(ru, dv) and np.allclose(rv, -du)                                               # NH +90 = clockwise
    ru, rv = R["u"][2, :, 2] - R["u"][2, :, 2].mean(), R["v"][2, :, 2] - R["v"][2, :, 2].mean()
    du, dv = X["u"][2, :, 2] - X["u"][2, :, 2].mean(), X["v"][2, :, 2] - X["v"][2, :, 2].mean()
    assert np.allclose(ru, -dv) and np.allclose(rv, du)                                               # SH -90 = backing
    cases = pd.DataFrame(dict(lat=[45.0, -45.0], lon=[3.0, 4.0], time_utc=["2023-06-01T12"] * 2, elev=[0.0, 0.0]))
    sa, C = _stub(monkeypatch, ["inside", "inside"])
    sa.cfg["heights_m"] = H
    out0, raw0 = sa.profiles(cases, clim=C)
    out1, raw1 = sa.profiles(cases, clim=C, turning=False)
    out2, raw2 = sa.profiles(cases, clim=C, turning=True)
    assert all(np.array_equal(out0[v], out2[v]) and np.array_equal(raw0[v], raw1[v]) for v in SA.VARS)   # default = on
    assert np.array_equal(out2["T"], out1["T"]) and not np.allclose(out2["u"], out1["u"])
    assert np.allclose(out2["u"].mean(1), out1["u"].mean(1))


def test_v3_14_observe_pad_opt_in(monkeypatch):
    """V3-14 (0p1): observe=None (default) is bit-for-bit; observe= pulls the 10 m members toward the reading, gives the
    EnKF update exactly at heights >= 1.5 km, leaves a case with a NaN reading unchanged and leaves raw alone."""
    from tempest.calibrate.engmf import enkf_update
    H = [10.0, 500.0, 1500.0, 3000.0]
    cases = pd.DataFrame(dict(lat=[45.0, -45.0], lon=[3.0, 4.0], time_utc=["2023-06-01T12"] * 2, elev=[0.0, 0.0]))
    sa, C = _stub(monkeypatch, ["inside", "inside"])
    sa.cfg["heights_m"] = H
    out0, raw0 = sa.profiles(cases, clim=C, turning=False)
    outn, _ = sa.profiles(cases, clim=C, observe=None, turning=False)
    y0 = {v: float(out0[v][0, :, 0].mean()) + dv for v, dv in zip(SA.VARS, (1.0, -1.0, 0.5))}   # near the prior, as a pad reading is
    rd = {"u": np.array([y0["u"], np.nan]), "v": np.array([y0["v"], 1.0]), "T": np.array([y0["T"], 0.0])}
    out1, raw1 = sa.profiles(cases, clim=C, observe=rd, turning=False)
    assert all(np.array_equal(out0[v], outn[v], equal_nan=True) for v in SA.VARS)
    assert all(np.array_equal(raw0[v], raw1[v], equal_nan=True) for v in SA.VARS)
    assert all(np.array_equal(out1[v][1], out0[v][1], equal_nan=True) for v in SA.VARS)
    mis = lambda o: sum(((o[v][0, :, 0].mean() - y0[v]) / s) ** 2 for v, s in zip(SA.VARS, SA.OBS_SD))
    assert mis(out1) < mis(out0)                      # joint 10 m misfit drops (5 stub members: one variable may not)
    X = np.concatenate([out0[v][0] for v in SA.VARS], 1)
    Ek = enkf_update(X, [0, 4, 8], np.array([y0[v] for v in SA.VARS]), SA.OBS_SD, np.random.default_rng([0, 14]))
    for k, v in enumerate(SA.VARS):
        assert np.array_equal(out1[v][0][:, 2:], Ek[:, k * 4 + 2:k * 4 + 4])
