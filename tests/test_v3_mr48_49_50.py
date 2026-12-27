"""mr.48 memory from a key, mr.49 per-member sub-grid detail, mr.50 one-launch law: opt-in parts, checked on made-up numbers."""
import importlib
import os
import sys

import numpy as np
import pytest

from tempest.output import keyed_memory as KM
from tempest_arknet import subgrid as SG

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts", "global"))
LAW = dict(gain=(1.04, 1., .93), patch=(.8, .7, 1.), spread=(0., 0., .1))


@pytest.fixture(scope="module")
def M():
    r = np.random.default_rng(0); E = np.stack([[np.linalg.qr(r.normal(size=(44, 44)))[0] for _ in range(3)] for _ in range(3)])
    return dict(E=E, wt=np.ones(44), belts=np.array([0., 25., 50.]), C=np.stack([np.eye(132)] * 3), s_h=np.full((3, 3, 44), 12.), L_km=np.full((3, 3, 44), 600.), latent=np.array([24., 1000.]))


def test_memory_does_not_depend_on_call_order_or_member_count(M):
    a = KM.patterns(M, 5, "2020-03-01T06", 40., -100., 150); KM.patterns(M, 5, "2020-07-01T00", 10., 20., 30)
    b = KM.patterns(M, 5, "2020-03-01T06", 40., -100., 150); c = KM.patterns(M, 5, "2020-03-01T06", 40., -100., 40)
    assert (a == b).all() and np.array_equal(a[:40], c) and np.array_equal(a[:100], KM.patterns(M, 5, "2020-03-01T06", 40., -100., 100)) and not np.allclose(a, KM.patterns(M, 6, "2020-03-01T06", 40., -100., 150))


def test_memory_fades_with_time_and_distance(M):
    n = 400; f = lambda t, la, lo: KM.patterns(M, 5, t, la, lo, n).ravel(); r = lambda x, y: np.corrcoef(x, y)[0, 1]; a = f("2020-03-01T00", 40., -100.)
    near, day, far = r(a, f("2020-03-01T03", 40., -100.)), r(a, f("2020-03-02T00", 40., -100.)), r(a, f("2020-03-20T00", 40., -100.)); assert near > day > .1 and near > .7 and abs(far) < .03
    assert r(a, f("2020-03-01T00", 40., -99.)) > .75 > .3 > abs(r(a, f("2020-03-01T00", 40., 80.))) and abs(a.std() - 1) < .05


def test_deal_gives_back_the_same_values_in_another_order(M):
    x = np.random.default_rng(1).normal(size=(60, 3, 44)); i = KM.deal(M, x, 5, "2020-03-01T06", 40., -100.); y = np.take_along_axis(x, i, 0)
    assert (np.sort(y, 0) == np.sort(x, 0)).all() and not (y == x).all()


def test_member_detail_is_the_same_for_every_member_count():
    r = np.random.default_rng(2); z = SG.H / 1000; n = 9; u = 5 + 2 * z + r.normal(size=(n, 44)); v = r.normal(size=(n, 44)); T = np.maximum(288 - 6.5 * z, 217) + r.normal(size=(n, 44)) * .3
    a = SG.member_detail(u, v, T, 40., 3, 11, LAW); assert a.shape == (n, 2, len(SG.FINE)) and np.isfinite(a).all() and a.std() > .05
    assert np.array_equal(a[:1], SG.member_detail(u[:1], v[:1], T[:1], 40., 3, 11, LAW))
    assert np.array_equal(a[[6, 2]], SG.member_detail(u[[6, 2]], v[[6, 2]], T[[6, 2]], 40., 3, 11, LAW, members=[6, 2]))
    k = np.isin(SG.FINE, SG.H); assert k.sum() == 44 and abs(a[:, :, k]).max() < 1e-9


def test_one_launch_law_finds_persistence_and_drops_noise():
    J = importlib.import_module("v3_mr50_launch"); r = np.random.default_rng(3); n = 600; st = np.repeat(np.arange(60).astype(str), 10); D = r.normal(size=(n, 132)); keep = np.linspace(.9, 0, 132)
    _, left, w = J.ridge(D[:, :20], D * keep + .4 * r.normal(size=(n, 132)), st, D); assert abs(w - keep).max() < .1 and .39 < left.std() < .42
    W, left, w = J.ridge(D[:, :20], r.normal(size=(n, 132)), st, D); assert abs(w).max() < .2 and (D[:, :20] @ W).std() < .15 and left.std() < 1.03
