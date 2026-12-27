"""dr.40 layer-stability read: known profiles give known shares; a gap in the balloon takes the layer out for the net too."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts", "global"))
import v3_layerstab_read as L  # noqa: E402

H = np.arange(0.0, 13000.0, 500.0)


def prof(lapse, shear):
    return dict(u=shear * H, v=0 * H, T=300 - lapse * H / 1000)


def test_known_layers():
    for lapse, shear, ri, steep in ((6.5, .002, 0, 0), (6.5, .05, 1, 0), (10.5, .0, 1, 1), (-5.0, .01, 0, 0)):
        p = prof(lapse, shear); r, s = L.layers(p["u"], p["v"], p["T"], H)
        assert (r == ri).all() and (s == steep).all()


def test_gap_and_shares():
    calm, bad = prof(6.5, .002), prof(10.5, 0.0); y = {k: calm[k][None].copy() for k in "uvT"}; y["T"][0, (H > 2900) & (H < 6100)] = np.nan
    x = {k: np.stack([calm[k], bad[k]])[None] for k in "uvT"}; o = L.case_means(x, y, H)
    assert np.isnan(o[0, 1]).all()
    assert np.allclose(o[0, [0, 2]][..., 0], .5) and np.allclose(o[0, [0, 2]][..., 1], 0)


def test_guards_see_a_too_smooth_and_a_too_narrow_net():
    rng = np.random.default_rng(0); n, m = 1500, 40; z = lambda *k: np.cumsum(rng.normal(size=(*k, len(H))), -1)
    y = {k: z(n) for k in "uvT"}; x = {k: z(n, m) for k in "uvT"}; g = L.guards(x, y, H)
    assert abs(g["shear u 3-6 km"] - 1) < .1 and abs(g["outside T 3-6 km"] - .1) < .06
    s = L.guards({k: .5 * q for k, q in x.items()}, y, H)
    assert abs(s["shear v 6-12 km"] - .5) < .06 and s["outside u 6-12 km"] > .3
    assert "outside T 0-1 km" in g and "shear u 0-1 km" not in g and not L.guards_missed(g, g) and "shear v 6-12 km" in L.guards_missed(g, s)
    t = L.guards({**x, "T": .5 * x["T"]}, y, H)      # only T too narrow: the winds are not blamed
    assert {k.split()[1] for k in L.guards_missed(g, t)} == {"T"} and "outside T 0-1 km" in L.guards_missed(g, t)


def test_swap_sees_a_pairing_and_only_a_pairing():
    st = np.repeat(np.array(["a", "b", "c"]), 200); mo = np.tile(np.array([1, 7]), 300); d = L.donors(st, mo)
    assert (st[d] == st).all() and (mo[d] == mo).all() and (d != np.arange(600)).all() and L.donors(np.array(["a", "b"]), np.array([1, 1])).tolist() == [-1, -1]
    rng = np.random.default_rng(0); n, m = 600, 8

    def make(k, paired):      # stable cases carry the strong shear when paired; else shear and stability are independent
        s = rng.random(k) < .5; w = s if paired else rng.random(k) < .5
        return dict(u=np.where(w, .02, .004)[..., None] * H, v=np.zeros((*k, 1)) * H, T=300 - np.where(s, 3.0, 9.0)[..., None] * H / 1000)
    y = make((n,), True); o = np.nanmean(L.swap_means(make((n, m), False), y, H, d), 0)
    assert (o[:, 0, 1] == 0).all() and (o[:, 1, 1] > .15).all()                    # balloons: none with the own shear, many with another's
    assert (np.abs(o[:, 1, 0] / o[:, 0, 0] - 1) < .15).all()                       # a net without the link does not move


def test_calm_tie_reads_the_link_in_net_and_balloon():
    rng = np.random.default_rng(0); n, m = 1200, 12; i = np.arange(n) % 30

    def make(k, rho):      # calm air (weak 10 m wind) goes with a strong inversion
        a = rng.normal(size=k); b = rho * a + np.sqrt(1 - rho ** 2) * rng.normal(size=k); T = np.zeros((*k, len(H))); T[..., 2] = 5 + b
        return dict(u=(20 + a)[..., None] * np.ones(len(H)), v=np.zeros((*k, len(H))), T=T)
    y = make((n,), -.6); y["T"][:5, 0] = np.nan; cor = lambda q: (lambda t: t[2] / np.sqrt(t[0] * t[1]))(q.sum(1))
    net, bal = L.calm_tie(make((n, m), 0.0), y, H, i, 30); tied, _ = L.calm_tie(make((n, m), -.6), y, H, i, 30)
    assert abs(cor(net)) < .05 and abs(cor(bal) + .6) < .08 and abs(cor(tied) + .6) < .05
