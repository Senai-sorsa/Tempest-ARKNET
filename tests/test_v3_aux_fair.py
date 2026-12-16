"""0ov (V3-05): 5 km cosine auxiliary-profile fairing and the GRAM-style CSV writer."""
import numpy as np
import pandas as pd
import pytest

from tempest.profiles.aux_fair import fair_auxiliary_profile, fair_weight, gram_style_csv


def test_fair_weight_shape():
    z = np.arange(0, 30001, 100.0)
    w = fair_weight(z, 2000, 10000, 5000)
    assert np.all(w[(z >= 2000) & (z <= 10000)] == 1) and np.all(w[z >= 15000] == 0)
    assert np.all(np.diff(w[z >= 10000]) <= 0) and abs(fair_weight(12500, 2000, 10000) - 0.5) < 1e-12


def test_shift_keeps_spread_and_replace_matches_obs():
    rng = np.random.default_rng(1)
    z = np.arange(0, 30001, 250.0)
    T = 288 - 0.0065 * z + rng.normal(0, 1.5, (40, z.size))
    p = 1e5 * np.exp(-z / 8000.0) * np.exp(rng.normal(0, 0.01, (40, z.size)))
    zo = np.arange(0, 12001, 50.0)
    To = 290 - 0.006 * zo
    po = 1.01e5 * np.exp(-zo / 7900.0)
    cols = {"temp": T, "p": p, "u": np.zeros((40, z.size))}
    s = fair_auxiliary_profile(z, cols, zo, {"temp": To, "p": po})
    inside, far = z <= 12000, z >= 17000
    assert np.allclose(s["temp"][:, inside].mean(0), np.interp(z[inside], zo, To))
    assert np.allclose(s["temp"].std(0), T.std(0))                                    # spread kept everywhere
    assert np.array_equal(s["temp"][:, far], T[:, far]) and np.array_equal(s["u"], cols["u"])
    assert np.allclose(np.log(s["p"][:, inside]).mean(0), np.interp(z[inside], zo, np.log(po)))   # log-space pull
    r = fair_auxiliary_profile(z, cols, zo, {"temp": To}, mode="replace")
    assert np.allclose(r["temp"][:, inside], np.interp(z[inside], zo, To)) and np.array_equal(r["temp"][:, far], T[:, far])
    one = fair_auxiliary_profile(z, {"temp": T[0]}, zo, {"temp": To})                 # a single (k,) column works too
    assert one["temp"].shape == T[0].shape
    with pytest.raises(ValueError):
        fair_auxiliary_profile(z, cols, zo, {"rh": To})
    with pytest.raises(ValueError):
        fair_auxiliary_profile(z, cols, zo[::-1], {"temp": To})


def test_gram_style_csv(tmp_path):
    df = pd.DataFrame({"alt_m": [0.0, 1000.0], "temp": [288.0, 281.5], "p": [1e5, 9e4], "u": [1.0, 2.0], "dir_from": [0, 0]})
    f = gram_style_csv(df, tmp_path / "o.csv", lat=28.5, lon=-80.6)
    back = pd.read_csv(f)
    assert list(back.columns) == ["Height_m", "Latitude_deg", "Longitude_deg", "Temperature_K", "Pressure_Pa", "EastWind_ms"]
    assert np.allclose(back["Temperature_K"], df["temp"])
