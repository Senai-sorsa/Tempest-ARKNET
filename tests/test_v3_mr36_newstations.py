"""mr.36 new-station check: the layer counts give the same excess as the older rule, and the three answers behave."""
import sys

import numpy as np

sys.path[:0] = [".", "scripts/global"]
import v3_mr36_newstations as N
import v3_served as S

H = np.r_[10., np.arange(500., 18001., 500.)]


def prof(n, m, seed, sd=3.):
    r = np.random.default_rng(seed); shape = (n, m, len(H)) if m else (n, len(H))
    return np.stack([r.normal(0, sd, shape).cumsum(-1), r.normal(0, sd, shape).cumsum(-1), 290 - .0065 * H + r.normal(0, 1, shape)], -2)


def test_excess_matches_the_old_rule():
    X, Y = prof(30, 5, 1), prof(30, 0, 2); f = lambda q: {v: q[..., j, :] for j, v in enumerate("uvT")}   # noqa: E731
    a, b = (tuple(q.sum(0) for q in N.counts(z, H)) for z in (X, Y))
    assert abs(N.excess(a, b) - S.ri_excess(f(X), f(Y), H)) < 1e-9


def test_draw_keeps_the_country_cap():
    land = np.array(["A"] * 50 + ["B"] * 3 + ["C"] * 9); k = N.draw(np.random.default_rng(0), land, 10, 4)
    assert len(k) == 10 and max(np.unique(land[k], return_counts=True)[1]) <= 4


def test_verdict():
    n = 60; st = np.repeat([f"S{i:02d}" for i in range(12)], 5); belt = np.repeat([0, 1, 2], 20); den = np.full((n, 5), 1000.)
    q = lambda share: (np.full((n, 5, 2), 1000. * share), den); cells = [np.ones((5, 2), bool)] * 3   # noqa: E731
    o, p, one, two = N.verdict(dict(raw=q(.05), fix=q(.011), obs=q(.01)), st, belt, [1.5] * 3, cells, 50)
    assert one and two and len(o) == 3 and p[1] < 2 < p[0]
    assert not N.verdict(dict(raw=q(.05), fix=q(.04), obs=q(.01)), st, belt, [99.] * 3, cells, 50)[2]
