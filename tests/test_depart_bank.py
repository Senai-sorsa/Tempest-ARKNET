"""REBUILD T6a: balloon - ERA5 departure bank added to training targets (train.py depart_bank; off by default)."""
import numpy as np

from tempest.generator.train import DEFAULTS, depart_key, depart_tables, train
from tempest.profiles.to_heights import HEIGHTS, PROFILE

NH = len(HEIGHTS)


def _bank(path, n=50, seed=0):
    rng = np.random.default_rng(seed)
    dp = np.zeros((n, 4, NH), np.float32)
    dp[:, :3] = rng.normal(size=(n, 3, NH))
    np.savez(path, depart=dp, lat=rng.uniform(-80, 80, n).astype(np.float32), month=rng.integers(1, 13, n).astype(np.int8))
    return dp


def test_default_off():
    assert DEFAULTS["depart_bank"] == ""


def test_tables_sorted_keys_and_normalised_differences(tmp_path):
    dp = _bank(tmp_path / "b.npz")
    nt = 4 * NH + 3
    ts = np.full(nt, 2.0)
    tab = depart_tables(tmp_path / "b.npz", ["u", "T"], ts, np.array([-85.0, 0.0, 89.0]), np.array([0.0, 180.0, 364.9]), nt)
    assert list(tab["key"]) == [0, 3 * 12 + 5, 5 * 12 + 11]
    assert tab["cnt"].sum() == len(dp) and tab["bank"].shape == (len(dp), nt)
    with np.load(tmp_path / "b.npz") as d:
        bk = depart_key(d["lat"], (d["month"] - 1) * 30.44 + 15)
    for k in np.flatnonzero(tab["cnt"]):                       # each key's slice holds exactly that key's departures
        rows = np.flatnonzero(bk == k)
        got = tab["bank"][tab["start"][k]:tab["start"][k] + tab["cnt"][k]].astype(np.float64)
        u = PROFILE.index("u")
        want = np.concatenate([dp[rows, u, :1], np.diff(dp[rows, u], axis=1)], 1) / 2.0
        assert np.allclose(got[:, u * NH:(u + 1) * NH], want, atol=2e-3)
        assert (got[:, PROFILE.index("v") * NH:(PROFILE.index("v") + 1) * NH] == 0).all()     # v not chosen -> untouched
        assert (got[:, 4 * NH:] == 0).all()                                                     # surface columns untouched


def test_train_with_bank_runs(tmp_path):
    _bank(tmp_path / "b.npz")
    rng = np.random.default_rng(1)
    n = 4000
    year = np.repeat(np.arange(2000, 2010), n // 10)
    doy = rng.uniform(0, 365, n)
    cond = np.stack([rng.uniform(-60, 60, n), np.sin(2 * np.pi * doy / 365.25), np.cos(2 * np.pi * doy / 365.25), year], 1).astype(np.float32)
    target = rng.normal(size=(n, 4 * NH + 3)).astype(np.float32)
    meta = dict(cond_names=["lat", "doy_sin", "doy_cos", "year"], target_names=[f"c{i}" for i in range(4 * NH + 3)])
    cfg = dict(width=16, depth=1, noise_dim=4, batch=256, steps=20, eval_every=10, val_years=2, depart_bank=str(tmp_path / "b.npz"))
    log = []
    ck = train(cond, target, year, cfg, device="cpu", log=log.append, meta=meta)
    assert any("depart_bank: 50 departures" in s for s in log) and np.isfinite(np.asarray(ck["history"][-1], float)).all()
    assert DEFAULTS["depart_prob"] == 1.0
    log = []
    ck = train(cond, target, year, {**cfg, "depart_prob": 0.5}, device="cpu", log=log.append, meta=meta)
    assert any("row share 0.5" in s for s in log) and np.isfinite(np.asarray(ck["history"][-1], float)).all()


def test_per_variable_scale(tmp_path):
    _bank(tmp_path / "b.npz")
    args = (tmp_path / "b.npz", ["u", "T"], np.full(4 * NH + 3, 2.0), np.array([0.0]), np.array([0.0]), 4 * NH + 3)
    a, b = depart_tables(*args), depart_tables(*args, {"T": 0.5})
    assert DEFAULTS["depart_var_scale"] == {} and np.array_equal(a["bank"], depart_tables(*args, {})["bank"])
    u, T = PROFILE.index("u"), PROFILE.index("T")
    assert np.array_equal(a["bank"][:, u * NH:(u + 1) * NH], b["bank"][:, u * NH:(u + 1) * NH])
    assert np.allclose(b["bank"][:, T * NH:(T + 1) * NH].astype(np.float64), 0.5 * a["bank"][:, T * NH:(T + 1) * NH].astype(np.float64), atol=2e-3)


def test_shear_tercile_keys(tmp_path):                            # T6b: depart_by_shear (off by default)
    from tempest.generator.train import shear15_of_target
    from tempest.calibrate.balloon_cov import bank
    assert DEFAULTS["depart_by_shear"] is False
    nt = 4 * NH + 3
    k1, k5 = (int(np.flatnonzero(np.asarray(HEIGHTS) == h)[0]) for h in (1000, 5000))
    prof = np.zeros((2, 4, NH)); prof[0, 0] = np.linspace(0, 30, NH); prof[1, 1] = -np.linspace(0, 10, NH)
    tgt = np.concatenate([np.concatenate([p[:, :1], np.diff(p, axis=1)], 1).reshape(-1) for p in prof]).reshape(2, -1)
    tgt = np.concatenate([tgt, np.zeros((2, 3))], 1)
    assert np.allclose(shear15_of_target(tgt), [prof[0, 0, k5] - prof[0, 0, k1], prof[1, 1, k1] - prof[1, 1, k5]])
    rng = np.random.default_rng(0)                                # bank(): shear15 from the ERA5 side of the pairs
    n = 60
    era = rng.normal(size=(n, 4, NH)); obs = era + rng.normal(size=(n, 4, NH))
    pr = dict(time=np.full(n, np.datetime64("2010-06-01T00", "h")), obs=obs, era=era, point=np.arange(n))
    bk = bank(pr, dict(lat=rng.uniform(-60, 60, n)))
    assert np.allclose(bk["shear15"], np.hypot(era[:, 0, k5] - era[:, 0, k1], era[:, 1, k5] - era[:, 1, k1]), atol=1e-5)
    np.savez(tmp_path / "b.npz", **bk)
    row_sh = np.array([0.0, np.median(bk["shear15"]), 1e3])
    tab = depart_tables(tmp_path / "b.npz", ["u"], np.ones(nt), np.zeros(3), np.full(3, 160.0), nt, row_shear=row_sh)
    base = depart_tables(tmp_path / "b.npz", ["u"], np.ones(nt), np.zeros(3), np.full(3, 160.0), nt)["key"]
    assert list(tab["key"]) == [base[0] * 3, base[0] * 3 + 1, base[0] * 3 + 2] and len(tab["cnt"]) == 216
    assert tab["cnt"].sum() == n


def test_snapshot_steps(tmp_path):                                # T15: snapshots at chosen eval steps, off by default, never overwritten
    import pytest, torch
    assert DEFAULTS["snapshot_steps"] == []
    rng = np.random.default_rng(1)
    n = 4000
    year = np.repeat(np.arange(2000, 2010), n // 10)
    cond = np.stack([rng.uniform(-60, 60, n), rng.normal(size=n), rng.normal(size=n), year], 1).astype(np.float32)
    target = rng.normal(size=(n, 4 * NH + 3)).astype(np.float32)
    meta = dict(cond_names=["lat", "a", "b", "year"], target_names=[f"c{i}" for i in range(4 * NH + 3)])
    cfg = dict(width=16, depth=1, noise_dim=4, batch=256, steps=20, eval_every=10, val_years=2, keep_last=True, snapshot_steps=[10, 20])
    out = tmp_path / "m.pt"
    ck = train(cond, target, year, cfg, out=str(out), device="cpu", log=lambda s: None, meta=meta, members=2)
    s10, s20 = (torch.load(tmp_path / f"m_step{k}.pt", weights_only=False) for k in (10, 20))
    assert len(s10["members"]) == 2
    for a, b in zip(s20["members"], ck["members"]):               # keep_last: the last snapshot is the saved network
        assert all(torch.equal(a["state"][k], b["state"][k]) for k in a["state"])
    assert not all(torch.equal(s10["members"][0]["state"][k], s20["members"][0]["state"][k]) for k in s10["members"][0]["state"])
    (tmp_path / "m2_step10.pt").write_bytes(b"")
    with pytest.raises(FileExistsError):
        train(cond, target, year, cfg, out=str(tmp_path / "m2.pt"), device="cpu", log=lambda s: None, meta=meta, members=2)


def test_demean(tmp_path):                                        # T6c: per-cell zero-mean departures, off by default
    assert DEFAULTS["depart_demean"] is False
    dp = _bank(tmp_path / "b.npz", n=300)
    nt = 4 * NH + 3
    args = (tmp_path / "b.npz", ["u", "T"], np.full(nt, 2.0), np.array([0.0]), np.array([0.0]), nt)
    a, b = depart_tables(*args), depart_tables(*args, demean=True)
    assert np.array_equal(a["cnt"], b["cnt"]) and not np.allclose(a["bank"], b["bank"])
    for k in np.flatnonzero(b["cnt"]):
        blk = lambda t: t["bank"][t["start"][k]:t["start"][k] + t["cnt"][k]].astype(np.float64)
        assert np.allclose(blk(b).mean(0), 0, atol=2e-3)                       # zero mean per cell
        assert np.allclose(blk(a) - blk(a).mean(0), blk(b), atol=4e-3)        # same shape of each departure


def test_var_zmin(tmp_path):                                      # T6e: T departures only from a height up, off by default
    assert DEFAULTS["depart_var_zmin"] == {}
    _bank(tmp_path / "b.npz")
    nt = 4 * NH + 3
    args = (tmp_path / "b.npz", ["u", "T"], np.ones(nt), np.array([0.0]), np.array([0.0]), nt)
    a, b = depart_tables(*args), depart_tables(*args, var_zmin={"T": 12000})
    u, T = PROFILE.index("u"), PROFILE.index("T")
    assert np.array_equal(a["bank"][:, u * NH:(u + 1) * NH], b["bank"][:, u * NH:(u + 1) * NH])   # other variables untouched
    prof = lambda t: np.cumsum(t["bank"][:, T * NH:(T + 1) * NH].astype(np.float64), 1)          # back to profile departures
    H = np.asarray(HEIGHTS, float)
    assert np.allclose(prof(b)[:, H <= 10000], 0, atol=1e-2)                                      # zero up to zmin - 2 km
    assert np.allclose(prof(b)[:, H >= 12000], prof(a)[:, H >= 12000], atol=3e-2)                 # full from zmin up


def test_scale_anom(tmp_path):                                    # T24: per-variable scale on the anomaly only, mean kept x1; off by default
    assert DEFAULTS["depart_scale_anom"] is False
    _bank(tmp_path / "b.npz", n=300)
    nt = 4 * NH + 3
    args = (tmp_path / "b.npz", ["u", "T"], np.full(nt, 2.0), np.array([0.0]), np.array([0.0]), nt)
    one, whole, anom = depart_tables(*args), depart_tables(*args, {"T": 1.4}), depart_tables(*args, {"T": 1.4}, scale_anom=True)
    assert np.array_equal(depart_tables(*args, scale_anom=True)["bank"], one["bank"])             # no var_scale -> unchanged
    u, T = PROFILE.index("u"), PROFILE.index("T")
    assert np.array_equal(anom["bank"][:, u * NH:(u + 1) * NH], one["bank"][:, u * NH:(u + 1) * NH])
    for k in np.flatnonzero(one["cnt"]):
        blk = lambda t: t["bank"][t["start"][k]:t["start"][k] + t["cnt"][k], T * NH:(T + 1) * NH].astype(np.float64)
        assert np.allclose(blk(anom).mean(0), blk(one).mean(0), atol=2e-3)                             # cell mean kept
        assert np.allclose(blk(anom) - blk(anom).mean(0), 1.4 * (blk(one) - blk(one).mean(0)), atol=5e-3)   # anomaly x1.4
        assert not np.allclose(blk(whole).mean(0), blk(one).mean(0), atol=2e-3)                        # old way moves the mean


def test_scale_zmax(tmp_path):                                    # T26: anomaly scale only up to a height, off by default
    import pytest
    assert DEFAULTS["depart_scale_zmax"] == 0.0
    _bank(tmp_path / "b.npz", n=300)
    nt = 4 * NH + 3
    ts = np.linspace(1.0, 3.0, nt)
    args = (tmp_path / "b.npz", ["u", "T"], ts, np.array([0.0]), np.array([0.0]), nt)
    one, full = depart_tables(*args), depart_tables(*args, {"u": 1.4}, scale_anom=True)
    cap = depart_tables(*args, {"u": 1.4}, scale_anom=True, scale_zmax=12000.0)
    with pytest.raises(AssertionError):
        depart_tables(*args, {"u": 1.4}, scale_zmax=12000.0)
    u, T = PROFILE.index("u"), PROFILE.index("T")
    H = np.asarray(HEIGHTS, float)
    assert np.array_equal(cap["bank"][:, T * NH:(T + 1) * NH], one["bank"][:, T * NH:(T + 1) * NH])
    prof = lambda t, k: np.cumsum(t["bank"][t["start"][k]:t["start"][k] + t["cnt"][k], u * NH:(u + 1) * NH].astype(np.float64) * ts[u * NH:(u + 1) * NH], 1)
    for k in np.flatnonzero(one["cnt"]):
        a1, af, ac = prof(one, k), prof(full, k), prof(cap, k)
        an = lambda p: p - p.mean(0)
        assert np.allclose(ac.mean(0), a1.mean(0), atol=2e-2)                                      # cell mean kept
        assert np.allclose(an(ac)[:, H <= 12000], an(af)[:, H <= 12000], atol=3e-2)                # x1.4 up to zmax
        assert np.allclose(an(ac)[:, H >= 14000], an(a1)[:, H >= 14000], atol=3e-2)                # x1 from zmax + 2 km

    per = depart_tables(*args, {"u": 1.4, "T": 1.4}, scale_anom=True, scale_zmax={"u": 12000.0})    # T30: cap u only
    both = depart_tables(*args, {"u": 1.4, "T": 1.4}, scale_anom=True)
    assert np.array_equal(per["bank"][:, u * NH:(u + 1) * NH], cap["bank"][:, u * NH:(u + 1) * NH])   # u as the float cap
    assert np.array_equal(per["bank"][:, T * NH:(T + 1) * NH], both["bank"][:, T * NH:(T + 1) * NH])  # T uncapped
    with pytest.raises(AssertionError):
        depart_tables(*args, {"u": 1.4}, scale_anom=True, scale_zmax={"q": 12000.0})


def test_zone_scale(tmp_path):                                    # T27: per-zone anomaly factors, off by default
    import pytest
    assert DEFAULTS["depart_zone_scale"] == {}
    _bank(tmp_path / "b.npz", n=600)
    nt = 4 * NH + 3
    args = (tmp_path / "b.npz", ["u", "T"], np.full(nt, 2.0), np.array([0.0]), np.array([0.0]), nt)
    one = depart_tables(*args)
    zs = depart_tables(*args, {"u": 1.2}, scale_anom=True, zone_scale={"T": [1.0, 1.4, 2.0]})
    with pytest.raises(AssertionError):
        depart_tables(*args, zone_scale={"T": [1.0, 1.4, 2.0]})
    with pytest.raises(AssertionError):
        depart_tables(*args, scale_anom=True, zone_scale={"T": [1.0, 1.4]})
    u, T = PROFILE.index("u"), PROFILE.index("T")
    uni = depart_tables(*args, {"u": 1.2}, scale_anom=True)
    assert np.array_equal(zs["bank"][:, u * NH:(u + 1) * NH], uni["bank"][:, u * NH:(u + 1) * NH])   # scalar var_scale path unchanged
    for k in np.flatnonzero(one["cnt"]):
        f = {0: 2.0, 1: 1.4, 2: 1.0, 3: 1.0, 4: 1.4, 5: 2.0}[k // 12]                                # key zone -> factor
        blk = lambda t: t["bank"][t["start"][k]:t["start"][k] + t["cnt"][k], T * NH:(T + 1) * NH].astype(np.float64)
        assert np.allclose(blk(zs).mean(0), blk(one).mean(0), atol=2e-3)                              # cell mean kept
        assert np.allclose(blk(zs) - blk(zs).mean(0), f * (blk(one) - blk(one).mean(0)), atol=6e-3)


def test_scale_zmin(tmp_path):                                    # T31: per-zone height below which the anomaly factor is x1, off by default
    import pytest
    assert DEFAULTS["depart_scale_zmin"] == {}
    _bank(tmp_path / "b.npz", n=600)
    nt = 4 * NH + 3
    ts = np.linspace(1.0, 3.0, nt)
    args = (tmp_path / "b.npz", ["u", "T"], ts, np.array([0.0]), np.array([0.0]), nt)
    one, full = depart_tables(*args), depart_tables(*args, {"T": 1.4}, scale_anom=True)
    zm = depart_tables(*args, {"T": 1.4}, scale_anom=True, scale_zmin={"T": [4000.0, 0.0, 0.0]})
    off = depart_tables(*args, {"T": 1.4}, scale_anom=True, scale_zmin={"T": [0.0, 0.0, 0.0]})
    with pytest.raises(AssertionError):
        depart_tables(*args, {"T": 1.4}, scale_zmin={"T": [4000.0, 0.0, 0.0]})
    with pytest.raises(AssertionError):
        depart_tables(*args, {"T": 1.4}, scale_anom=True, scale_zmin={"T": [4000.0, 0.0]})
    assert np.allclose(off["bank"].astype(np.float64), full["bank"].astype(np.float64), atol=2e-3)     # all-zero heights = no fade
    T, H = PROFILE.index("T"), np.asarray(HEIGHTS, float)
    prof = lambda t, k: np.cumsum(t["bank"][t["start"][k]:t["start"][k] + t["cnt"][k], T * NH:(T + 1) * NH].astype(np.float64) * ts[T * NH:(T + 1) * NH], 1)
    an = lambda p: p - p.mean(0)
    for k in np.flatnonzero(one["cnt"]):
        a1, af, az = prof(one, k), prof(full, k), prof(zm, k)
        assert np.allclose(az.mean(0), a1.mean(0), atol=2e-2)                                          # cell mean kept
        if k // 12 in (2, 3):                                                                          # tropical cell
            assert np.allclose(an(az)[:, H <= 4000], an(a1)[:, H <= 4000], atol=3e-2)                  # x1 below zmin
            assert np.allclose(an(az)[:, H >= 6000], an(af)[:, H >= 6000], atol=3e-2)                  # x1.4 from zmin + 2 km
        else:
            assert np.allclose(an(az), an(af), atol=3e-2)                                              # mid / polar untouched


def test_flow_scale(tmp_path):                                     # T47: wind departures x the row's low-level speed factor, off by default
    assert DEFAULTS["depart_flow_scale"] == 0.0
    _bank(tmp_path / "b.npz")
    rng = np.random.default_rng(2)
    n = 4000
    year = np.repeat(np.arange(2000, 2010), n // 10)
    doy = rng.uniform(0, 365, n)
    cond = np.stack([rng.uniform(-60, 60, n), np.sin(2 * np.pi * doy / 365.25), np.cos(2 * np.pi * doy / 365.25), year], 1).astype(np.float32)
    target = rng.normal(size=(n, 4 * NH + 3)).astype(np.float32)
    meta = dict(cond_names=["lat", "doy_sin", "doy_cos", "year"], target_names=[f"c{i}" for i in range(4 * NH + 3)])
    cfg = dict(width=16, depth=1, noise_dim=4, batch=256, steps=20, eval_every=10, val_years=2, depart_bank=str(tmp_path / "b.npz"),
               depart_vars=["u", "v", "T"], depart_flow_scale=1.0)
    log = []
    ck = train(cond, target, year, cfg, device="cpu", log=log.append, meta=meta)
    line = [s for s in log if s.startswith("depart_flow_scale 1.0")]
    assert line and "median 1.00" in line[0] and np.isfinite(np.asarray(ck["history"][-1], float)).all()


def test_scale_smooth(tmp_path):                                  # T59n: extra anomaly part only on a height-smoothed copy, off by default
    import pytest
    assert DEFAULTS["depart_scale_smooth"] == {}
    _bank(tmp_path / "b.npz", n=600)
    nt = 4 * NH + 3
    ts = np.linspace(1.0, 3.0, nt)
    args = (tmp_path / "b.npz", ["u", "T"], ts, np.array([0.0]), np.array([0.0]), nt)
    one, full = depart_tables(*args), depart_tables(*args, {"T": 1.4}, scale_anom=True)
    sm = depart_tables(*args, {"T": 1.4}, scale_anom=True, scale_smooth={"T": 1000.0})
    tiny = depart_tables(*args, {"T": 1.4}, scale_anom=True, scale_smooth={"T": 1e-3})
    with pytest.raises(AssertionError):
        depart_tables(*args, {"T": 1.4}, scale_smooth={"T": 1000.0})                                   # needs scale_anom
    with pytest.raises(AssertionError):
        depart_tables(*args, {"T": 1.4}, scale_anom=True, scale_smooth={"q": 1000.0})
    f64 = lambda t: t["bank"].astype(np.float64)
    assert np.allclose(f64(tiny), f64(full), atol=2e-3)                                                # sigma -> 0: plain scaling
    T, U = PROFILE.index("T"), PROFILE.index("u")
    assert np.array_equal(sm["bank"][:, U * NH:(U + 1) * NH], one["bank"][:, U * NH:(U + 1) * NH])     # other variables untouched
    prof = lambda t, k: np.cumsum(t["bank"][t["start"][k]:t["start"][k] + t["cnt"][k], T * NH:(T + 1) * NH].astype(np.float64) * ts[T * NH:(T + 1) * NH], 1)
    step = lambda p: np.diff(p - p.mean(0), axis=1).var()                                              # small-scale (height-step) variance
    for k in np.flatnonzero(one["cnt"])[:5]:
        a1, af, asm = prof(one, k), prof(full, k), prof(sm, k)
        assert np.allclose(asm.mean(0), a1.mean(0), atol=2e-2)                                         # cell mean kept
        assert step(a1) < step(asm) < step(af)                                                         # adds less step noise than plain x1.4


def test_bank_rh_dpd_opt_in():                                    # H5a: dpd departures in the RH slot only when asked
    from tempest.calibrate.balloon_cov import bank
    from tempest.generator.sample import dpd_from_rh
    rng = np.random.default_rng(1)
    n = 40
    era = rng.normal(size=(n, 4, NH)); era[:, 2] += 260.0; era[:, 3] = 50.0
    obs = era + rng.normal(size=(n, 4, NH)); obs[:, 3] = 70.0
    obs[:, 3, 30:] = np.nan                                        # balloon RH lost aloft
    obs[0, 3, 5:] = np.nan                                         # too few RH heights -> stays 0
    pr = dict(time=np.full(n, np.datetime64("2010-06-01T00", "h")), obs=obs, era=era, point=np.arange(n))
    pts = dict(lat=rng.uniform(-60, 60, n))
    a, b = bank(pr, pts), bank(pr, pts, rh_dpd=True)
    assert np.array_equal(a["depart"][:, :3], b["depart"][:, :3]) and not a["depart"][:, 3].any()
    assert not b["depart"][0, 3].any()
    want = dpd_from_rh(obs[1, 2, 10], 70.0) - dpd_from_rh(era[1, 2, 10], 50.0)
    assert np.isclose(b["depart"][1, 3, 10], want, atol=1e-5) and want < 0     # moister balloon -> smaller depression
    top = np.asarray(HEIGHTS, float)[29]
    above = np.asarray(HEIGHTS, float) >= top + 2000.0
    assert not b["depart"][1:, 3, above].any() and np.isfinite(b["depart"]).all()


def test_var_zmax(tmp_path):                                      # SB5: departures only up to a height, off by default
    assert DEFAULTS["depart_var_zmax"] == {}
    _bank(tmp_path / "b.npz")
    nt = 4 * NH + 3
    args = (tmp_path / "b.npz", ["u", "T"], np.ones(nt), np.array([0.0]), np.array([0.0]), nt)
    a, b = depart_tables(*args), depart_tables(*args, var_zmax={"T": 12000})
    assert np.array_equal(a["bank"], depart_tables(*args, var_zmax={})["bank"])
    u, T = PROFILE.index("u"), PROFILE.index("T")
    assert np.array_equal(a["bank"][:, u * NH:(u + 1) * NH], b["bank"][:, u * NH:(u + 1) * NH])   # other variables untouched
    prof = lambda t: np.cumsum(t["bank"][:, T * NH:(T + 1) * NH].astype(np.float64), 1)
    H = np.asarray(HEIGHTS, float)
    assert np.allclose(prof(b)[:, H >= 14000], 0, atol=1e-2)                                      # zero from zmax + 2 km
    assert np.allclose(prof(b)[:, H <= 12000], prof(a)[:, H <= 12000], atol=3e-2)                 # full up to zmax


def test_demean_zmin(tmp_path):                                   # SB7: cell-mean profile removed only above a height, off by default
    assert DEFAULTS["depart_demean_zmin"] == {}
    _bank(tmp_path / "b.npz")
    nt = 4 * NH + 3
    args = (tmp_path / "b.npz", ["u", "T"], np.ones(nt), np.array([0.0]), np.array([0.0]), nt)
    a, b = depart_tables(*args), depart_tables(*args, demean_zmin={"T": 10000})
    assert np.array_equal(a["bank"], depart_tables(*args, demean_zmin={})["bank"])
    u, T = PROFILE.index("u"), PROFILE.index("T")
    assert np.array_equal(a["bank"][:, u * NH:(u + 1) * NH], b["bank"][:, u * NH:(u + 1) * NH])   # other variables untouched
    prof = lambda t: np.cumsum(t["bank"][:, T * NH:(T + 1) * NH].astype(np.float64), 1)
    H = np.asarray(HEIGHTS, float)
    c = b["cnt"] > 0
    rows = np.repeat(np.arange(len(b["cnt"])), b["cnt"])          # bank is sorted by key
    for k in np.flatnonzero(c):
        pa, pb = prof(a)[rows == k], prof(b)[rows == k]
        assert np.allclose(pb[:, H <= 10000], pa[:, H <= 10000], atol=3e-2)                       # untouched below zmin
        assert np.allclose(pb[:, H >= 12000].mean(0), 0, atol=3e-2)                                # zero cell mean from zmin + 2 km
        assert np.allclose(pb[:, H >= 12000] - pb[:, H >= 12000].mean(0), pa[:, H >= 12000] - pa[:, H >= 12000].mean(0), atol=3e-2)   # spread kept


def test_var_zmax_by_zone(tmp_path):                              # SB9: per-zone height (tropics, mid, polar), 0 = no fade in that zone
    _bank(tmp_path / "b.npz")
    nt = 4 * NH + 3
    args = (tmp_path / "b.npz", ["u", "T"], np.ones(nt), np.array([0.0]), np.array([0.0]), nt)
    a = depart_tables(*args)
    assert np.array_equal(depart_tables(*args, var_zmax={"T": 12000})["bank"], depart_tables(*args, var_zmax={"T": [12000, 12000, 12000]})["bank"])
    b = depart_tables(*args, var_zmax={"T": [0, 0, 12000]})
    with np.load(tmp_path / "b.npz") as d:
        lat, mon = np.asarray(d["lat"]), np.asarray(d["month"])
    pol = (np.abs(lat) >= 60)[np.argsort(depart_key(lat, (mon - 1) * 30.44 + 15), kind="stable")]   # bank rows are sorted by key
    assert pol.any() and (~pol).any()
    T = PROFILE.index("T")
    prof = np.cumsum(b["bank"][:, T * NH:(T + 1) * NH].astype(np.float64), 1)
    assert np.allclose(prof[pol][:, np.asarray(HEIGHTS, float) >= 14000], 0, atol=1e-2)          # polar rows faded
    assert np.array_equal(b["bank"][~pol], a["bank"][~pol])                                       # other zones untouched


def test_scale_smooth_ramp(tmp_path):                             # V3 s1.42 (B4): sigma ramps 0 -> full over [z0, z1]; off by default
    import pytest
    assert DEFAULTS["depart_scale_smooth_ramp"] == []
    _bank(tmp_path / "b.npz", n=600)
    nt = 4 * NH + 3
    ts = np.linspace(1.0, 3.0, nt)
    args = (tmp_path / "b.npz", ["u", "T"], ts, np.array([0.0]), np.array([0.0]), nt)
    kw = dict(scale_anom=True, scale_smooth={"T": 1000.0})
    sm = depart_tables(*args, {"T": 1.4}, **kw)
    r0 = depart_tables(*args, {"T": 1.4}, **kw, smooth_ramp=[])                                       # [] = constant sigma, bit-equal
    assert np.array_equal(sm["bank"], r0["bank"])
    full = depart_tables(*args, {"T": 1.4}, scale_anom=True)
    rp = depart_tables(*args, {"T": 1.4}, **kw, smooth_ramp=[500.0, 1500.0])
    far = depart_tables(*args, {"T": 1.4}, **kw, smooth_ramp=[1e5, 2e5])                              # sigma 0 at every height
    assert np.array_equal(far["bank"], full["bank"])                                                  # = plain scaling
    T = PROFILE.index("T")
    prof = lambda t: np.cumsum(t["bank"][:, T * NH:(T + 1) * NH].astype(np.float64) * ts[T * NH:(T + 1) * NH], 1)
    h = np.asarray(HEIGHTS)
    lo = h < 500
    assert np.allclose(prof(rp)[:, lo], prof(full)[:, lo], atol=2e-3)                                  # below z0: plain factor
    assert not np.allclose(prof(rp)[:, h > 3000], prof(full)[:, h > 3000], atol=2e-3)                  # aloft: smoothed
    with pytest.raises(AssertionError):
        depart_tables(*args, {"T": 1.4}, scale_anom=True, smooth_ramp=[500.0, 1500.0])               # needs scale_smooth
    with pytest.raises(AssertionError):
        depart_tables(*args, {"T": 1.4}, **kw, smooth_ramp=[1500.0, 500.0])


def test_stab_adjust(tmp_path):                                   # V3 s1.44: depart_stab_n2, off by default
    import torch
    from tempest.generator.train import stab_adjust
    assert DEFAULTS["depart_stab_n2"] == 0.0
    z = np.asarray(HEIGHTS, np.float64)
    lev = 290.0 - 0.0065 * z                                       # standard lapse: stable everywhere
    k = int(np.searchsorted(z, 3000)); lev[k + 1] = lev[k] - 30.0   # superadiabatic layer at 3 km
    j = int(np.searchsorted(z, 300)); lev[j + 1] = lev[j] - 10.0    # unstable layer in the boundary layer: kept
    ti, nt = PROFILE.index("T"), 4 * NH + 3
    raw = np.zeros((2, nt)); raw[:, ti * NH:(ti + 1) * NH] = np.concatenate([lev[:1], np.diff(lev)])
    raw[1, ti * NH:(ti + 1) * NH] = np.concatenate([290.0 - 0.0065 * z[:1], np.diff(290.0 - 0.0065 * z)])
    tm, ts = torch.full((nt,), 0.5, dtype=torch.float64), torch.full((nt,), 2.0, dtype=torch.float64)
    t = (torch.as_tensor(raw) - tm) / ts
    out = stab_adjust(t, tm, ts, ti, NH, 1e-5, 1500.0, sweeps=400)   # a 30 K jump spreads over many layers; training uses 5 sweeps on small violations
    got = (out[:, ti * NH:(ti + 1) * NH] * ts[0] + tm[0]).cumsum(1).numpy()
    dz, zm = np.diff(z), 0.5 * (z[1:] + z[:-1])
    n2 = 9.80665 / (0.5 * (got[0, 1:] + got[0, :-1])) * (np.diff(got[0]) / dz + 9.80665 / 1004.0)
    assert (n2[zm >= 1500] >= 1e-5 - 1e-7).all() and n2[j] < 0   # fixed aloft, boundary layer untouched
    assert np.allclose(got[1], 290.0 - 0.0065 * z) and torch.equal(out[:, :ti * NH], t[:, :ti * NH])
    assert np.isclose(got[0].mean(), lev.mean(), atol=1e-6)        # pair moves keep the column mean
    _bank(tmp_path / "b.npz")
    rng = np.random.default_rng(1)
    n = 2000
    doy = rng.uniform(0, 365, n)
    year = np.repeat(np.arange(2000, 2010), n // 10)
    cond = np.stack([rng.uniform(-60, 60, n), np.sin(2 * np.pi * doy / 365.25), np.cos(2 * np.pi * doy / 365.25), year], 1).astype(np.float32)
    target = rng.normal(size=(n, nt)).astype(np.float32)
    meta = dict(cond_names=["lat", "doy_sin", "doy_cos", "year"], target_names=[f"c{i}" for i in range(nt)])
    ck = train(cond, target, year, dict(width=16, depth=1, noise_dim=4, batch=256, steps=10, eval_every=5, val_years=2,
                                        depart_bank=str(tmp_path / "b.npz"), depart_stab_n2=2e-5), device="cpu", log=lambda s: None, meta=meta)
    assert np.isfinite(np.asarray(ck["history"][-1], float)).all()


def test_depart_skip_rows(tmp_path):     # V3 s1.101b: skipped rows get no departure; all-False is the old run
    import pytest
    import torch
    _bank(tmp_path / "b.npz")
    rng = np.random.default_rng(1)
    n = 4000
    year = np.repeat(np.arange(2000, 2010), n // 10)
    doy = rng.uniform(0, 365, n)
    cond = np.stack([rng.uniform(-60, 60, n), np.sin(2 * np.pi * doy / 365.25), np.cos(2 * np.pi * doy / 365.25), year], 1).astype(np.float32)
    target = rng.normal(size=(n, 4 * NH + 3)).astype(np.float32)
    meta = dict(cond_names=["lat", "doy_sin", "doy_cos", "year"], target_names=[f"c{i}" for i in range(4 * NH + 3)])
    cfg = dict(width=16, depth=1, noise_dim=4, batch=256, steps=20, eval_every=10, val_years=2, depart_bank=str(tmp_path / "b.npz"), depart_prob=0.7)

    def go(c, **kw):
        torch.manual_seed(0)
        return np.asarray(train(cond, target, year, c, device="cpu", log=lambda *_: None, meta=meta, **kw)["history"], float)
    ref = go(cfg)
    assert DEFAULTS["depart_skip_array"] is None
    assert (go(cfg, depart_skip=np.zeros(n, bool)) == ref).all()
    allskip = go(cfg, depart_skip=np.ones(n, bool))
    assert (allskip == go({**cfg, "depart_scale": 0.0})).all() and not (allskip == ref).all()
    with pytest.raises(ValueError):
        go({**cfg, "depart_bank": ""}, depart_skip=np.ones(n, bool))


def test_depart_pick(tmp_path):     # V3 dr.25: of K departures keep the one that gives the row as many low-Ri layers as the donor had; off by default
    import sys

    import pytest
    import torch
    from tempest.generator.train import file_sha256, load_pick_count, low_ri_count
    sys.path.insert(0, "scripts/global")
    from v3_layerstab_read import layers
    assert DEFAULTS["depart_pick"] == 0 and DEFAULTS["depart_pick_count"] == ""
    z, nt, rng = np.asarray(HEIGHTS, float), 4 * NH + 3, np.random.default_rng(3)
    T = np.maximum(290.0 - 0.0065 * z, 215.0) + rng.normal(0, 2.0, (300, NH))
    u, v = (np.cumsum(rng.normal(0, 3.0, (300, NH)), 1) for _ in "uv")
    raw = np.zeros((300, nt))
    for k, x in (("u", u), ("v", v), ("T", T)):
        i = PROFILE.index(k); raw[:, i * NH:(i + 1) * NH] = np.concatenate([x[:, :1], np.diff(x, axis=1)], 1)
    mid = 0.5 * (z[1:] + z[:-1])
    want = np.nansum(layers(u, v, T, z)[0][:, (mid >= 1000) & (mid < 12000)], 1)
    tm, ts = torch.full((nt,), 0.5, dtype=torch.float64), torch.full((nt,), 2.0, dtype=torch.float64)
    got = low_ri_count(((torch.as_tensor(raw) - tm) / ts).reshape(3, 100, nt), tm, ts, NH).reshape(-1).numpy()
    assert (got == want).all() and len(np.unique(want)) > 3        # the reader's own count
    _bank(tmp_path / "b.npz")
    good = dict(nlow=np.arange(50, dtype=np.int16), heights=z, bank_sha256=file_sha256(tmp_path / "b.npz"), year_max=2018)
    np.savez(tmp_path / "n.npz", **good)
    assert (load_pick_count(tmp_path / "n.npz", tmp_path / "b.npz") == np.arange(50)).all()
    for i, bad in enumerate((dict(bank_sha256="x"), dict(heights=z[:-1]), dict(year_max=2022))):
        np.savez(tmp_path / f"bad{i}.npz", **{**good, **bad})
        with pytest.raises(ValueError):
            load_pick_count(tmp_path / f"bad{i}.npz", tmp_path / "b.npz")
    n = 4000
    doy, year = rng.uniform(0, 365, n), np.repeat(np.arange(2000, 2010), n // 10)
    cond = np.stack([rng.uniform(-60, 60, n), np.sin(2 * np.pi * doy / 365.25), np.cos(2 * np.pi * doy / 365.25), year], 1).astype(np.float32)
    target = rng.normal(size=(n, nt)).astype(np.float32)
    meta = dict(cond_names=["lat", "doy_sin", "doy_cos", "year"], target_names=[f"c{i}" for i in range(nt)])
    cfg = dict(width=16, depth=1, noise_dim=4, batch=256, steps=10, eval_every=5, val_years=2, depart_bank=str(tmp_path / "b.npz"))

    def go(**k):
        torch.manual_seed(0)
        return np.asarray(train(cond, target, year, {**cfg, **k}, device="cpu", log=lambda *_: None, meta=meta)["history"], float)
    ref, on = go(), dict(depart_pick=4, depart_pick_count=str(tmp_path / "n.npz"))
    assert (go(depart_pick=0) == ref).all()
    a = go(**on)
    assert np.isfinite(a).all() and not (a == ref).all() and (go(**on) == a).all()
    for bad in (dict(depart_pick=1), dict(on, depart_pick=0), dict(on, depart_flow_scale=0.5)):
        with pytest.raises(ValueError):
            go(**bad)


def test_bank_t_shift_reaches_every_draw_at_x1(tmp_path):     # V3 dr.25: depart_bank_recentre.py takes one T profile per |lat| zone out of the bank
    from tempest.generator.train import depart_tables
    from tempest.profiles.to_heights import HEIGHTS
    nh, rg = len(HEIGHTS), np.random.default_rng(0)
    lat, mon = rg.uniform(-89, 89, 900).astype(np.float32), rg.integers(1, 13, 900).astype(np.int8)
    dep = rg.normal(0, 2, (900, 4, nh)).cumsum(-1).astype(np.float32) * .2
    s, z = np.stack([np.sin(np.arange(nh) / (4 + i)) * .5 for i in range(3)]), np.digitize(abs(lat), [30, 60])
    dep2 = dep.copy(); dep2[:, 2] -= s[z].astype(np.float32)
    out = []
    for n, d in (("a", dep), ("b", dep2)):
        np.savez(tmp_path / f"{n}.npz", depart=d, lat=lat, month=mon, shear15=np.zeros(900, np.float32))
        out.append(depart_tables(str(tmp_path / f"{n}.npz"), ["u", "v", "T"], np.ones(4 * nh), lat, (mon - 1) * 30.44 + 15, 4 * nh, {"u": 1.5, "v": 1.5, "T": 1.6}, None, False,
                                 {"u": 1000., "v": 1000.}, True, 16000., None, {"T": [4000., 0., 0.], "u": [1000.] * 3, "v": [1000.] * 3}))
    a, b = out
    assert (a["order"] == b["order"]).all()
    df = (a["bank"].astype(float) - b["bank"].astype(float)).reshape(900, 4, nh)
    assert abs(df[:, [0, 1, 3]]).max() == 0
    assert abs(df[:, 2].cumsum(-1) - s[z[a["order"]]]).max() < .02          # float16 steps


def test_depart_swap(tmp_path):     # V3 dr.42: rows of one cell and size class exchange donors toward the donors' own low-Ri counts; off by default
    import pytest
    import torch
    from tempest.generator.train import depart_size_class, file_sha256, low_ri_count, swap_donors
    assert DEFAULTS["depart_swap"] == 0
    z, nt, rng = np.asarray(HEIGHTS, float), 4 * NH + 3, np.random.default_rng(3)
    _bank(tmp_path / "b.npz", 900)
    n = 4000
    lat, doy, year = rng.uniform(-60, 60, n), rng.uniform(0, 365, n), np.repeat(np.arange(2000, 2010), n // 10)
    tab = depart_tables(str(tmp_path / "b.npz"), ["u", "v", "T"], np.full(nt, 2.0), lat, doy, nt)
    ck = np.repeat(np.arange(72), tab["cnt"])
    size = depart_size_class(tab, np.full(nt, 2.0), 3)
    num = np.stack([np.bincount(ck[size == c], minlength=72) for c in range(3)])
    assert size.min() == 0 and size.max() == 2 and (np.ptp(num, axis=0) <= 1).all()          # equal counts in every cell
    i = PROFILE.index("T")
    big = ((tab["bank"][:, i * NH:(i + 1) * NH].astype(float) * 2).cumsum(1)[:, (z >= 1000) & (z <= 12000)] ** 2).mean(1)
    assert big[size == 2].mean() > big[size == 1].mean() > big[size == 0].mean()
    lev = np.zeros((500, 4, NH))
    lev[:, i] = np.maximum(290.0 - 0.0065 * z, 215.0)
    t = torch.as_tensor(np.concatenate([np.diff(lev, axis=2, prepend=0).reshape(500, -1), np.zeros((500, 3))], 1) / 2.0, dtype=torch.float32)
    t[:, :2 * NH] += torch.as_tensor(rng.normal(0, 1.0, (500, 2 * NH)), dtype=torch.float32)
    tm, ts = torch.zeros(nt), torch.full((nt,), 2.0)
    dep = dict(bank=torch.from_numpy(tab["bank"]), nlow=torch.as_tensor(rng.integers(0, 20, 900), dtype=torch.float32))
    j = torch.as_tensor(rng.integers(0, 900, 500))
    group = torch.from_numpy(ck * 3 + size)
    miss = lambda q: float((low_ri_count(t + dep["bank"][q].float(), tm, ts, NH) - dep["nlow"][q]).abs().sum())
    q = swap_donors(t, j, group[j], dep, 15, 1.0, tm, ts, torch.Generator().manual_seed(0))
    assert (q.sort()[0] == j.sort()[0]).all() and (group[q] == group[j]).all() and miss(q) < miss(j)   # same donors, same cell and class
    assert (swap_donors(t[:0], j[:0], group[j[:0]], dep, 2, 1.0, tm, ts, torch.Generator()) == j[:0]).all()
    np.savez(tmp_path / "n.npz", nlow=rng.integers(0, 9, 900).astype(np.int16), heights=z, bank_sha256=file_sha256(tmp_path / "b.npz"), year_max=2018)
    cond = np.stack([lat, np.sin(2 * np.pi * doy / 365.25), np.cos(2 * np.pi * doy / 365.25), year], 1).astype(np.float32)
    target = rng.normal(size=(n, nt)).astype(np.float32)
    meta = dict(cond_names=["lat", "doy_sin", "doy_cos", "year"], target_names=[f"c{i}" for i in range(nt)])
    cfg = dict(width=16, depth=1, noise_dim=4, batch=256, steps=10, eval_every=5, val_years=2, depart_prob=0.7, depart_bank=str(tmp_path / "b.npz"))

    def go(**k):
        torch.manual_seed(0)
        return np.asarray(train(cond, target, year, {**cfg, **k}, device="cpu", log=lambda *_: None, meta=meta)["history"], float)
    ref, on = go(), dict(depart_swap=3, depart_pick_count=str(tmp_path / "n.npz"))
    assert (go(depart_swap=0, depart_swap_classes=2) == ref).all()
    a = go(**on)
    assert np.isfinite(a).all() and not (a == ref).all() and (go(**on) == a).all()
    for bad in (dict(depart_swap=3), dict(on, depart_swap=0), dict(on, depart_pick=4), dict(on, depart_swap_classes=0), dict(on, depart_flow_scale=0.5)):
        with pytest.raises((ValueError, OSError)):
            go(**bad)


def test_depart_turn(tmp_path):     # V3 depart-turn-nofade: donors turned to the row's 300 m wind, same third of speed; off by default
    import pytest
    import torch
    from tempest.generator.train import turn_of_target, turn_wind
    assert DEFAULTS["depart_turn"] is False
    rng = np.random.default_rng(3)
    n, nt, iu, iv = 90, 4 * NH + 3, PROFILE.index("u"), PROFILE.index("v")
    dp = np.zeros((n, 4, NH), np.float32); dp[:, :3] = rng.normal(size=(n, 3, NH))
    ang, spd = rng.uniform(-np.pi, np.pi, n).astype(np.float32), rng.uniform(0, 20, n).astype(np.float32)
    np.savez(tmp_path / "b.npz", depart=dp, lat=np.full(n, 45., np.float32), month=np.full(n, 3, np.int8), turn_angle=ang, turn_speed=spd)
    k300 = list(HEIGHTS).index(300)
    tgt = rng.normal(size=(6, nt)).astype(np.float32)
    ra, rs = turn_of_target(tgt)
    u, v = (np.cumsum(tgt[:, i * NH:(i + 1) * NH], 1)[:, k300] for i in (iu, iv))
    assert np.allclose(ra, np.arctan2(v, u), atol=1e-5) and np.allclose(rs, np.hypot(u, v), atol=1e-5)
    ts = rng.uniform(.5, 2, nt)
    rs = np.linspace(1, 19, 6)
    tab = depart_tables(tmp_path / "b.npz", ["u", "v", "T"], ts, np.full(6, 45.), np.full(6, 75.), nt, row_turn=(ra, rs))
    e = np.quantile(spd.astype(float), [1 / 3, 2 / 3]); third, rt = np.searchsorted(e, spd), np.searchsorted(e, rs)
    order = np.argsort(third, kind="stable")
    assert (tab["key"] % 3 == rt).all() and tab["cnt"][tab["key"]].tolist() == [30] * 6
    for r in range(6):                                      # the row gets the donor's departure, turned by the angle between the two winds, at every level
        j = tab["start"][tab["key"][r]] + 4
        i = order[j]; assert third[i] == rt[r]
        got = turn_wind(torch.from_numpy(np.asarray(tab["bank"][j:j + 1], np.float32)), torch.tensor([ra[r]], dtype=torch.float32), torch.from_numpy(ts.astype(np.float32)), NH)[0].numpy() * ts
        z = (dp[i, iu] + 1j * dp[i, iv]) * np.exp(1j * (ra[r] - ang[i]))
        assert np.allclose(np.cumsum(got[iu * NH:(iu + 1) * NH]), z.real, atol=2e-2) and np.allclose(np.cumsum(got[iv * NH:(iv + 1) * NH]), z.imag, atol=2e-2)
        t = PROFILE.index("T"); assert np.allclose(np.cumsum(got[t * NH:(t + 1) * NH]), dp[i, t], atol=2e-2)
    with pytest.raises(ValueError, match="same settings"):
        depart_tables(tmp_path / "b.npz", ["u", "v"], ts, np.full(6, 45.), np.full(6, 75.), nt, {"u": 1.3}, row_turn=(ra, rs))
    _bank(tmp_path / "old.npz")
    with pytest.raises(ValueError, match="turn_angle"):
        depart_tables(tmp_path / "old.npz", ["u", "v"], ts, np.full(6, 45.), np.full(6, 75.), nt, row_turn=(ra, rs))
    m = 4000
    year, doy = np.repeat(np.arange(2000, 2010), m // 10), rng.uniform(0, 365, m)
    cond = np.stack([rng.uniform(30, 60, m), np.sin(2 * np.pi * doy / 365.25), np.cos(2 * np.pi * doy / 365.25), year], 1).astype(np.float32)
    target, meta = rng.normal(size=(m, nt)).astype(np.float32), dict(cond_names=["lat", "doy_sin", "doy_cos", "year"], target_names=[f"c{i}" for i in range(nt)])
    cfg = dict(width=16, depth=1, noise_dim=4, batch=256, steps=20, eval_every=10, val_years=2, depart_bank=str(tmp_path / "b.npz"))
    log = []
    ck = train(cond, target, year, {**cfg, "depart_turn": True}, device="cpu", log=log.append, meta=meta)
    assert any("depart_turn: donors turned" in s for s in log) and np.isfinite(np.asarray(ck["history"][-1], float)).all()
    with pytest.raises(ValueError, match="depart_turn"):
        train(cond, target, year, {**cfg, "depart_turn": True, "depart_flow_scale": True}, device="cpu", log=log.append, meta=meta)
