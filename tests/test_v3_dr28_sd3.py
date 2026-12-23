"""V3 s1.138 dr.28: three noise matrices in strat_ext.sample are opt-in bundle keys; a bundle without them draws as before."""
import os
import shutil
import sys

import numpy as np
import pandas as pd
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tempest.output import strat_ext as S  # noqa: E402

SRC = os.path.join(ROOT, "models", "global", "strat_v1")
pytestmark = pytest.mark.skipif(not os.path.exists(os.path.join(SRC, "strat_ext.npz")), reason="strat_v1 bundle not here")


def _bundle(tmp_path, extra=None):
    d = tmp_path / ("b" if extra is None else "b_sd3")
    shutil.copytree(SRC, d)
    if extra is not None:
        z = dict(np.load(d / "strat_ext.npz"))
        np.savez(d / "strat_ext.npz", **z, **extra)
    return str(d)


def _inputs(n=40):
    r = np.random.default_rng(3)
    top = {"u": r.normal(10, 8, (n, 3)), "v": r.normal(0, 6, (n, 3)), "T": r.normal(215, 6, (n, 3))}
    return dict(lat=r.uniform(-80, 80, n), lon=r.uniform(-180, 180, n), when_utc=pd.Timestamp("2021-07-01 12:00"),
                elev_m=r.uniform(0, 1500, n), top=top, qbo=r.normal(0, 10, (n, 2)))


def test_no_keys_is_old_draw(tmp_path):
    ext = S.StratExt(_bundle(tmp_path)); a = _inputs()
    assert ext.sd3 is None
    mu, sd = ext.predict(S.features(a["lat"], a["lon"], a["when_utc"], a["elev_m"], a["top"], a["qbo"]))
    y = mu + sd * (np.random.default_rng(5).standard_normal(mu.shape) @ ext.L.T); ne = len(S.EXT_M)
    out = ext.sample(**a, seed=5)
    for i, v in enumerate(S.VARS):
        assert np.array_equal(out[v], a["top"][v][:, -1:] + y[:, i * ne:(i + 1) * ne])


def test_three_equal_matrices_bit_identical(tmp_path):
    ext0 = S.StratExt(_bundle(tmp_path)); a = _inputs()
    ext3 = S.StratExt(_bundle(tmp_path, {"sd3_edges": np.array([1.2, 1.5]), "sd3_chol": np.stack([ext0.L] * 3)}))
    o0, o3 = ext0.sample(**a, seed=9), ext3.sample(**a, seed=9)
    for v in S.VARS:
        np.testing.assert_allclose(o3[v], o0[v], rtol=0, atol=1e-9)


def test_class_picks_matrix(tmp_path):
    ext0 = S.StratExt(_bundle(tmp_path)); a = _inputs(); K = ext0.L.shape[0]
    _, sd = ext0.predict(S.features(a["lat"], a["lon"], a["when_utc"], a["elev_m"], a["top"], a["qbo"]))
    m = np.log(sd.reshape(len(sd), 3, -1)[:, :, (S.EXT_M >= 24000) & (S.EXT_M <= 32000)]).mean((1, 2))
    edges = np.quantile(m, [1 / 3, 2 / 3]); g = S.sd3_class(sd, edges)
    assert set(g) == {0, 1, 2}
    chol = np.stack([0 * ext0.L, ext0.L, 2 * ext0.L])            # class 0: no noise, class 2: twice the noise
    ext3 = S.StratExt(_bundle(tmp_path, {"sd3_edges": edges, "sd3_chol": chol}))
    o0, o3 = ext0.sample(**a, seed=2), ext3.sample(**a, seed=2)
    mu, _ = ext0.predict(S.features(a["lat"], a["lon"], a["when_utc"], a["elev_m"], a["top"], a["qbo"])); ne = len(S.EXT_M)
    for i, v in enumerate(S.VARS):
        mean = a["top"][v][:, -1:] + mu[:, i * ne:(i + 1) * ne]
        np.testing.assert_allclose(o3[v][g == 0], mean[g == 0], atol=1e-9)
        np.testing.assert_allclose(o3[v][g == 1], o0[v][g == 1], atol=1e-9)
        np.testing.assert_allclose((o3[v] - mean)[g == 2], 2 * (o0[v] - mean)[g == 2], atol=1e-6)
