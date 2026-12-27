"""V3 mr.49: opt-in sub-grid wind and T' from one fixed stream per member (subgrid.add_members, api kw subgrid_per_member=)."""
import numpy as np
import pytest

from tempest_arknet import subgrid as sg

ZQ = np.arange(0.0, 20001.0, 50.0)


def _case(n=100, zq=ZQ):
    r = np.random.default_rng(1); H = sg.H
    u = 5 + H / 500.0 + r.normal(0, 3, (n, len(H))); v = r.normal(0, 4, (n, len(H)))
    T = np.maximum(288 - .0065 * H, 216) + r.normal(0, 1, (n, len(H)))
    at = lambda x: np.stack([np.interp(zq, sg.FINE, y) for y in sg.line(x)])
    c = dict(u=at(u), v=at(v), temp=at(T)); p = np.repeat(101325 * np.exp(-zq / 8000)[None], n, 0)
    c.update(p=p, rho=p / 287.05 / c["temp"], sos=20.05 * np.sqrt(c["temp"]))
    return c, dict(u=u, v=v, T=T, lat=35.0, month=7)


def _first(c, st, m):
    return {k: x[:m] for k, x in c.items()}, dict(st, **{k: st[k][:m] for k in "uvT"})


def test_member_does_not_depend_on_the_count():
    c, st = _case(); full = sg.add_members(c, ZQ, st, 5, True)
    assert not np.array_equal(full["u"], c["u"]) and not np.array_equal(full["temp"], c["temp"])
    for m in (1, 7):
        cm, sm = _first(c, st, m); o = sg.add_members(cm, ZQ, sm, 5, True)
        for k in o:
            assert np.array_equal(o[k], full[k][:m]), (m, k)


def test_same_values_for_every_output_step():
    fine = np.arange(0.0, 18000.0, 10.0); c, st = _case(4, fine); a = sg.add_members(c, fine, st, 5, True)
    for step in (50, 250):
        zq = fine[::step // 10]; b = sg.add_members(_case(4, zq)[0], zq, st, 5, True)
        for k in ("u", "v", "temp"):
            assert np.allclose(a[k][:, ::step // 10], b[k], atol=1e-9), (step, k)


def test_model_levels_kept_seed_matters_and_input_untouched():
    c, st = _case(5); keep = {k: x.copy() for k, x in c.items()}; a = sg.add_members(c, ZQ, st, 5, True); k = np.isin(ZQ, sg.H)
    assert np.allclose(a["u"][:, k], c["u"][:, k], atol=1e-9)
    assert not np.array_equal(a["u"], sg.add_members(c, ZQ, st, 6, True)["u"])
    assert all(np.array_equal(keep[q], c[q]) for q in c)


def test_temp_off_leaves_temperature():
    c, st = _case(3); o = sg.add_members(c, ZQ, st, 5, False)
    assert np.array_equal(o["temp"], c["temp"]) and np.array_equal(o["u"], sg.add_members(c, ZQ, st, 5, True)["u"])


def test_api_kw():
    from tempest_arknet import api
    site = api.LaunchSite("t", -23.0, 133.0, 300.0)
    mc = lambda n=3, **k: api.monte_carlo(site, "2022-07-01 12:00", "UTC", n=n, seed=2, top_m=12000.0, step_m=50.0, **k)
    for bad in (dict(realism="flight", subgrid_peak=False), dict(subgrid="raw")):
        with pytest.raises(ValueError):
            mc(subgrid_per_member=True, **bad)
    try:
        f0 = mc(realism="flight")
    except (OSError, FileNotFoundError) as e:   # no model bundle on this machine
        pytest.skip(f"api not available: {e}")
    f1, f2 = mc(realism="flight", subgrid_per_member=False), mc(realism="flight", subgrid_per_member=True)
    assert f0.runs.equals(f1.runs) and not f0.runs["u"].equals(f2.runs["u"]) and not f0.runs.equals(f2.runs)
