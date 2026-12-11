"""RA40 lat_band_weight: the draw probabilities hit the asked band shares, and a tiny training run works with the key on."""
import numpy as np

from tempest.generator.train import lat_band_probs


def test_probs_uniform_and_grouped():
    lat = np.array([0.0, 10, 30, 45, 50, 70, -80])
    p = lat_band_probs(lat, None, [1, 1, 1])
    assert np.allclose(p, 1 / 7)
    p = lat_band_probs(lat, None, [2, 1, 0])   # polar rows never drawn; a tropics row twice a mid row
    assert p[5] == p[6] == 0 and np.isclose(p[0], 2 * p[2]) and np.isclose(p.sum(), 1)
    g = np.array([0, 0, 0, 0, 0, 0, 1])         # balance_groups: group 1 (one row) gets half the draws
    p = lat_band_probs(lat, g, [1, 1, 1])
    assert np.isclose(p[6], 0.5) and np.allclose(p[:6], 0.5 / 6)


def test_training_runs_with_key():
    from test_flags_off import run
    on = run({"lat_band_weight": [1.76, 0.83, 0.63]})
    off = run()
    assert on["member0"]["sha"] != off["member0"]["sha"]
    assert all(np.isfinite(on["member0"]["val"]))
