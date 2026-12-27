"""mr.02: the diagnostic card's formulas on small arrays, and that it can never cost a verdict."""
import json, os, sys
import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import v3_shadow_card as SC

H = np.arange(0., 18001., 250.)


def test_richardson_number():
    n = len(H); T = np.full(n, 280.); u = .01 * H                   # isothermal, shear .01 /s: Ri = g/T * .0098 / 1e-4
    assert np.allclose(SC.richardson(u, 0 * u, T, H), SC.G0 / 280 * .0098 / 1e-4)
    assert (SC.richardson(u, 0 * u, 300 - .0099 * H, H) == 0).all()  # steeper than dry adiabatic


def test_crps_against_the_double_sum():
    g = np.random.default_rng(0); x = g.normal(size=(6, 9)); o = g.normal(size=6)
    pair = np.abs(x[:, :, None] - x[:, None]).sum((1, 2))
    fair, plain = (np.abs(x - o[:, None]).mean(1) - pair / (2 * d) for d in (9 * 8, 81))
    r = np.asarray(SC.crps(x, o))
    assert np.allclose(np.nanmean(r), fair.mean()) or np.allclose(np.nanmean(r), plain.mean())


def test_turning_sign_follows_the_hemisphere():
    g = np.random.default_rng(0); n, M = 60, 40; sh = np.arange(n) % 2 == 1; s = np.where(sh, -1., 1.)
    def wind(*sz):
        a, p = g.normal(size=(*sz, 1)), g.uniform(0, 6.28, (*sz, 1)); sg = s.reshape(-1, *[1] * len(sz)); th = p + sg * H / 4000
        return dict(u=(2 + np.abs(a)) * np.cos(th), v=(2 + np.abs(a)) * np.sin(th))
    r = SC.turning(wind(n, M), wind(n), sh, H)
    assert all(b["NH"][k] > .1 and b["SH"][k] < -.1 for b in r.values() for k in "mo")


def test_pair_and_round():
    assert SC.pair(2, 4) == dict(m=2., o=4., r=.5) and SC.pair(1, 0)["r"] is None
    assert SC._round({"a": np.float32(1 / 3), "b": [np.nan, np.int64(2)], "c": np.bool_(True)}) == {"a": .33333, "b": [None, 2], "c": True}


def test_cards_are_cached_and_never_overwritten(tmp_path, monkeypatch):
    monkeypatch.setattr(SC, "OUT", str(tmp_path))
    d, p = SC.cached("arm", "aa"); assert d is None
    SC.save(p, dict(digest="aa", x=1.)); assert SC.cached("arm", "aa")[0]["x"] == 1.
    d, p2 = SC.cached("arm", "bb"); assert d is None and p2 != p and p2.endswith("_r2.json")
    with pytest.raises(FileExistsError):
        SC.save(p, dict(digest="bb"))
    assert json.load(open(p))["digest"] == "aa"


def test_landing_error_is_the_drift_error():
    g = np.random.default_rng(0); y = {v: g.normal(size=(5, len(H))) for v in "uv"}; x = {v: np.repeat(y[v][:, None], 50, 1) for v in "uv"}
    r = SC.landing({v: x[v] + 1e-9 * g.normal(size=x[v].shape) for v in "uv"}, y, H)
    assert all(abs(q["energy_m"]) < 1e-3 for q in r.values() if isinstance(q, dict) and "energy_m" in q)


def test_the_hook_cannot_change_a_verdict():
    """in v3_e_score.py the card comes after the record is closed, inside its own try, and prints no line the queue reads as a verdict"""
    s = open(os.path.join(ROOT, "scripts", "global", "v3_e_score.py"), encoding="utf-8").read()
    i = s.index("import v3_shadow_card"); assert i > s.index("print(f\"DONE ") and i > s.index("RE.paper_log(title")
    assert s[:i].rstrip().endswith("(seconds each, cached)") and "E_SHADOW" in s[i - 300:i] and "except Exception" in s[i:]
    for f in ("v3_shadow_card.py", "v3_verdicts.py"):
        assert not any(k in open(os.path.join(ROOT, "scripts", "global", f), encoding="utf-8").read() for k in ('print(f"DONE', 'print("DONE', 'print(f"RESULT', 'print("RESULT'))


def column(n=6, m=20, seed=1):
    H = np.array([10, 50, 100, 150, 200, 300, 500, 750, *range(1000, 1501, 250), *range(2000, 18001, 500)], float); g = np.random.default_rng(seed); s = np.interp(H, [0, 1000, 12000, 18000], [3, 8, 30, 15])
    x = dict(u=s + g.normal(0, 3, (n, m, 1)), v=g.normal(0, 3, (n, m, 1)) + 0 * H, T=np.maximum(288 - .0065 * H, 217.) + g.normal(0, 2, (n, m, 1)))
    return H, x, {k: q[:, 0] for k, q in x.items()}


def test_flight_landing_is_the_tools_density_descent():
    """s1.219: the card's fast drift against rocketry.landing_dispersion on the same columns"""
    import pandas as pd
    from tempest_arknet import api, rocketry as rk
    H, x, _ = column(1, 8); q = {k: a[0] for k, a in x.items()}; n = 8; rho = np.exp(np.concatenate([np.zeros((n, 1)), -np.cumsum(SC.G0 / SC.RD * np.diff(H) * .5 * (1 / q["T"][:, 1:] + 1 / q["T"][:, :-1]), 1)], 1)) * q["T"][:, :1] / q["T"]
    r = pd.DataFrame(dict(run=np.repeat(np.arange(n), len(H)), alt_m=np.tile(H, n), u=q["u"].ravel(), v=q["v"].ravel(), temp=q["T"].ravel(), rho=rho.ravel()))
    mc = api.MonteCarlo(api.LaunchSite("x", 0., 0., 0.), pd.Timestamp("2020-01-01", tz="UTC"), pd.DataFrame(dict(alt_m=H)), {}, r)
    for top in (3000, 10000, 17500):
        want = rk.landing_dispersion(mc, top, 300, 20., 6., descent="density")[0][["east_m", "north_m"]].to_numpy(); got = SC.fall_drift(q["u"], q["v"], q["T"], H, top)
        assert np.abs(got - want).max() < .01 * np.linalg.norm(want, axis=1).mean()


def test_flight_block_has_landing_rail_shear_and_max_q():
    H, x, y = column(); r = SC.flight(x, y, H); a = SC.flat(r)
    assert {"landing|10 km|energy_m", "landing|10 km|drift_m|m", "landing|10 km|spread_m", "landing|10 km|error_over_spread", "rail_0_30m|wind_crps", "rail_0_30m|wind_mean|o", "peak_shear|0-3 km|crps_per_s", "max_q|q_alpha_0.5-3km|mean|m"} <= set(a)
    assert all(np.isfinite(v) for v in a.values()) and r["n"] == 6
    w = {k: v.copy() for k, v in x.items()}; w["u"][..., :2] += 4; b = SC.flight(w, y, H)                                       # a worse launch-rail wind shows, the Max-Q load does not move
    assert b["rail_0_30m"]["wind_crps"] > 2 * r["rail_0_30m"]["wind_crps"] and b["max_q"]["q_alpha_0.5-3km"] == r["max_q"]["q_alpha_0.5-3km"]
    y["u"][0, 5] = np.nan; assert SC.flight(x, y, H)["n"] == 5
