"""mr.11 / s1.222: opt-in keyed random numbers. Member i is the same for every n, call order has no effect, dates and sites get
independent members, the distribution is unchanged, and off is the old output bit for bit."""
from pathlib import Path
from unittest import mock

import numpy as np
import pandas as pd
import pytest

from tempest_arknet import api

ROOT = Path(__file__).resolve().parents[1]
BUNDLE = ROOT / "models/global/bundle_v3"
needs_bundle = pytest.mark.skipif(not (BUNDLE.is_dir() and (ROOT / "data/raw/era5_static").is_dir()), reason="global bundle not here")
LAT, LON, T0 = 39.4, -0.4, pd.Timestamp("2023-02-10 12:00")
NH = api._core.NH


@pytest.fixture(scope="module")
def ga():
    with pytest.MonkeyPatch.context() as mp:
        mp.chdir(ROOT)
        yield api._global_runtime("models/global/bundle_v3")


def test_run_seed():
    t = pd.Timestamp("2023-02-10 12:00", tz="UTC")
    assert api.KEYED_RANDOM is False and api._run_seed(7, LAT, LON, t) == 7
    with mock.patch.object(api, "KEYED_RANDOM", True):
        s = api._run_seed(7, LAT, LON, t)
        assert s == api._run_seed(7, LAT, LON + 360, t.tz_convert("Asia/Tokyo")) == api._run_seed(7, LAT, LON, t.tz_localize(None))
        others = [api._run_seed(8, LAT, LON, t), api._run_seed(7, LAT + .01, LON, t), api._run_seed(7, LAT, LON + .01, t),
                  api._run_seed(7, LAT, LON, t + pd.Timedelta(hours=1))]
        assert len({s, *others}) == 5 and 0 <= s < 2 ** 63
        with pytest.raises(ValueError, match=">= 0"):
            api._run_seed(-1, LAT, LON, t)


def test_api_passes_keyed_once():
    """global_atmosphere: off = the old call; on = the derived seed and keyed=True; a chain keeps the caller's seed."""
    calls = []

    class GA:
        def sample(self, lat, lon, t, n, seed, **kw):
            calls.append((seed, kw))
            return np.zeros((n, 179)), {}
    with mock.patch.object(api, "_global_runtime", lambda b: GA()):
        api.global_atmosphere(LAT, LON, T0, "UTC", n=2, seed=5)
        with mock.patch.object(api, "KEYED_RANDOM", True):
            api.global_atmosphere(LAT, LON, T0, "UTC", n=2, seed=5)
            api.global_atmosphere(LAT, LON, T0, "UTC", n=2, seed=5, chain={})
            want = api._run_seed(5, LAT, LON, api._utc(T0, "UTC"))
    assert calls == [(5, {"elevation": None}), (want, {"elevation": None, "keyed": True}), (5, {"elevation": None, "chain": {}})]


@needs_bundle
@pytest.mark.parametrize("kw", [{}, dict(scale=1.3, rh_spread=1.5, elevation=200.0, aux={"u": ([0.0, 9000.0], [3.0, 20.0])})])
def test_member_same_for_every_n(ga, kw):
    f = lambda n, **k: ga.sample(LAT, LON, T0, n, 11, keyed=True, **kw, **k)[0]
    big = f(2000)
    assert np.isfinite(big).all()
    f(3)                                                  # another call in between changes nothing
    for n in (1, 100, 200):
        d = np.abs(f(n).astype(float) - big[:n]) / np.abs(big).max(0).clip(1.0)
        assert d.max() <= 1e-6, (n, d.max())
    assert np.array_equal(f(1)[0], f(100)[0])


@needs_bundle
def test_off_unchanged_and_chain_refused(ga):
    a, b = ga.sample(LAT, LON, T0, 250, 11)[0], ga.sample(LAT, LON, T0, 250, 11, keyed=False)[0]
    assert np.array_equal(a, b)
    assert not np.array_equal(a, ga.sample(LAT, LON, T0, 250, 11, keyed=True)[0])
    with pytest.raises(ValueError, match="chain"):
        ga.sample(LAT, LON, T0, 5, 0, chain={}, keyed=True)


@needs_bundle
def test_dates_independent_and_same_distribution(ga):
    from scipy.stats import ks_2samp
    with mock.patch.object(api, "KEYED_RANDOM", True):
        X = [api.global_atmosphere(LAT, LON, T0 + pd.Timedelta(days=d), "UTC", n=796, seed=3)[0].to_numpy(float) for d in (0, 14)]
    off = api.global_atmosphere(LAT, LON, T0, "UTC", n=796, seed=3)[0].to_numpy(float)
    c = [np.corrcoef(X[0][:, j], X[1][:, j])[0, 1] for j in range(3 * NH)]
    assert np.abs(c).max() < .2, np.abs(c).max()
    cols = [j0 + k for j0 in (0, 2 * NH) for k in range(0, NH, 6)]      # u and T, every 6th height
    p = np.array([ks_2samp(X[0][:, j], off[:, j]).pvalue for j in cols])
    assert np.median(p) > .05 and p.min() > .05 / len(cols), p
