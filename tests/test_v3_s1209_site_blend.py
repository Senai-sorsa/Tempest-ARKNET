"""V3 s1.209 site blend (tempest.output.site_blend): w = 0 is no change, rows without a past and levels from 1.5 km up are
untouched, member order kept, w = 1 gives the past quantiles, speed blend keeps direction, step listed in the runtime only."""
import os, sys, json
import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
from tempest.output import site_blend as SB

H = np.r_[10, 50, 100, 150, 200, 300, 500, 750, np.arange(1000, 5001, 500)].astype(float)
ZERO = {v: np.zeros(SB.NZ) for v in SB.V}


def _case(n=5, M=20, seed=1):
    rng = np.random.default_rng(seed)
    X = np.stack([rng.normal(3, 4, (n, M, len(H))), rng.normal(-1, 4, (n, M, len(H))), 285 - 6e-3 * H + rng.normal(0, 2, (n, M, len(H)))], 2)
    P = {v: np.sort(rng.normal(0, 3, (n, M, SB.NZ)), 1) + (280 if v == "T" else 0) for v in SB.V}
    P["speed"] = np.abs(P["speed"]); P = {v: q.copy() for v, q in P.items()}
    for v in SB.V:
        P[v][2] = np.nan          # case 2 has no past
    return X, P


def test_zero_weights_no_change():
    X, P = _case()
    assert np.array_equal(SB.apply(X, P, ZERO), X)


def test_no_past_and_upper_levels_untouched():
    X, P = _case(); W = {v: np.full(SB.NZ, .5) for v in SB.V}; W["speed"][6:] = 0
    out = SB.apply(X, P, W)
    assert np.array_equal(out[2], X[2]) and np.array_equal(out[..., SB.NZ:], X[..., SB.NZ:])
    assert not np.array_equal(out[0], X[0])


def test_rank_kept_and_full_weight_gives_past():
    X, P = _case(); W = dict(ZERO); W["T"] = np.ones(SB.NZ)
    out = SB.apply(X, P, W)
    r0, r1 = np.argsort(X[:, :, 2, :SB.NZ], 1), np.argsort(out[:, :, 2, :SB.NZ], 1)
    assert np.array_equal(r0[[0, 1, 3, 4]], r1[[0, 1, 3, 4]])
    assert np.allclose(np.sort(out[0, :, 2, :SB.NZ], 0), P["T"][0])
    assert np.array_equal(out[:, :, :2], X[:, :, :2])


def test_speed_blend_keeps_direction():
    X, P = _case(); W = dict(ZERO); W["speed"] = np.r_[.6, .5, .4, .4, .4, .5, 0, 0, 0]
    out = SB.apply(X, P, W)
    a0, a1 = np.arctan2(X[:, :, 1, :6], X[:, :, 0, :6]), np.arctan2(out[:, :, 1, :6], out[:, :, 0, :6])
    assert np.allclose(np.cos(a0 - a1)[[0, 1, 3, 4]], 1)
    assert np.array_equal(out[:, :, :, 6:], X[:, :, :, 6:]) and np.array_equal(out[:, :, 2], X[:, :, 2])


def test_load_and_weights_file(tmp_path):
    p = tmp_path / "w.json"; p.write_text(json.dumps({v: [.1] * SB.NZ for v in SB.V}), encoding="utf8")
    assert all(np.allclose(q, .1) for q in SB.load(str(p)).values())
    if os.path.exists(os.path.join(ROOT, SB.WEIGHTS)):
        W = SB.load(os.path.join(ROOT, SB.WEIGHTS)); assert W["u"][0] == .86 and not W["speed"][6:].any()


def test_airport_past_window_and_years(tmp_path):
    d = tmp_path / "AAA"; d.mkdir(); rows = []
    for y in (2019, 2020, 2021, 2022):
        for day in range(1, 60):
            for hh in (11, 12, 13):
                rows.append((y, f"{y}-01-{day:02d}" if day <= 31 else f"{y}-02-{day - 31:02d}", hh))
    for y in (2019, 2020, 2021, 2022):
        r = [f"AAA,{t} {hh:02d}:00,10.00,,270.00,{50 if y < 2022 else 200}.00" for yy, t, hh in rows if yy == y]
        (d / f"{y}.csv").write_text("station,valid,sknt,gust,drct,tmpf\n" + "\n".join(r) + "\n", encoding="utf8")
    P = SB.airport_past(["AAA", ""], ["2023-01-20T12:00", "2023-01-20T12:00"], 2021, 10, root=str(tmp_path))
    assert np.allclose(P["T"][0, :, 0], (50 - 32) / 1.8 + 273.15)        # 2022 (200 F) never used
    assert np.allclose(P["u"][0, :, 0], 10 * SB.KT) and np.isnan(P["T"][0, :, 1:]).all() and np.isnan(P["T"][1]).all()


def test_step_listed_in_runtime_only():
    src = open(os.path.join(ROOT, "scripts", "global", "v3_post_stack_snap.py"), encoding="utf8").read()
    assert 'elif s in ("site", "site1"):' in src and "SB.apply(" in src and "SB.WEIGHTS_V1 if s == \"site1\" else SB.WEIGHTS" in src
    ps = open(os.path.join(ROOT, "scripts", "global", "v3_post_stack.py"), encoding="utf8").read()
    assert '"site"' not in ps


def test_v1_weights_kept_variant():
    """s1.209 v1 (0x20): u v T at 750 m half of the fitted weights, 1000 m 0, all else (and speed) equal."""
    a, b = os.path.join(ROOT, SB.WEIGHTS), os.path.join(ROOT, SB.WEIGHTS_V1)
    if not (os.path.exists(a) and os.path.exists(b)):
        return
    W, W1 = SB.load(a), SB.load(b)
    for v in "uvT":
        assert np.array_equal(W1[v][:7], W[v][:7]) and abs(W1[v][7] - W[v][7] / 2) < 1e-9 and W1[v][8] == 0, v
    assert np.array_equal(W1["speed"], W["speed"])
