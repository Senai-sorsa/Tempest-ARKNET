"""V3 s1.201: opt-in peak repair of the FR-4 sub-grid amplitude (subgrid.cond_mult / add peak=True, api kw subgrid_peak=)."""
import numpy as np
import pytest

from tempest_arknet import subgrid as sg


def _state(n=6, seed=0):
    r = np.random.default_rng(seed)
    H = sg.H
    u = 5 + H / 1000.0 + r.normal(0, 2, (n, len(H)))
    v = r.normal(0, 2, (n, len(H)))
    T = 290 - 0.0065 * np.minimum(H, 12000)[None] + r.normal(0, .5, (n, len(H)))
    return dict(u=u, v=v, T=T, lat=35.0, month=7)


def test_cond_mult_off_unchanged_and_peak_changes():
    s = _state()
    a = sg.cond_mult(s["u"], s["v"], s["T"], 35.0, 7, np.random.default_rng(1))
    b = sg.cond_mult(s["u"], s["v"], s["T"], 35.0, 7, np.random.default_rng(1), peak=False)
    c = sg.cond_mult(s["u"], s["v"], s["T"], 35.0, 7, np.random.default_rng(1), peak=True)
    assert np.array_equal(a, b) and not np.array_equal(a, c)
    assert c.shape == a.shape and np.isfinite(c).all() and (c > 0).all()


def test_peak_neighbour_likeness():
    s = _state(n=4000, seed=2)
    c = np.log(sg.cond_mult(s["u"], s["v"], s["T"], 35.0, 7, np.random.default_rng(3), peak=True))
    K = np.where(sg.BAND_OF_SEG == 1)[0]
    q = c[:, K] - c[:, K].mean(0)
    rho = np.mean([np.corrcoef(q[:, i], q[:, i + 1])[0, 1] for i in range(len(K) - 1)])
    assert rho > .5      # 2-10 km: r .8 (the predictable part varies less across members than the random part)


def test_add_nodes_kept_and_needs_state():
    s = _state()
    zq = np.arange(0.0, 18000.0, 5.0)
    cols = {"u": np.zeros((6, len(zq))), "v": np.zeros((6, len(zq)))}
    off = sg.add(cols, zq, 4, "raw", s)
    on = sg.add(cols, zq, 4, "raw", s, peak=True)
    assert not np.array_equal(off["u"], on["u"])
    k = np.isin(zq, sg.H)
    assert np.allclose(on["u"][:, k], 0, atol=1e-9)
    with pytest.raises(ValueError):
        sg.add(cols, zq, 4, "raw", None, peak=True)


def test_api_kw():
    from tempest_arknet import api
    site = api.LaunchSite("t", -23.0, 133.0, 300.0)
    mc = lambda **k: api.monte_carlo(site, "2022-07-01 12:00", "UTC", n=3, seed=2, top_m=12000.0, step_m=50.0, **k)
    try:
        f0 = mc(realism="flight")
    except (OSError, FileNotFoundError) as e:   # no model bundle on this machine
        pytest.skip(f"api not available: {e}")
    f1, f2 = mc(realism="flight", subgrid_peak=False), mc(realism="flight", subgrid_peak=True)
    assert f0.runs.equals(f1.runs) and not f0.runs["u"].equals(f2.runs["u"])
    agl = f0.runs["alt_m"] - site.elev_m
    node = np.isin(np.round(agl, 6), sg.H)
    assert node.any() and np.array_equal(f0.runs["u"][node], f2.runs["u"][node])
    assert "subgrid-peak-repair-s1201" in f2.info["quality"] and "subgrid-peak-repair-s1201" not in f0.info["quality"]
    with pytest.raises(ValueError):
        mc(subgrid="raw", subgrid_amp="stationary", subgrid_peak=True)
