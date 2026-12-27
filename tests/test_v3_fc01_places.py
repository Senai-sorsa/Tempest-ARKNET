"""V3 fc.01: several places at once (GlobalForecast.sample_places)."""
from datetime import datetime, timezone

import numpy as np
import pytest

from tempest.forecast import modeF_global as mf
from tempest.output import global_forecast as gfm
from tests.test_global_forecast import bundle, fake_doc  # noqa: F401  (fixture)
from tests.test_modeF_global import NEEDS_STATICS

NOW, WHEN = datetime(2026, 12, 1, 7), "2026-12-03T18"
START = int(datetime(2026, 12, 1, 0, tzinfo=timezone.utc).timestamp())
LAT, LON = [48.0, 48.5, 50.0, 35.0], [8.0, 8.0, 12.0, 20.0]


@pytest.fixture
def gf(bundle, tmp_path, monkeypatch):  # noqa: F811
    monkeypatch.setattr(gfm, "CACHE", tmp_path / "cache")
    g = gfm.GlobalForecast(str(bundle))
    A = np.random.default_rng(5).standard_normal((mf.D, 6))
    C = A @ A.T + np.eye(mf.D)
    s = np.sqrt(np.diag(C))
    g.chol = np.tile(np.linalg.cholesky(C / s / s[:, None]), (4, 1, 1))     # columns tied inside a profile, as in the served table
    return g


def fetch(lat, lon, day, elev):
    return fake_doc(START)


@pytest.mark.parametrize("fit", sorted(gfm.PLACE_TIE))
def test_tie_matrix_is_positive_definite(fit):
    rng = np.random.default_rng(0)
    near = rng.uniform(0, 1e-3, (200, 2)) + [50, 179.9995]                   # 200 places within 100 m, across the date line
    far = np.stack([np.degrees(np.arcsin(rng.uniform(-1, 1, 400))), rng.uniform(-180, 180, 400)], 1)
    q = np.concatenate([near, far])
    assert len(gfm.PLACE_TIE[fit]) == 3
    for tie in gfm.PLACE_TIE[fit]:
        R = gfm.place_tie(q[:, 0], q[:, 1], *tie)
        assert np.linalg.eigvalsh(R).min() > .5 * (1 - tie[0]) and np.allclose(R, R.T) and (np.diag(R) == 1).all()
    for bad in ((1.0, 500, 1), (.9, 500, 2.1), (.9, -1, 1), (float("nan"), 500, 1)):
        with pytest.raises(ValueError):
            gfm.place_tie([0, 1], [0, 1], *bad)


@NEEDS_STATICS
def test_one_place_first_place_and_repeats_are_bit_for_bit(gf):
    kw = dict(n=32, now=NOW, fetch=fetch)
    ref, ri = gf.sample(48.0, 8.0, WHEN, seed=3, **kw)
    x, i = gf.sample_places(48.0, 8.0, WHEN, seed=3, **kw)
    assert x.shape == (1, 32, mf.D + 3) and x.dtype == ref.dtype and np.array_equal(x[0], ref)
    assert {k: v for k, v in i[0].items() if k not in ("quality", "place_tie")} == {k: v for k, v in ri.items() if k != "quality"}
    y, j = gf.sample_places([48.0, 50.0, 48.0, 48.0], [8.0, 12.0, 368.0, 8.0], WHEN, seed=3, **kw)
    assert np.array_equal(y[0], ref) and np.array_equal(y[3], ref) and np.array_equal(y[2], ref) and not np.array_equal(y[1], ref)
    assert len(j) == 4 and "modeF-places-tied" in j[1]["quality"] and max(gfm.PLACE_TIE) in j[1]["place_tie"]
    assert np.array_equal(y, gf.sample_places([48.0, 50.0, 48.0, 48.0], [8.0, 12.0, 368.0, 8.0], WHEN, seed=3, **kw)[0])
    assert np.array_equal(gf.sample(48.0, 8.0, WHEN, seed=3, eps=np.random.default_rng(3).standard_normal((32, mf.D)), **kw)[0], ref)


@NEEDS_STATICS
def test_each_place_keeps_its_law_and_the_tie_is_the_table(gf):
    n, kw = 20000, dict(now=NOW, fetch=fetch)
    x, info = gf.sample_places(LAT, LON, WHEN, n=n, seed=1, **kw)
    assert info[0]["lead_h"] == 66
    R = gfm.place_tie(LAT, LON, *gfm.PLACE_TIE[max(gfm.PLACE_TIE)][0])       # 66 h = lead days 1-3
    uvt = slice(0, 3 * gfm.NH)
    for p in range(1, len(LAT)):
        one = gf.sample(LAT[p], LON[p], WHEN, n=n, seed=99, **kw)[0][:, uvt]
        a, b, s = x[p][:, uvt].mean(0), one.mean(0), one.std(0)
        assert (np.abs(a - b) < .06 * s).all() and np.allclose(x[p][:, uvt].std(0), s, rtol=.05)
        assert np.abs(np.corrcoef(x[p][:, uvt], rowvar=False) - np.corrcoef(one, rowvar=False)).max() < .06      # ties inside the profile
    for p in range(len(LAT)):
        for q in range(p):
            r = [np.corrcoef(x[p][:, c], x[q][:, c])[0, 1] for c in (0, 60, 100)]
            assert np.abs(np.array(r) - R[p, q]).max() < .04


@NEEDS_STATICS
def test_lead_group_runs_and_refusals(gf):
    kw = dict(n=4, now=NOW)
    tie = [(.9, 500, 1), (.8, 500, 1), (.7, 500, 1)]
    for hours, group in ((6, 1), (66, 1), (120, 2), (240, 3)):
        start = int(datetime(2026, 12, 3, 18, tzinfo=timezone.utc).timestamp()) - 3600 * hours
        gfm.CACHE = gfm.CACHE.parent / f"c{hours}"
        _, i = gf.sample_places(LAT, LON, WHEN, tie=tie, fetch=lambda *_: fake_doc(start), **kw)
        assert i[0]["place_tie"] == f"custom, lead group {group}"
    gfm.CACHE = gfm.CACHE.parent / "runs"
    _, i = gf.sample_places(LAT[:2], LON[:2], WHEN, fetch=lambda la, *_: fake_doc(START - (21600 if la > 48.2 else 0)), **kw)
    assert all("modeF-places-different-runs" in q["quality"] for q in i)
    for la, lo in (([1, 2], [1]), ([], []), ([np.nan], [1.0])):
        with pytest.raises(ValueError):
            gf.sample_places(la, lo, WHEN, fetch=fetch, **kw)
    gf.mix = {"w": 1}
    with pytest.raises(SystemExit):
        gf.sample_places(LAT, LON, WHEN, fetch=fetch, **kw)


@NEEDS_STATICS
def test_separate_noise_switch(gf):
    n, kw = 20000, dict(now=NOW, fetch=fetch)
    x, i = gf.sample_places([48.0, 48.5, 48.0], [8.0, 8.0, 8.0], WHEN, n=n, seed=3, tie=False, **kw)
    assert np.array_equal(x[0], gf.sample(48.0, 8.0, WHEN, n=n, seed=3, **kw)[0]) and np.array_equal(x[0], x[2])
    assert max(abs(np.corrcoef(x[0][:, c], x[1][:, c])[0, 1]) for c in (0, 60, 100)) < .04
    assert i[1]["place_tie"] == "none" and "modeF-places-separate" in i[1]["quality"] and "modeF-places-tied" not in i[1]["quality"]


@NEEDS_STATICS
@pytest.mark.parametrize("keyed", (False, True))
def test_public_call(gf, monkeypatch, keyed):
    import tempest_arknet as ta
    from tempest_arknet import api

    class G:                                                                     # the served object with a fake download
        sample = staticmethod(lambda *a, **k: gf.sample(*a, fetch=fetch, **k))
        sample_places = staticmethod(lambda *a, **k: gf.sample_places(*a, fetch=fetch, **k))
    monkeypatch.setattr(api, "_global_forecast", lambda b: G)
    monkeypatch.setattr(api, "KEYED_RANDOM", keyed)
    kw = dict(tz="UTC", n=16, seed=3, now=NOW)
    one = [ta.global_atmosphere(48.0, 8.0, WHEN, mode="forecast", elevation=e, **kw) for e in (None, 900.0)]
    for e, (ref, ri) in zip((None, 900.0), one):
        for tied in (True, False):
            x, i = ta.global_atmosphere_places(48.0, 8.0, WHEN, elevation=e, tied=tied, **kw)
            assert len(x) == 1 and x[0].equals(ref) and {k: v for k, v in i[0].items() if k not in ("quality", "place_tie")} == {k: v for k, v in ri.items() if k != "quality"}
    x, i = ta.global_atmosphere_places([48.0, 50.0, 48.0], [8.0, 12.0, 8.0], WHEN, elevation=[None, None, 900.0], **kw)
    assert x[0].equals(one[0][0]) and x[2].equals(one[1][0]) and [q["ground_m"] for q in i] == [gf.sample(a, b, WHEN, n=2, now=NOW, fetch=fetch)[1]["ground_m"] for a, b in ((48, 8), (50, 12), (48, 8))]
    y, _ = ta.global_atmosphere_places([48.0, 48.5], [8.0, 8.0], WHEN, tied=False, **kw)
    z, _ = ta.global_atmosphere_places([48.0, 48.5], [8.0, 8.0], WHEN, **kw)
    assert y[0].equals(z[0]) and not y[1].equals(z[1])
    r, _ = ta.global_atmosphere_places([48.5, 48.0], [8.0, 8.0], WHEN, **kw)       # the answer follows the order given; the first place anchors the draws
    assert r[0].equals(ta.global_atmosphere(48.5, 8.0, WHEN, mode="forecast", **kw)[0])
    for bad in (dict(elevation=[1.0]), dict(elevation=[None, float("nan")])):
        with pytest.raises(ValueError):
            ta.global_atmosphere_places([48.0, 50.0], [8.0, 12.0], WHEN, **bad, **kw)
    with pytest.raises(ValueError):
        ta.global_atmosphere_places([48.0, 50.0], [8.0], WHEN, **kw)
