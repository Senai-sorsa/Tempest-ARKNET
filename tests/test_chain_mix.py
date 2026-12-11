"""GX16: opt-in CHAIN_MIX kernel (OU + Matern-3/2) keeps unit variance and the target lag correlation; default stays None."""
import numpy as np

from tempest.output import global_atmosphere as ga


def test_default_off():
    assert ga.CHAIN_MIX is None


def test_mix_step_corr():
    w, tau, ell, n = 0.4, 30.0, 31.0, 200000
    rng = np.random.default_rng(0)
    e0 = rng.standard_normal(n).astype(np.float32)
    for dt in (1.0, 3.0, 12.0):
        chain = {"eps": e0}
        e1 = ga.chain_mix_step(chain, dt, rng.standard_normal(n), rng, (w, tau, ell))
        e2 = ga.chain_mix_step(chain, dt, rng.standard_normal(n), rng, (w, tau, ell))
        lam = np.sqrt(3) / ell
        r = lambda L: w * np.exp(-L / tau) + (1 - w) * (1 + lam * L) * np.exp(-lam * L)
        assert abs(e2.var() - 1) < 0.02
        assert abs(np.corrcoef(e1, e2)[0, 1] - r(dt)) < 0.01
        assert abs(np.corrcoef(e0, e2)[0, 1] - r(2 * dt)) < 0.02  # x' state carried, so 2-step lag must match too
