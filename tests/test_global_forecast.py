"""Global corrected forecast runtime (R5-R8): offline through the fetch= seam, export parity, gate refusal, R7 conversion."""
import json
import os
from datetime import datetime, timezone

import numpy as np
import pytest

from tempest.forecast import modeF_global as mf
from tempest.forecast import modeF_global_eval as ev
from tempest.output import global_forecast as gfm
from tempest.profiles.to_heights import PROFILE
from tests.test_modeF_global import NEEDS_STATICS, fake_rows


def om_doc(t, r, u, v, z, t2m, u10, v10, sp, level, times, run_start):
    """Raw model fields (K, %, m/s, m2/s2, Pa) per hour -> an Open-Meteo-shaped hourly doc (C, deg, m, hPa)."""
    wsd = lambda a, b: (np.hypot(a, b), np.degrees(np.arctan2(-a, -b)) % 360)
    H = {"time": list(times)}
    ws, wd = wsd(u, v)
    for k, L in enumerate(np.asarray(level, int)):
        H[f"temperature_{L}hPa"] = list(t[:, k] - 273.15)
        H[f"relative_humidity_{L}hPa"] = list(r[:, k])
        H[f"wind_speed_{L}hPa"], H[f"wind_direction_{L}hPa"] = list(ws[:, k]), list(wd[:, k])
        H[f"geopotential_height_{L}hPa"] = list(z[:, k] / 9.80665)
    ws10, wd10 = wsd(u10, v10)
    H.update(temperature_2m=list(t2m - 273.15), wind_speed_10m=list(ws10), wind_direction_10m=list(wd10),
             surface_pressure=list(sp / 100))
    return {"hourly": {k: [float(x) if not isinstance(x, str) else x for x in a] for k, a in H.items()},
            "tempest_run_start": run_start}


def test_r7_live_conversion_matches_training_rows():
    """An HRES record sent through the Open-Meteo path gives the training-row profile (R7)."""
    from tempest.geo import global_store as gs
    if not os.path.exists(os.path.join(gs.HRES, "202201.npz")):
        pytest.skip("HRES archive not on this machine")
    pts = gs.points(gs.STORE)
    h = gs.hres("202201", gs.HRES)
    m, oro = mf.hres_month(h, pts)
    lev = np.asarray(h["level"], float)
    for i, p in [(0, 10), (7, 2000), (11, 3333)]:
        fc, _ = gs.profiles(m, pts, np.array([p]), t=slice(i, i + 1), oro_m=oro[[p]])
        ref = np.concatenate([fc[k][0, 0] for k in PROFILE])
        g = lambda k: np.asarray(h[k])[i:i + 1, :, p]
        s = lambda k: np.asarray(h[k])[i:i + 1, p].astype(float)
        r = gs.q_to_rh(g("q")[:, :, None], g("t")[:, :, None], lev[None, :, None])[:, :, 0]
        doc = om_doc(g("t"), r, g("u"), g("v"), g("z"), s("t2m"), s("u10"), s("v10"), s("sp"), lev, ["x"], 0)
        got, *_ = gfm.profile_from_doc(doc, 0, pts["lat"][p], pts["lon"][p], float(oro[p]))
        assert np.abs(got - ref).max() < 1e-3


@pytest.fixture(scope="module")
def bundle(tmp_path_factory):
    d = tmp_path_factory.mktemp("gf")
    r = fake_rows(3000)
    rows = d / "rows.npz"
    np.savez(rows, **r)
    ck = mf.train(r, str(d / "m.pt"), width=32, depth=1, epochs=1, device="cpu", log=lambda *_: None)
    np.savez(d / "copula.npz", C=np.tile(np.eye(mf.D, dtype=np.float32), (4, 1, 1)))
    man, g = ev.export(ck, str(d / "copula.npz"), str(rows), str(d / "b"))
    assert man["onnx_vs_torch_maxabs"] <= 1e-4 and g["onnx_parity_ok"] and g["status"] == "pending"
    with pytest.raises(SystemExit):
        ev.export(ck, str(d / "copula.npz"), str(rows), str(d / "b"))        # never overwrites
    return d / "b"


def fake_doc(run_start):
    """A plausible standard-atmosphere column for 3 hours of 2026-12-03."""
    lev = np.array([1000, 925, 850, 700, 600, 500, 400, 300, 250, 200, 150, 100, 50], float)
    zm = 44330.8 * (1 - (lev / 1013.25) ** 0.190263)
    t = np.maximum(288.15 - 0.0065 * zm, 216.65)
    n = 3
    tile = lambda a: np.tile(a, (n, 1))
    return om_doc(tile(t), tile(np.full(13, 50.0)), tile(np.full(13, 5.0)), tile(np.full(13, -3.0)), tile(zm * 9.80665),
                  np.full(n, 287.0), np.full(n, 3.0), np.full(n, 1.0), np.full(n, 101000.0), lev,
                  ["2026-12-03T17:00", "2026-12-03T18:00", "2026-12-03T19:00"], run_start)


@NEEDS_STATICS
def test_runtime_offline(bundle, tmp_path, monkeypatch):
    monkeypatch.setattr(gfm, "CACHE", tmp_path / "cache")
    start = int(datetime(2026, 12, 1, 0, tzinfo=timezone.utc).timestamp())
    calls = []

    def fetch(lat, lon, day, elev):
        calls.append(day)
        return fake_doc(start)

    gf = gfm.GlobalForecast(str(bundle))
    now = datetime(2026, 12, 1, 7)
    x, info = gf.sample(35.0, 20.0, "2026-12-03T18:10", n=64, seed=3, now=now, fetch=fetch)
    assert x.shape == (64, mf.D + 3) and np.isfinite(x).all()
    assert info["lead_h"] == 66 and info["gate_status"] == "pending" and "gate-pending" in info["quality"]
    rh = PROFILE.index("RH") * gfm.NH
    assert (x[:, rh:rh + gfm.NH] >= 0).all() and (x[:, rh:rh + gfm.NH] <= 100).all() and (x[:, -1] <= 100).all()
    x2, _ = gf.sample(35.0, 20.0, "2026-12-03T18:10", n=64, seed=3, now=now, fetch=fetch)
    assert np.array_equal(x, x2) and calls == ["2026-12-03"]                          # same seed same draws; 6-h cache hit

    def down(*_):
        raise OSError("offline")
    _, info3 = gf.sample(35.0, 20.0, "2026-12-03T18", n=8, now=datetime(2026, 12, 1, 13), fetch=down)
    assert any(q.startswith("fetch-failed-using-cached-run") for q in info3["quality"])
    with pytest.raises(LookupError):
        gf.sample(35.0, 20.0, "2026-12-03T21", n=8, now=now, fetch=fetch)               # hour not in the doc
    with pytest.raises(RuntimeError):
        gf.sample(36.0, 20.0, "2026-12-03T18", n=8, now=now, fetch=down)                # no cache for that place
    with pytest.raises(ValueError, match="high ground"):
        gf.sample(-75.0, 123.0, "2026-12-03T18", n=8, now=now, fetch=fetch)             # Antarctic plateau: 50 hPa below the top


def test_failed_gate_refused(bundle, tmp_path):
    import shutil
    b = tmp_path / "b"
    shutil.copytree(bundle, b)
    g = json.load(open(b / "gates.json"))
    g["status"] = "fail"
    json.dump(g, open(b / "gates.json", "w"))
    with pytest.raises(SystemExit):
        gfm.GlobalForecast(str(b))
    assert gfm.GlobalForecast(str(b), override=True).status == "fail"


def test_br12_ratio100_binned_by_stability():
    """BR12 opt-in: lapse column -> 1.14, inversion column -> 1.48; default levels_to_store stays 1.4 x 10 m."""
    lev = np.array([1000.0, 975.0, 950.0, 925.0])
    zm = np.array([100.0, 320.0, 540.0, 770.0]) * 9.80665                      # geopotential, ground at 0 m
    z = np.broadcast_to(zm[None, :, None], (1, 4, 2)).copy()
    t = np.stack([290.0 - 0.0065 * zm / 9.80665, 280.0 + 0.02 * zm / 9.80665], -1)[None]   # col 0 lapse, col 1 inversion
    sfc = {"u10": np.full((1, 2), 5.0), "v10": np.zeros((1, 2)), "t2m": np.array([[290.0, 280.0]]), "sp": np.full((1, 2), 1e5)}
    uv, r = np.ones((1, 4, 2)), np.full((1, 4, 2), 50.0)
    oro = np.zeros(2)
    m0 = mf.levels_to_store(lev, uv, uv, t, r, z, sfc, oro)
    assert np.array_equal(m0["u100"], mf.RATIO_100M * sfc["u10"])
    m1 = mf.levels_to_store(lev, uv, uv, t, r, z, sfc, oro, ratio100_mode="binned")
    assert np.allclose(m1["u100"][0], 5.0 * np.array([1.14, 1.48]))
    for k in ("u", "v", "t", "z", "d2m"):
        assert np.array_equal(m0[k], m1[k])


def test_rk2c_bundle_rep_sd_widens_sd_only(bundle, tmp_path):
    import shutil
    b = tmp_path / "b"
    shutil.copytree(bundle, b)
    gf0 = gfm.GlobalForecast(str(bundle))
    assert gf0.rep_sd is None                                                           # default bundle: off
    with np.load(b / "tables.npz") as t:
        tab = {k: t[k] for k in t.files}
    np.savez(b / "tables.npz", rep_sd=np.full(mf.D, 0.5, np.float32), **tab)
    gf = gfm.GlobalForecast(str(b))
    fc = np.linspace(-5, 30, mf.D).astype(np.float32)
    mu0, sd0 = gf0.correct(fc, 35.0, 20.0, 100.0, np.datetime64("2023-06-01T12"), 48.0)
    mu, sd = gf.correct(fc, 35.0, 20.0, 100.0, np.datetime64("2023-06-01T12"), 48.0)
    assert np.array_equal(mu, mu0) and np.allclose(sd, np.sqrt(sd0 ** 2 + 0.25), rtol=1e-5)
