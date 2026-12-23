"""V3 s2.11 (R-B5): Wilks order-statistic upper bound on Max-Q (tempest_arknet.certify.wilks_*)."""
import math

import numpy as np
import pytest

from tempest_arknet.certify import wilks_confidence, wilks_min_m, wilks_upper


def test_binomial_bounds():
    assert wilks_min_m(0.99, 0.95, 1) == 299 == math.ceil(math.log(0.05) / math.log(0.99))   # physics review value
    assert wilks_min_m(0.99, 0.90, 1) == 230 == math.ceil(math.log(0.10) / math.log(0.99))
    assert wilks_min_m(0.95, 0.95, 1) == 59 and wilks_min_m(0.95, 0.95, 2) == 93
    assert wilks_confidence(93, 0.95, 2) >= 0.95 > wilks_confidence(92, 0.95, 2)
    assert wilks_confidence(299, 0.99, 1) == pytest.approx(1 - 0.99 ** 299, abs=1e-15)


def test_upper_refuses_and_bounds():
    x = np.arange(100.0)
    r = wilks_upper(x)                                   # M = 100 at 0.99 / 0.95: insufficient
    assert r["bound"] is None and not r["sufficient"] and r["m_needed"] == 299
    r = wilks_upper(x, 0.95, 0.95, r=2)
    assert r["sufficient"] and r["bound"] == 98.0
    assert wilks_upper(np.arange(299.0))["bound"] == 298.0
    with pytest.raises(ValueError):
        wilks_upper([1.0, np.nan])


def test_coverage_holds_monte_carlo():
    rng = np.random.default_rng(0)
    q99 = -np.log(0.01)                                  # exponential(1) 0.99 quantile
    hit = np.mean([wilks_upper(rng.exponential(size=299))["bound"] >= q99 for _ in range(4000)])
    assert hit >= 0.94                                   # nominal 0.9505
