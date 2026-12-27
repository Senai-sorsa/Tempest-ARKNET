"""mr.49 / iss.55: member_theta, the opt-in per-member T' in potential temperature."""
import numpy as np

from tempest_arknet import subgrid as sg

K = int((sg.FINE < sg.T_TOP).sum())


def _case(n=6):
    rng = np.random.default_rng(3); T = np.stack([290.0 - g * sg.FINE for g in (.0065, .0095, .0098, .0105, .002, .0065)[:n]])
    u, v = (np.cumsum(rng.standard_normal((n, len(sg.FINE))), 1) * .1 for _ in range(2))
    return u, v, sg.line(T[:, sg.NODE])


def test_zero_at_model_heights_and_above_10_km():
    t = sg.member_theta(*_case(), 0)
    assert np.isfinite(t).all() and np.abs(t[:, sg.NODE]).max() < 1e-9 and not t[:, K:].any() and np.abs(t[:, :K]).max() > .05


def test_member_does_not_depend_on_the_others():
    u, v, T = _case(); a = sg.member_theta(u, v, T, 5)
    np.testing.assert_array_equal(a[:3], sg.member_theta(u[:3], v[:3], T[:3], 5))
    np.testing.assert_array_equal(a[4:5], sg.member_theta(u[4:5], v[4:5], T[4:5], 5, [4]))
    assert np.abs(a - sg.member_theta(u, v, T, 6)).max() > .05


def test_layer_part_never_passes_the_adiabat():
    u, v, T = _case(); law = dict(sg.T_THETA, e=(0., 0.)); t = sg.member_theta(u, v, T, 1, law=law); g = np.diff(T + t, axis=1)[:, :K] / 10.0
    dry = np.diff(T, axis=1)[:, :K] / 10.0 >= -sg.GAMMA_D - 1e-9
    assert (g[dry] >= -sg.GAMMA_D - 1e-9).all()
    assert np.abs(t[3]).max() < 1e-9      # a layer already past the adiabat gets no layer part


def test_default_law_is_the_sheet(monkeypatch):
    n = 4; H = sg.H; zq = np.tile(np.arange(10.0, 12000.0, 50.0), (n, 1)); T = np.tile(290.0 - .0065 * H, (n, 1)); rng = np.random.default_rng(0)
    st = dict(u=np.cumsum(rng.standard_normal((n, len(H))), 1), v=np.cumsum(rng.standard_normal((n, len(H))), 1), T=T, lat=np.full(n, 45.0), month=np.full(n, 7))
    seen = []; monkeypatch.setattr(sg, "_put_t", lambda cols, z, tp, hydrostatic=None: seen.append(tp) or cols)
    cols = dict(u=np.zeros_like(zq), v=np.zeros_like(zq), T=np.zeros_like(zq))
    for law in (None, "sheet", "theta"):
        sg.add_members(cols, zq, st, 2, temp=True, t_law=law)
    np.testing.assert_array_equal(seen[0], seen[1])
    d = sg.member_detail(st["u"], st["v"], T, st["lat"], st["month"], 2, sg.MR49_LAW); w = [sg.line(st[k]) + d[:, i] for i, k in enumerate(("u", "v"))]
    np.testing.assert_array_equal(seen[1], sg.member_tprime(*w, sg.line(T), 2)); np.testing.assert_array_equal(seen[2], sg.member_theta(*w, sg.line(T), 2))
