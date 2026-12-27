import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts", "global"))
import v3_site_banks as S
from tempest.generator.train import clean_departures


def toy():
    r = np.random.default_rng(0); site = np.repeat(np.arange(6), 50); lat = np.array([10, 10, 10, 40, 40, 55.], np.float32)[site]
    return r.normal(size=(300, 44)) + r.normal(size=(6, 1))[site] * 3, site, lat, r.integers(1, 13, 300)


def test_site_offsets_leave_and_the_training_demean_is_then_a_no_op():
    x, site, lat, month = toy(); y = S.site_clean(x, site, lat)
    means = np.array([y[site == s].mean(0) for s in range(6)])
    assert np.allclose(means[:3], means[0]) and np.allclose(means[3:], means[3])
    assert np.allclose(clean_departures(y, lat, month), y, atol=1e-12)
    np.testing.assert_allclose(y[lat < 30].mean(0), x[lat < 30].mean(0), atol=1e-12)      # the zone mean stays


def test_grouping_by_latitude_keeps_offsets_of_sites_that_share_one():
    x, site, lat, month = toy()
    k = lat < 30                                                                          # one zone: the zone means do not count as offsets
    assert S.offset_sd(clean_departures(x, lat, month)[k], site[k]) > .5 and S.offset_sd(S.site_clean(x, site, lat)[k], site[k]) < 1e-12


def test_modern_tropics_cuts_whole_rows_only_within_30_degrees():
    lat = np.array([10, -29.9, -30, 45, 10.]); t = np.array(["2009-12-31T23", "2009-06-01T00", "1995-01-01T00", "1995-01-01T00", "2010-01-01T00"], "datetime64[h]")
    assert S.modern_tropics(lat, t, 2010).tolist() == [False, False, True, True, True] and S.modern_tropics(lat, t, S.ALL_YEARS).all()
