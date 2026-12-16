"""RA77 opt-in observation head: no effect at init or without obs, a frozen trunk loads, obs_draw masks / ages are right,
the head learns to use an observation, and the Sampler normalises raw obs per member."""
import numpy as np
import torch

from tempest.generator.model import Generator
from tempest.generator.sample import Sampler
from tempest.generator.train import obs_draw

NV, NH = 2, 4
N = NV * NH


def _pair():
    torch.manual_seed(0)
    a = Generator(6, N + 2, noise_dim=8, width=32, depth=2)
    torch.manual_seed(0)
    b = Generator(6, N + 2, noise_dim=8, width=32, depth=2, obs_head=dict(n=N))
    b.load_state_dict(a.state_dict(), strict=False)   # the trunk's weights load; only obs_net is new
    return a, b


def test_no_effect_at_init_or_without_obs():
    a, b = _pair()
    assert {k for k in b.state_dict() if k not in a.state_dict()} == {k for k in b.state_dict() if k.startswith("obs_net")}
    x, eps = torch.randn(5, 6), torch.randn(15, 8)
    ob = torch.cat([torch.randn(5, N), torch.ones(5, N), torch.zeros(5, 1)], 1)
    assert torch.allclose(a(x, m=3, eps=eps), b(x, m=3, eps=eps, obs=ob), atol=1e-6)
    torch.nn.init.normal_(b.obs_net[-1].weight)
    assert torch.allclose(a(x, m=3, eps=eps), b(x, m=3, eps=eps), atol=1e-6)        # obs None = unconditioned
    d = b(x, m=3, eps=eps, obs=ob) - a(x, m=3, eps=eps)
    assert float(d[..., N:].abs().max()) == 0.0 and float(d[..., :N].abs().max()) > 1e-4   # only the first n columns move


def test_obs_draw_patterns():
    torch.manual_seed(1)
    h, prof = [10.0, 200.0, 400.0, 1000.0], ["u", "T"]
    t, ts = torch.randn(64, N + 3), torch.ones(N)
    for k, lev in enumerate([-1, 0, 2, 3]):
        p = [0.0] * 4
        p[k] = 1.0
        o = obs_draw(t, ts, p, heights=h, profile=prof)
        assert o.shape == (64, 2 * N + 1)
        msk = o[:, N:2 * N].reshape(64, NV, NH)
        assert torch.equal(msk, (torch.arange(NH) <= lev).float().expand(64, NV, NH))
        assert float(o[:, :N][o[:, N:2 * N] == 0].abs().sum()) == 0.0   # unobserved values are 0
        age = o[:, -1]
        assert (age == 0).all() if k < 3 else ((age >= 0) & (age < 1)).all() and age.std() > 0.1
    o = obs_draw(t, ts, [0, 1.0, 0, 0], heights=h, profile=prof)
    err = (o[:, 0] - t[:, 0]).std()
    assert 0.3 < float(err) < 0.7   # u pad error sd 0.5 at ts 1


def test_head_learns_to_use_the_observation():
    torch.manual_seed(2)
    _, b = _pair()
    for p_ in b.parameters():
        p_.requires_grad_(False)
    for p_ in b.obs_net.parameters():
        p_.requires_grad_(True)
    opt = torch.optim.Adam(b.obs_net.parameters(), 3e-3)
    x = torch.randn(256, 6)
    y = torch.randn(256, N)   # truth unrelated to the inputs: only the observation can tell it
    ob = torch.cat([y, torch.ones(256, N), torch.zeros(256, 1)], 1)

    def err():
        return float(((b(x, m=2, obs=ob)[..., :N] - y[:, None]) ** 2).mean())
    e0 = err()
    for _ in range(300):
        opt.zero_grad()
        ((b(x, m=2, obs=ob)[..., :N] - y[:, None]) ** 2).mean().backward()
        opt.step()
    assert err() < 0.3 * e0


def test_sampler_obs_norm():
    class Fake:
        obs, device = None, "cpu"
    f, m = Fake(), type("M", (), {"obs_head": {"n": 3}})()
    n = dict(tm=torch.tensor([1.0, 2.0, 3.0, 9.0]), ts=torch.tensor([2.0, 2.0, 2.0, 9.0]))
    f.obs = (np.array([[3.0, np.nan, 7.0]]), np.array([[1.0, 0.0, 1.0]]), np.array([0.5]))
    o = Sampler._obs_norm(f, m, n, 4)
    assert o.shape == (4, 7) and torch.allclose(o[0], torch.tensor([1.0, 0.0, 2.0, 1.0, 0.0, 1.0, 0.5]))


def test_obs_file_case_real_pad_rows():
    """RA77r: a paired real-observation row becomes a level-0-only obs; an unpaired case gives None."""
    import os, sys
    import pandas as pd
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts", "global"))
    import rebuild_bench as RB
    H = np.array([10.0, 50.0, 100.0])
    t = pd.DataFrame(dict(case=["a"], u=[1.5], v=[np.nan], T=[280.0])).set_index("case")
    o, age = RB.obs_file_case(t, "a", H)
    assert age == 0.0 and o["u"][0] == 1.5 and np.isnan(o["v"]).all() and o["T"][0] == 280.0 and np.isnan(o["u"][1:]).all()
    assert RB.obs_file_case(t, "b", H) is None


def test_ra77g_sigma_obs_draw_and_head():
    """RA77g opt-in: sigma_range=None is the RA77 draw bit-for-bit; a range scales the error and appends log(s); a sigma head
    is a no-op at init, takes the extra column, and the Sampler defaults the multiplier to 1 (log 0)."""
    h, prof = [10.0, 200.0, 400.0, 1000.0], ["u", "T"]
    t, ts = torch.randn(4000, N + 3), torch.ones(N)
    torch.manual_seed(3); o0 = obs_draw(t, ts, [0, 1.0, 0, 0], heights=h, profile=prof)
    torch.manual_seed(3); o1 = obs_draw(t, ts, [0, 1.0, 0, 0], heights=h, profile=prof, sigma_range=None)
    assert torch.equal(o0, o1)
    o = obs_draw(t, ts, [0, 1.0, 0, 0], heights=h, profile=prof, sigma_range=[2.0, 8.0])
    assert o.shape == (4000, 2 * N + 2)
    ls = o[:, -1]
    assert float(ls.min()) >= np.log(2.0) - 1e-6 and float(ls.max()) <= np.log(8.0) + 1e-6
    z = (o[:, 0] - t[:, 0]) / (0.5 * ls.exp())   # u pad error / (nominal sd x s) ~ N(0, 1)
    assert 0.9 < float(z.std()) < 1.1
    torch.manual_seed(0)
    a = Generator(6, N + 2, noise_dim=8, width=32, depth=2)
    b = Generator(6, N + 2, noise_dim=8, width=32, depth=2, obs_head=dict(n=N, sigma=True))
    b.load_state_dict(a.state_dict(), strict=False)
    assert b.obs_net[0].in_features == 3 * N + 2
    x, eps = torch.randn(5, 6), torch.randn(15, 8)
    ob = torch.cat([torch.randn(5, N), torch.ones(5, N), torch.zeros(5, 1), torch.full((5, 1), 1.4)], 1)
    assert torch.allclose(a(x, m=3, eps=eps), b(x, m=3, eps=eps, obs=ob), atol=1e-6)
    torch.nn.init.normal_(b.obs_net[-1].weight)
    hi = b(x, m=3, eps=eps, obs=ob)
    ob[:, -1] = 0.0
    assert float((hi - b(x, m=3, eps=eps, obs=ob)).abs().max()) > 1e-5   # the multiplier reaches the head
    smp = Sampler.__new__(Sampler)
    smp.device = "cpu"
    nrm = dict(tm=torch.zeros(N + 2), ts=torch.ones(N + 2))
    smp.obs = (np.zeros((1, N)), np.ones((1, N)), np.zeros(1))
    assert float(smp._obs_norm(b, nrm, 3)[:, -1].abs().max()) == 0.0 and smp._obs_norm(b, nrm, 3).shape == (3, 2 * N + 2)
    smp.obs = smp.obs + (np.array([4.0]),)
    assert np.allclose(smp._obs_norm(b, nrm, 3)[:, -1].numpy(), np.log(4.0))


def test_ra77h_per_variable_sigma():
    """RA77h opt-in: per_var draws one multiplier per profile variable (errors scale per variable block, all log s appended);
    the head takes NV sigma columns, and the Sampler broadcasts a single multiplier or takes one per variable."""
    h, prof = [10.0, 200.0, 400.0, 1000.0], ["u", "T"]
    t, ts = torch.randn(4000, N + 3), torch.ones(N)
    o = obs_draw(t, ts, [0, 1.0, 0, 0], heights=h, profile=prof, sigma_range=[1.0, 8.0], per_var=True)
    assert o.shape == (4000, 2 * N + 1 + NV)
    ls = o[:, -NV:]
    assert float(torch.corrcoef(ls.T)[0, 1].abs()) < 0.1   # independent per variable
    zu = (o[:, 0] - t[:, 0]) / (0.5 * ls[:, 0].exp())
    zt = (o[:, NH] - t[:, NH]) / (0.3 * ls[:, 1].exp())   # T pad error uses T's own multiplier
    assert 0.9 < float(zu.std()) < 1.1 and 0.9 < float(zt.std()) < 1.1
    torch.manual_seed(0)
    a = Generator(6, N + 2, noise_dim=8, width=32, depth=2)
    b = Generator(6, N + 2, noise_dim=8, width=32, depth=2, obs_head=dict(n=N, sigma=NV))
    b.load_state_dict(a.state_dict(), strict=False)
    assert b.obs_net[0].in_features == 3 * N + 1 + NV
    x, eps = torch.randn(5, 6), torch.randn(15, 8)
    ob = torch.cat([torch.randn(5, N), torch.ones(5, N), torch.zeros(5, 1), torch.full((5, NV), 0.7)], 1)
    assert torch.allclose(a(x, m=3, eps=eps), b(x, m=3, eps=eps, obs=ob), atol=1e-6)
    torch.nn.init.normal_(b.obs_net[-1].weight)
    hi = b(x, m=3, eps=eps, obs=ob)
    ob[:, -1] = 0.0
    assert float((hi - b(x, m=3, eps=eps, obs=ob)).abs().max()) > 1e-5   # the last variable's multiplier reaches the head
    smp = Sampler.__new__(Sampler)
    smp.device = "cpu"
    nrm = dict(tm=torch.zeros(N + 2), ts=torch.ones(N + 2))
    smp.obs = (np.zeros((1, N)), np.ones((1, N)), np.zeros(1))
    assert smp._obs_norm(b, nrm, 3).shape == (3, 2 * N + 1 + NV) and float(smp._obs_norm(b, nrm, 3)[:, -NV:].abs().max()) == 0.0
    smp.obs = smp.obs + (np.array([2.0]),)
    assert np.allclose(smp._obs_norm(b, nrm, 3)[:, -NV:].numpy(), np.log(2.0))
    smp.obs = smp.obs[:3] + (np.array([2.0, 8.0]),)
    assert np.allclose(smp._obs_norm(b, nrm, 3)[:, -NV:].numpy(), np.log([2.0, 8.0])[None].repeat(3, 0))


def test_ra77i_nominal_share():
    """RA77i opt-in: nominal_p=0 is the RA77g/h draw bit-for-bit; nominal_p > 0 puts about that share of rows at log s = 0 (all variables)."""
    h, prof = [10.0, 200.0, 400.0, 1000.0], ["u", "T"]
    t, ts = torch.randn(4000, N + 3), torch.ones(N)
    for pv in (False, True):
        torch.manual_seed(5); o0 = obs_draw(t, ts, [0, 1.0, 0, 0], heights=h, profile=prof, sigma_range=[1.0, 10.0], per_var=pv)
        torch.manual_seed(5); o1 = obs_draw(t, ts, [0, 1.0, 0, 0], heights=h, profile=prof, sigma_range=[1.0, 10.0], per_var=pv, nominal_p=0.0)
        assert torch.equal(o0, o1)
        o = obs_draw(t, ts, [0, 1.0, 0, 0], heights=h, profile=prof, sigma_range=[2.0, 8.0], per_var=pv, nominal_p=0.5)
        ls = o[:, -(len(prof) if pv else 1):]
        nom = (ls == 0).all(1)
        assert 0.45 < float(nom.float().mean()) < 0.55 and float(ls[~nom].min()) >= np.log(2.0) - 1e-6
        assert ((ls == 0).any(1) == nom).all()     # nominal rows are nominal for every variable
