"""V3 0s3: opt-in api.RUNTIME_CHECKS (blueprint C17 fail-safe assertion 2 + column sanity). Default off."""
import numpy as np
import pytest

from tempest_arknet import api


def _cols():
    z = np.arange(0.0, 90001.0, 1000.0); t0 = np.interp(z, [0, 11e3, 20e3, 47e3, 51e3, 86e3, 90e3], [288, 217, 217, 271, 271, 187, 187])
    p = 101325.0 * np.exp(-z / 7000.0)
    c = dict(temp=np.tile(t0, (3, 1)), p=np.tile(p, (3, 1)), rho=np.tile(p / (287.05 * t0), (3, 1)), rh=np.full((3, z.size), 50.0))
    return z, c


def test_default_off():
    assert api.RUNTIME_CHECKS is False


def test_runtime_check_clean_and_each_fault():
    z, c = _cols()
    assert api.runtime_check(c, z) == []
    c["rh"][0, 0] = np.nan; assert api.runtime_check(c, z) == []                 # NaN rh (above the moist part) is allowed
    for k, i, v, msg in (("rh", 3, 100.5, "rh"), ("rh", 3, -0.1, "rh"), ("temp", 5, np.nan, "temp"), ("temp", 80, 120.0, "130-350"),
                         ("p", 10, -1.0, "p"), ("rho", 2, np.inf, "rho"), ("p", 4, 1e6, "fall")):
        z, c = _cols(); c[k][1, i] = v
        assert any(msg in b for b in api.runtime_check(c, z)), (k, v)
    z, c = _cols(); c["temp"][:, -1] = 600.0; assert api.runtime_check(c, z) == []    # thermosphere above 86 km: no T window


@pytest.mark.skipif(not api.is_installed(), reason="Tempest assets not installed")
def test_sample_hook(monkeypatch):
    s = api.LaunchSite("t", 28.5, -80.6, 3.0); kw = dict(tz="UTC", n=3, seed=3, step_m=1000, top_m=80000)
    a = api.profile(s, "2023-06-01 12:00", **kw)
    monkeypatch.setattr(api, "RUNTIME_CHECKS", True)
    b = api.profile(s, "2023-06-01 12:00", **kw)                                  # real column passes the checks
    api.pd.testing.assert_frame_equal(a.mean, b.mean)
    monkeypatch.setattr(api, "runtime_check", lambda cols, alt_m: ["forced"])
    with pytest.raises(RuntimeError, match="forced"):
        api.profile(s, "2023-06-01 12:00", **kw)
