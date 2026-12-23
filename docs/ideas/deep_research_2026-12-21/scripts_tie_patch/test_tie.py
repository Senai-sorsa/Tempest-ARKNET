"""CPU tests of tie.patch (dr.37) on a COPY of tempest/generator with pregrace.patch + tie.patch applied; the repo code is never touched.
Make a folder with a copy of tempest/, apply both patches there (pregrace.patch first), then run from inside that folder:  TIE_COPY=. python -m pytest -q -s -p no:cacheprovider --rootdir=. <path of this file>"""
import os
import numpy as np
import torch
import tempest
from tempest.generator import s25_losses as L
from tempest.profiles.to_heights import HEIGHTS

assert os.path.normcase(os.path.realpath(tempest.__path__[0])).startswith(os.path.normcase(os.path.realpath(os.environ["TIE_COPY"]))), "not the patched copy"
NH, NV = len(HEIGHTS), len(L.PROFILE)
D = NH * NV
H = np.asarray(HEIGHTS)
NORM = dict(tm=torch.zeros(D), ts=torch.ones(D))
TREF = np.random.default_rng(0).normal(size=(50, D)).astype(np.float32)


def coupled(shape, rho, sgn, g):
    """Profiles with one shared factor per variable; corr(poleward v, T) = rho at every level."""
    z = torch.randn(*shape, NV, generator=g)
    iv, it = L.PROFILE.index("v"), L.PROFILE.index("T")
    sg = sgn.reshape(-1, *[1] * (len(shape) - 1))
    vp = rho * z[..., it] + (1 - rho ** 2) ** .5 * z[..., iv]
    z = torch.cat([z[..., :iv], (vp * sg).unsqueeze(-1), z[..., iv + 1:]], -1)
    return z.unsqueeze(-1).expand(*shape, NV, NH).reshape(*shape, D).clone()


def test_loss_sees_the_tie_only_with_the_hemisphere_sign():
    g = torch.Generator().manual_seed(0); B = 4096
    sgn = torch.where(torch.arange(B) % 2 == 0, 1.0, -1.0)
    y = coupled((B,), 0.6, sgn, g)
    good, bad = coupled((B, 4), 0.6, sgn, g), coupled((B, 4), 0.0, sgn, g)
    lg, lb = float(L.cross_tie_loss(good, y, sgn, NH)), float(L.cross_tie_loss(bad, y, sgn, NH))
    one = torch.ones(B)
    print("tie kept", lg, "tie missing", lb, "missing, no sign", float(L.cross_tie_loss(bad, y, one, NH)))
    assert lb > 0.05 and lg < 0.1 * lb
    assert float(L.cross_tie_loss(bad, y, one, NH)) < 0.1 * lb       # hemispheres cancel without the sign


def test_gradient_restores_the_tie():
    g = torch.Generator().manual_seed(1); B = 2048
    sgn = torch.where(torch.arange(B) % 3 == 0, -1.0, 1.0)
    y, z = coupled((B,), 0.5, sgn, g), coupled((B, 4), 0.0, sgn, g)
    a = torch.zeros((), requires_grad=True); iv, it = L.PROFILE.index("v"), L.PROFILE.index("T")
    opt = torch.optim.Adam([a], 0.05)
    for _ in range(150):
        s = z.clone(); s[..., iv * NH:(iv + 1) * NH] = z[..., iv * NH:(iv + 1) * NH] + a * sgn[:, None, None] * z[..., it * NH:(it + 1) * NH]
        loss = L.cross_tie_loss(s, y, sgn, NH); opt.zero_grad(); loss.backward(); opt.step()
    r = float(a.detach() / (1 + a.detach() ** 2) ** .5); print("learned correlation", round(r, 3), "target 0.5")
    assert abs(r - 0.5) < 0.1


def test_wiring_off_on_and_validation():
    g = torch.Generator().manual_seed(2); s, y = torch.randn(64, 4, D, generator=g), torch.randn(64, D, generator=g)
    sgn = torch.sign(torch.randn(64, generator=g)); base = dict(vario_weight=0.1, vario_fair=True); ref = {}
    f0, f1 = L.make_terms(base, TREF, NORM, "cpu", data_ref=ref), L.make_terms(dict(base, cross_tie_weight=0.3), TREF, NORM, "cpu", data_ref=ref)
    assert torch.equal(f0(None, None, s, y), f1(None, None, s, y))    # no sign set: validation is unchanged
    ref["sgn"] = sgn
    assert torch.allclose(f1(None, None, s, y) - f0(None, None, s, y), 0.3 * L.cross_tie_loss(s, y, sgn, NH), atol=1e-6)


def test_bands_hit_the_right_levels():
    x = torch.arange(D, dtype=torch.float32)[None]; a, b = L.tie_bands(x, torch.tensor([-1.0]), NH)
    for i, (p, bp, q, bq) in enumerate(L.CROSS_TIE):
        for k, (lo, hi), got in ((p, bp, a), (q, bq, b)):
            j = L.PROFILE.index(k) * NH + np.flatnonzero((H >= lo) & (H <= hi))
            assert abs(float(got[0, i]) - j.mean() * (-1 if k == "v" else 1)) < 1e-3
