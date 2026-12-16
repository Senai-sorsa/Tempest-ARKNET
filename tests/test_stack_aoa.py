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
