"""Applies observe_profile.patch to a fresh COPY in a temp folder and tests it. Run from the repo root:
.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider docs/ideas/deep_research_2026-12-21/scripts_observe_profile/test_observe_profile.py"""
import importlib.util, os, shutil, subprocess, sys, types
import numpy as np, pandas as pd, pytest
R = os.path.abspath("."); S = os.path.join(R, "docs/ideas/deep_research_2026-12-21/scripts_observe_profile"); P = "tempest/output/stack_atmosphere.py"
if R not in sys.path: sys.path.insert(0, R)


def load(path, name):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


@pytest.fixture(scope="module")
def mods(tmp_path_factory):
    d = tmp_path_factory.mktemp("copy"); o = d / "tempest" / "output"; o.mkdir(parents=True)
    for f in (P, "tempest/output/ra28_theta.json"): shutil.copy(os.path.join(R, f), o)
    shutil.copy(os.path.join(S, "observe_profile.npz"), o)
    before = open(P, "rb").read()
    r = subprocess.run(["git", "apply", "--verbose", os.path.join(S, "observe_profile.patch")], cwd=d, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert (o / "stack_atmosphere.py").read_bytes() != before and open(P, "rb").read() == before      # copy changed, repo file not
    return load(P, "sa_old"), load(str(o / "stack_atmosphere.py"), "sa_new")


H = None
def members(SA, n=2, M=64, seed=3):
    r = np.random.default_rng(seed); H = np.asarray(SA.HEIGHTS, float); base = {"u": 5 + .001 * H, "v": -2 + .0002 * H, "T": np.maximum(290 - .0065 * H, 210)}
    return H, {v: base[v] + 4 * r.normal(size=(n, M, 1)) + r.normal(0, .8, (n, M, len(H))).cumsum(-1) for v in SA.VARS}


CASES = pd.DataFrame(dict(lat=[40., -20.], lon=[10., 150.], time_utc=["2021-06-02 12:00", "2021-06-02 12:00"], elev=[100., 5.]))
def snd(X, H, i=0, d=6., t="2021-06-02 00:00", lat=None, lon=None, **k):
    s = {v: X[v][i].mean(0) + d for v in "uvT"}; return dict(heights_m=H, **s, time_utc=t, lat=CASES.lat[i] if lat is None else lat, lon=CASES.lon[i] if lon is None else lon, **k)
same = lambda A, B, i=slice(None): all(np.array_equal(A[v][i], B[v][i]) for v in "uvT")
def ref(X, i=0): x = np.concatenate([X[v][i] for v in "uvT"], 1); return dict(mean=x.mean(0), sd=x.std(0, ddof=1))


def fake_stack(SA):
    """profiles() with a fake generator: everything after the net is the real code."""
    nh = len(SA.HEIGHTS); a = SA.StackAtmosphere.__new__(SA.StackAtmosphere); a.M, a.w, a.pt, a.k = 32, .9, "", {v: np.full(nh, .9) for v in "uv"}
    a.cfg = dict(heights_m=list(SA.HEIGHTS), ix_fill0=True, n_draw=32, min_launches=10); a.col = {v: list(range(k * nh, (k + 1) * nh)) for k, v in enumerate("uvT")}
    def sample(lat, lon, t, n, seed, elevation):
        _, X = members(SA, 1, n, seed + 50); return np.concatenate([X[v][0] for v in "uvT"], 1), {"aoa": "inside", "aoa_r": 0.}
    a.ga = types.SimpleNamespace(sample=sample); return a


def test_default_off_bit_identical(mods, monkeypatch):
    old, new = mods; monkeypatch.setitem(sys.modules, "rebuild_bench", types.SimpleNamespace(pt_raw=lambda *a: (None, lambda i, r: None)))
    nh = len(old.HEIGHTS); r = np.random.default_rng(0); C = {v: r.normal(0, 5, (2, 32, nh)) for v in "uvT"}; pad = {v: np.array([1., np.nan]) + (280 if v == "T" else 0) for v in "uvT"}
    for kw in ({}, dict(turning=False), dict(observe=pad)):
        A, B = fake_stack(old).profiles(CASES, clim=C, **kw), fake_stack(new).profiles(CASES, clim=C, **kw)
        assert all(A[j][v].tobytes() == B[j][v].tobytes() for j in (0, 1) for v in "uvT")
    B = fake_stack(new).profiles(CASES, clim=C, observe_profile=[None, []])
    assert same(fake_stack(old).profiles(CASES, clim=C)[0], B[0])
    H, X = members(new); D = fake_stack(new).profiles(CASES, clim=C, observe_profile=[snd(X, H), None])
    assert not same(D[0], B[0], 0) and same(D[0], B[0], 1) and same(D[1], B[1])                       # only case 0; raw untouched


def test_moves_toward_and_narrows(mods):
    SA = mods[1]; H, X = members(SA); X0 = {v: X[v].copy() for v in X}; o = SA.update_on_soundings(X, [snd(X, H), None], CASES, H)
    assert same(X, X0) and same(o, X, 1)
    for v in "uvT":
        mv = (o[v][0].mean(0) - X[v][0].mean(0)) / 6; assert (mv > 0).all(), v                       # a uniform offset pulls every level its way;
        assert mv.max() < 1.5 and (o[v][0].std(0) <= X[v][0].std(0) + 1e-9).all() and np.isfinite(o[v]).all()   # single levels may overshoot: K couples u, v, T and heights
    fall = {v: [] for v in "uvT"}                                                                     # soundings with weather-like shape: single members
    for j in range(40):
        s = dict(snd(X, H), **{v: X[v][0, j] for v in "uvT"}); q = SA.update_on_soundings(X, [s, None], CASES, H)
        for v in "uvT": g = X[v][0].std(0); fall[v].append((np.abs(q[v][0].mean(0) - s[v]) / g).mean() / (np.abs(X[v][0].mean(0) - s[v]) / g).mean())
    assert all(np.mean(f) < .95 for f in fall.values()), {v: np.mean(f) for v, f in fall.items()}; print("distance to the sounding, after / before:", {v: round(float(np.mean(f)), 2) for v, f in fall.items()})
    f = lambda t: np.mean([(SA.update_on_soundings(X, [snd(X, H, t=t), None], CASES, H)[v][0].mean(0) - X[v][0].mean(0)).mean() for v in "uvT"])
    a = [f(t) for t in ("2021-06-02 12:00", "2021-06-02 00:00", "2021-06-01 12:00", "2021-05-31 12:00")]; assert a == sorted(a, reverse=True) and a[-1] > 0      # older = weaker


def test_far_old_late(mods):
    SA = mods[1]; H, X = members(SA); up = lambda *s: SA.update_on_soundings(X, [list(s), None], CASES, H)
    assert same(up(snd(X, H, lat=10.)), X) and same(up(snd(X, H, t="2021-05-30 11:00")), X)
    with pytest.raises(ValueError, match="later than"): up(snd(X, H, t="2021-06-02 13:00"))
    with pytest.raises(ValueError, match="needs mean and sd"): up(snd(X, H, lat=43.))
    g = lambda lat: np.abs(up(snd(X, H, lat=lat, **ref(X)))["T"][0].mean(0) - X["T"][0].mean(0)).mean()
    assert g(42.) > g(45.) > g(50.) > 0


def test_missing_levels_and_several(mods):
    SA = mods[1]; H, X = members(SA); s = snd(X, H); low = dict(s, **{v: np.where(H <= 5000, s[v], np.nan) for v in "uvT"}); allnan = dict(s, **{v: np.full(len(H), np.nan) for v in "uvT"})
    up = lambda *q: SA.update_on_soundings(X, [list(q), None], CASES, H)
    assert same(up(allnan), X); a, b = up(low), up(s); assert np.isfinite(a["T"]).all()
    d = lambda o, k: np.abs(o["T"][0].mean(0) - X["T"][0].mean(0))[k].mean(); assert d(a, H > 12000) < .5 * d(b, H > 12000) and d(a, H < 5000) > .5 * d(b, H < 5000)
    two = up(s, snd(X, H, t="2021-06-01 12:00"), snd(X, H, lat=43., **ref(X))); assert (two["u"][0].std(0) <= b["u"][0].std(0) + .02).all()
    y = SA._sounding_levels(dict(s, heights_m=np.array([10., 5000.]), u=[1., 2.], v=[1., 2.], T=[280., 250.]), H); assert np.isfinite(y).sum() == 6      # gap over 2.5 km: only the measured levels


@pytest.mark.parametrize("k", ["RH", "q", "rho", "density", "pressure", "p"])
def test_refuses_moisture_pressure_density(mods, k):
    SA = mods[1]; H, X = members(SA)
    with pytest.raises(ValueError, match="no humidity, pressure or density"): SA.update_on_soundings(X, [snd(X, H, **{k: H * 0}), None], CASES, H)


def test_bad_input(mods):
    SA = mods[1]; H, X = members(SA); s = snd(X, H); up = lambda q, h=H: SA.update_on_soundings(X, [q, None], CASES, h)
    for q in (dict(s, T=s["T"] - 273.15), dict(s, u=s["u"][:5]), dict(s, heights_m=H[::-1]), {k: v for k, v in s.items() if k != "lat"}):
        with pytest.raises(ValueError): up(q)
    with pytest.raises(ValueError): SA.update_on_soundings(X, [s], CASES, H)
    with pytest.raises(ValueError, match="other heights"): up(s, H + 1)


def test_above_18_km(mods):
    """Levels above 18 km change nothing; the output has no level above 18 km."""
    SA = mods[1]; H, X = members(SA); s = snd(X, H); hi = dict(s, heights_m=np.r_[H, 20000., 30000.], **{v: np.r_[s[v], [99., -99.] if v != "T" else [150., 330.]] for v in "uvT"})
    a, b = (SA.update_on_soundings(X, [q, None], CASES, H) for q in (s, hi)); assert same(a, b) and a["u"].shape[-1] == 44 and max(H) == 18000


def test_hydrostatic_rebuild(mods):
    """No p or rho leaves this module. A pressure column rebuilt from the updated T is hydrostatic; one kept from the old T is not."""
    SA = mods[1]; H, X = members(SA); T0, T1 = X["T"][0], SA.update_on_soundings(X, [snd(X, H), None], CASES, H)["T"][0]
    p = lambda T: 1e5 * np.exp(-9.80665 / 287.05 * np.concatenate([np.zeros((len(T), 1)), np.cumsum(np.diff(H) * .5 * (1 / T[:, 1:] + 1 / T[:, :-1]), 1)], 1))
    res = lambda p, T: np.abs(np.diff(np.log(p), axis=1) + 9.80665 / 287.05 * np.diff(H) * .5 * (1 / T[:, 1:] + 1 / T[:, :-1])).max()
    assert res(p(T1), T1) < 1e-12 and res(p(T0), T1) > 1e-4 and (T1 > 150).all()
