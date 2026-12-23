"""0ov (V3-04): NRLMSIS 2.1 splice above 70 km, opt-in via api extension="msis"; default std76 path unchanged."""
import numpy as np
import pytest

pytest.importorskip("pymsis")
from tempest.output import upper_msis as um   # noqa: E402

T0 = np.datetime64("2023-06-01T12:00", "s")


def test_weight_is_c1_cosine():
    z = np.linspace(60e3, 95e3, 3501)
    w = um.weight(z)
    assert w[z <= um.Z0_M].max() == 0 and w[z >= um.Z1_M].min() == 1 and np.all(np.diff(w) >= 0)
    dw = np.gradient(w, z)
    assert abs(dw[np.argmin(abs(z - um.Z0_M))]) < 1e-7 and abs(dw[np.argmin(abs(z - um.Z1_M))]) < 1e-7


def test_msis_column_physics():
    z = np.array([80e3, 150e3, 400e3, 900e3])
    c = um.column(z, 28.5, -80.6, T0)
    assert np.all(np.diff(c["rho"]) < 0) and np.all(np.diff(c["mw"]) < 0)          # lighter with height (diffusive separation)
    assert abs(c["gamma"][0] - 1.4) < 0.01 and c["gamma"][-1] > 1.6                  # diatomic low, monatomic (O, He, H) high
    assert abs(c["mw"][0] - 0.02896) < 2e-4
    # ideal gas: rho = p Mw / (R T) to 1 % (mass density and number densities are separate MSIS outputs)
    assert np.allclose(c["rho"], c["p"] * c["mw"] / (um.R_UNIV * c["T"]), rtol=0.01)
    hi = um.column(z, 28.5, -80.6, T0, "max")["T"][2]
    lo = um.column(z, 28.5, -80.6, T0, "min")["T"][2]
    assert hi > lo + 300                                                              # solar-cycle envelope at 400 km
    with pytest.raises(ValueError):
        um.indices("huge")
    with pytest.raises(ValueError):
        um.indices((-1, 100, 4))


def test_splice_keeps_lower_part_and_is_continuous():
    alt = np.arange(0, 200e3 + 1, 500.0)
    n = 3
    cols = {"temp": np.tile(np.linspace(288, 180, alt.size), (n, 1)) + np.arange(n)[:, None],
            "p": np.tile(np.exp(-alt / 7000.0) * 1e5, (n, 1)), "rho": np.tile(np.exp(-alt / 7000.0) * 1.2, (n, 1)),
            "sos": np.full((n, alt.size), 300.0), "u": np.ones((n, alt.size))}
    out = um.splice(cols, alt, 28.5, -80.6, T0)
    keep = alt <= um.Z0_M
    for c in cols:
        assert np.array_equal(out[c][:, keep], cols[c][:, keep])
    assert np.array_equal(out["u"], cols["u"])
    for c in ("temp", "p", "rho", "sos"):
        x = np.log(out[c]) if c in ("p", "rho") else out[c]
        assert np.all(np.isfinite(x)) and np.abs(np.diff(x, axis=1)).max() < (0.12 if c in ("p", "rho") else 8.0)
    assert np.ptp(out["temp"][:, alt > um.Z1_M], axis=0).max() == 0                  # one MSIS profile above the fairing


api = pytest.importorskip("tempest_arknet.api")


@pytest.mark.skipif(not api.is_installed(), reason="Tempest assets not installed")
def test_api_msis_opt_in():
    s = api.LaunchSite("t", 28.5, -80.6, 3.0)
    a = api.profile(s, "2023-06-01 12:00", tz="UTC", n=6, seed=3, top_m=80000, step_m=1000, extension="std76")
    b = api.profile(s, "2023-06-01 12:00", tz="UTC", n=6, seed=3, top_m=400000, step_m=1000, extension="msis")
    k = int((a.mean["alt_m"] <= um.Z0_M).sum())
    pd = pytest.importorskip("pandas")
    pd.testing.assert_frame_equal(a.mean.iloc[:k], b.mean.iloc[:k])                  # std76 part bit for bit
    assert um.FLAG in b.info["quality"] and "winds-held-above-model-top" in b.info["quality"]
    assert np.all(np.isfinite(b.mean[["temp", "p", "rho", "sos"]].to_numpy()))
    with pytest.raises(ValueError, match="1000 km"):
        api.profile(s, "2023-06-01 12:00", tz="UTC", n=2, top_m=100000, extension="std76")
    with pytest.raises(ValueError, match="space_weather"):
        api.profile(s, "2023-06-01 12:00", tz="UTC", n=2, space_weather="max", extension="std76")
