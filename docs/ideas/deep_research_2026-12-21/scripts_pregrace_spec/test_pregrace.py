"""CPU tests of pregrace.patch on a COPY of tempest/generator/train.py (the repo file is never touched).
Run from the repo root:  PYTHONPATH=. OMP_NUM_THREADS=4 CUDA_VISIBLE_DEVICES=-1 python -m pytest -q -s -p no:cacheprovider <this file>
The copy = `git show <BASE>:tempest/generator/train.py` + the patch, in a temporary folder outside the repo. Real rows used: years <= 2021 only.
"""
import importlib.util
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest
import torch

HERE = Path(__file__).resolve().parent
BASE = "bd6a028"                       # commit the patch was made against
REL = "tempest/generator/train.py"
BANK = "data/train/depart_bank.npz"
torch.set_num_threads(4)


def _module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    sys.modules[name] = m
    spec.loader.exec_module(m)
    return m


@pytest.fixture(scope="session")
def mods(tmp_path_factory):
    src = subprocess.run(["git", "show", f"{BASE}:{REL}"], capture_output=True, check=True).stdout
    out = []
    for name in ("head", "new"):
        root = tmp_path_factory.mktemp(name)
        f = root / REL
        f.parent.mkdir(parents=True)
        f.write_bytes(src)
        if name == "new":
            env = {**os.environ, "GIT_CEILING_DIRECTORIES": str(root.parent)}
            subprocess.run(["git", "apply", str(HERE / "pregrace.patch")], cwd=root, check=True, env=env)
            assert f.read_bytes().replace(b"\r\n", b"\n") != src, "the patch changed nothing in the copy"
        out.append(_module(f, f"train_{name}"))
    return out


@pytest.fixture(scope="session")
def N(mods):
    return mods[1]



def heights(N):
    return np.asarray(N.HEIGHTS, float)


def layer(N, x, lo, hi):
    h = heights(N)
    return x[..., (h >= lo) & (h <= hi)].mean(-1)


def seesaw(N, x):
    return float(np.corrcoef(layer(N, x, 5000, 10000), layer(N, x, 12500, 17000))[0, 1])


# ---------------------------------------------------------------- real rows, tiny nets
def _rows(N, path, n, seed=0):
    d = N.load_npz(path)
    yr = np.asarray(d["year"])
    ok = np.flatnonzero(yr <= 2021)
    i = np.sort(np.random.default_rng(seed).choice(ok, n, replace=False))
    assert yr[i].max() <= 2021
    meta = {k: [str(x) for x in d[k]] for k in ("cond_names", "target_names")}
    for k in ("rh_target", "ple_edges"):
        if k in d:
            meta[k] = str(np.asarray(d[k]))
    return dict(cond=np.asarray(d["cond"][i], np.float32), target=np.asarray(d["target"][i], np.float32), year=yr[i], groups=np.asarray(d["row_group"][i]), meta=meta)


TINY = dict(width=32, depth=2, batch=256, steps=12, eval_every=6, val_rows=400)


@pytest.fixture(scope="session")
def data(N):
    return (_rows(N, "data/train/rebuild_g4v3_1M_vfad_tf_ee_tfd25.npz", 8000), _rows(N, "data/train/rebuild_balloon_ft_uvrhT1kdb_ee_tfs_tfd25_ple16_ix.npz", 8000))


def run(M, D, cfg, out=None, log=None, members=2):
    log = [] if log is None else log
    c = {k: v for k, v in cfg.items() if k != "members"}
    return M.train(D["cond"].copy(), D["target"].copy(), D["year"].copy(), c, out=out, device="cpu", log=log.append, meta=dict(D["meta"]), members=members, groups=D["groups"].copy())


def same(a, b):
    """exact equality of two checkpoints: every tensor and the loss history"""
    n = 0

    def walk(x, y, at):
        nonlocal n
        if torch.is_tensor(x):
            assert torch.equal(torch.nan_to_num(x), torch.nan_to_num(y)), at
            n += 1
        elif isinstance(x, dict):
            for k in x:
                if k not in ("cfg", "config", "seconds", "time", "minutes"):
                    walk(x[k], y[k], f"{at}.{k}")
        elif isinstance(x, (list, tuple)):
            assert len(x) == len(y), at
            for i, (p, q) in enumerate(zip(x, y)):
                walk(p, q, f"{at}[{i}]")
        elif isinstance(x, (float, np.floating)):
            assert x == y or (x != x and y != y), (at, x, y)
    walk(a, b, "ck")
    assert n > 5
    return n


def finite(ck):
    m = ck["members"] if "members" in ck else [ck]
    assert all(len(x["history"]) and np.isfinite(np.asarray(x["history"], float)).all() for x in m)
    assert all(torch.isfinite(v).all() for x in m for v in x["state"].values() if torch.is_tensor(v) and v.is_floating_point())
    return True


@pytest.fixture(scope="session")
def cfgs(mods, data, tmp_path_factory):
    """the two real recipes with tiny nets; the fine-tune starts from a tiny base trained by the HEAD module"""
    base = {**_toml("configs/rebuild/i5e_base.toml"), **TINY}
    out = str(tmp_path_factory.mktemp("base") / "base.pt")
    ck = run(mods[0], data[0], base, out=out)
    ft = {**_toml("configs/rebuild/gxs_lr4nf4k_s100.toml"), **TINY, "init": out}
    return dict(base=base, ft=ft, base_ck=ck, init=out)


def _toml(p):
    import tomllib
    with open(p, "rb") as f:
        return tomllib.load(f)


# ---------------------------------------------------------------- 1. defaults
def test_defaults_tables_exact(mods, data):
    A, B = mods
    assert {k: B.DEFAULTS[k] for k in A.DEFAULTS} == A.DEFAULTS
    print("\nnew keys:", {k: v for k, v in B.DEFAULTS.items() if k not in A.DEFAULTS})
    ck = torch.load("models/rebuild/i5e_base.pt", map_location="cpu", weights_only=True)["members"][0]["norm"]
    ts = ck["ts"].float().numpy()
    for p, D in (("configs/rebuild/i5e_base.toml", data[0]), ("configs/rebuild/gxs_lr4nf4k_s100.toml", data[1])):
        c = {**A.DEFAULTS, **_toml(p)}
        nm = D["meta"]["cond_names"]
        g = lambda k: D["cond"][:, nm.index(k)].astype(float)
        doy = np.mod(np.arctan2(g("doy_sin"), g("doy_cos")) / (2 * np.pi) * 365.25, 365.25)
        kw = dict(var_scale=c["depart_var_scale"], var_zmin=c["depart_var_zmin"], scale_anom=c["depart_scale_anom"], scale_zmax=c["depart_scale_zmax"], scale_zmin=c["depart_scale_zmin"], scale_smooth=c["depart_scale_smooth"])
        x, y = (M.depart_tables(BANK, c["depart_vars"], ts, g("lat"), doy, len(ts), **kw) for M in mods)
        assert x.keys() == y.keys() and all(np.array_equal(x[k], y[k]) for k in x)
        print("depart_tables exact on the real bank:", p, {k: np.shape(v) for k, v in x.items()})


def test_defaults_train_exact(mods, data, cfgs):
    a, b = cfgs["base_ck"], run(mods[1], data[0], cfgs["base"])
    print("\nbase recipe, HEAD vs patched, equal tensors:", same(a, b))
    a, b = (run(M, data[1], cfgs["ft"]) for M in mods)
    print("fine-tune recipe, HEAD vs patched, equal tensors:", same(a, b))
    st = {**cfgs["ft"], "depart_stab_n2": 2e-5, "depart_stab_zmin": 500.0}
    c, e = (run(M, data[1], st) for M in mods)
    print("fine-tune + depart_stab_n2, equal tensors:", same(c, e))
    with pytest.raises(AssertionError):          # the comparison itself can fail
        same(a, c)


# ---------------------------------------------------------------- 2. dr.22
@pytest.fixture(scope="session")
def bank():
    with np.load(BANK) as d:
        return d["depart"][:, 2].astype(np.float64), d["lat"].copy(), d["month"].copy()


def zones(N, lat):
    return N.depart_key(lat, np.zeros(len(lat))) // 12


def test_clean_departures(N, bank):
    x, lat, mon = bank
    zone = zones(N, lat)
    y, z = N.clean_departures(x, lat, mon), N.clean_departures(x, lat, mon, 0.99)
    st = np.unique(lat, return_inverse=True)[1]
    dev = lambda q: np.abs(N.cell_mean(q, st, st.max() + 1) - N.cell_mean(q, zone, 6)).max()
    print(f"\nlargest station-mean offset from the zone mean, K: raw {dev(x):.3f}, cleaned {dev(y):.2e}, cleaned + trim {dev(z):.3f}")
    assert dev(y) < 1e-9
    assert np.abs(N.cell_mean(y, zone, 6) - N.cell_mean(x, zone, 6)).max() < 1e-9       # zone means kept
    cut = (y != z).any(1)
    print("rows trimmed per zone:", [round(float(cut[zone == k].mean()), 4) for k in range(6)])
    assert 0.005 < cut.mean() < 0.0101
    key = zone * 12 + mon.astype(int) - 1
    print(f"largest zone x month mean change of trim: {np.abs(N.cell_mean(z, key, 72) - N.cell_mean(y, key, 72)).max():.3f} K")


def _levels(N, tab, ts, lat, v=2):
    b = tab["bank"][:, v * 44:(v + 1) * 44].astype(np.float64) * ts[v * 44:(v + 1) * 44]
    return np.cumsum(b, 1)


def test_depart_tables_dr22(N, bank):
    x, lat, mon = bank
    ts = torch.load("models/rebuild/i5e_base.pt", map_location="cpu", weights_only=True)["members"][0]["norm"]["ts"].float().numpy()
    c = {**N.DEFAULTS, **_toml("configs/rebuild/i5e_base.toml")}
    kw = dict(var_scale=c["depart_var_scale"], var_zmin=c["depart_var_zmin"], scale_anom=True, scale_zmax=c["depart_scale_zmax"], scale_zmin=c["depart_scale_zmin"])
    mk = lambda **k: N.depart_tables(BANK, ["u", "v", "T"], ts, np.array([0.0]), np.array([0.0]), len(ts), **kw, **k)
    t0, a, b = mk(), mk(station_demean=["T"], col_trim=0.99), mk(station_demean=["T"], col_trim=0.99, lowmode_gain={"T": [0.5, 1.0, 1.0]})
    nT = np.ones(len(ts), bool)
    nT[88:132] = False
    assert all(np.array_equal(t0["bank"][:, nT], q["bank"][:, nT]) for q in (a, b))    # u, v, RH and surface columns bit-identical
    # table rows are sorted by key; rebuild each row's zone from the counts
    zz = np.repeat(np.arange(72), t0["cnt"]) // 12
    trop, mid = np.isin(zz, (2, 3)), np.isin(zz, (1, 4))
    L = [_levels(N, q, ts, lat) for q in (t0, a, b)]
    for nm, l in zip(("now", "(a) station + trim", "(b) = (a) + gain .5"), L):
        print(f"\n{nm:22s} departure corr 5-10 x 12.5-17 km: tropics {seesaw(N, l[trop]):+.3f}, 30-60 {seesaw(N, l[mid]):+.3f}; tropics sd 5-10 km {layer(N, l[trop], 5000, 10000).std():.3f} K, level variance 5-12 km {l[trop][:, (heights(N) >= 5000) & (heights(N) <= 12000)].var(0).mean():.3f}", end="")
    # (b) keeps the cell means and the shape; only a constant over height moves
    d = L[2] - L[1]
    assert np.abs(d - d.mean(1, keepdims=True)).max() < 0.05 and np.abs(d[~trop]).max() == 0
    key = np.repeat(np.arange(72), t0["cnt"])
    print(f"\n(b) - (a): largest cell-mean change {np.abs(N.cell_mean(d, key, 72)).max():.4f} K (float16 bank rounding)")
    assert np.abs(N.cell_mean(d, key, 72)).max() < 0.02


def test_dr22_target_seesaw(N, data):
    """what the base net is trained on: real ERA5 rows (<= 2021) + the base recipe's departure draw, as residuals from the real base net's member mean (16 draws),
    the measure of breakthrough_lit F1 / F4"""
    from tempest.generator import s25_models
    D = data[0]
    mb = torch.load("models/rebuild/i5e_base.pt", map_location="cpu", weights_only=True)["members"][0]
    n = {k: v.float() for k, v in mb["norm"].items()}
    ts = n["ts"].numpy()
    nm = D["meta"]["cond_names"]
    assert nm == [str(x) for x in mb["cond_names"]]
    g = lambda k: D["cond"][:, nm.index(k)].astype(float)
    lat = g("lat")
    doy = np.mod(np.arctan2(g("doy_sin"), g("doy_cos")) / (2 * np.pi) * 365.25, 365.25)
    net, X, mu = s25_models.load_teacher("models/rebuild/i5e_base.pt", n, "cpu"), (torch.from_numpy(D["cond"]) - n["cm"]) / n["cs"], []
    torch.manual_seed(0)
    with torch.inference_mode():
        for i in range(0, len(X), 500):
            mu.append((net(X[i:i + 500], 16).float()[..., 88:132] * n["ts"][88:132] + n["tm"][88:132]).cumsum(-1).mean(1).numpy())
    c = {**N.DEFAULTS, **_toml("configs/rebuild/i5e_base.toml")}
    kw = dict(var_scale=c["depart_var_scale"], var_zmin=c["depart_var_zmin"], scale_anom=True, scale_zmax=c["depart_scale_zmax"], scale_zmin=c["depart_scale_zmin"])
    r0 = np.cumsum(D["target"][:, 88:132].astype(float), 1) - np.concatenate(mu)
    h, res = heights(N), {}
    st = dict(station_demean=["T"], col_trim=0.99)
    for name, k in (("ERA5 only", None), ("now", {}), ("(a)", st), ("(b)", dict(st, lowmode_gain={"T": [0.5, 1.0, 1.0]}))):
        t = r0
        if k is not None:
            tab = N.depart_tables(BANK, ["u", "v", "T"], ts, lat, doy, len(ts), **kw, **k)
            rng = np.random.default_rng(3)
            j = tab["start"][tab["key"]] + (rng.random(len(lat)) * tab["cnt"][tab["key"]]).astype(int)
            t = r0 + np.cumsum(tab["bank"][j, 88:132].astype(float) * ts[88:132], 1) * (rng.random(len(lat)) < c["depart_prob"])[:, None]
        res[name] = []
        for lo, hi in ((0, 25), (25, 55), (55, 91)):
            x = t[(np.abs(lat) >= lo) & (np.abs(lat) < hi)]
            x = x - x.mean(0)
            res[name].append((round(seesaw(N, x), 3), round(float(x[:, (h > 5000) & (h <= 12000)].var(0).mean()), 2), round(float(x[:, h > 12000].var(0).mean()), 2)))
    print("\nbase target T, per 0-25 / 25-55 / 55-90 deg: (corr 5-10 x 12.5-17 km, level variance 5-12 km, 12-18 km)")
    for k, v in res.items():
        print(f"  {k:10s}", v)
    assert res["(b)"][0][0] < res["(a)"][0][0] < res["now"][0][0]
    assert res["(a)"][1][0] < res["now"][1][0] + 0.02         # see-saw of 25-55 deg kept


def test_dr22_refusals(N):
    ts, a = np.ones(179), (np.array([0.0]), np.array([0.0]), 179)
    for k in (dict(station_demean=["RH"]), dict(col_trim=0.99), dict(station_demean=["T"], col_trim=0.3), dict(lowmode_gain={"T": [1, 1]}), dict(lowmode_gain={"T": [-1, 1, 1]})):
        with pytest.raises(AssertionError):
            N.depart_tables(BANK, ["u", "v", "T"], ts, *a, **k)


# ---------------------------------------------------------------- 3. dr.23
def _toy(N, n, m, rho, sd, seed):
    """standardised T columns with two independent-noise layers: 5-10 km and 12.5-17 km amplitudes correlated by rho, spread sd"""
    h, g = heights(N), torch.Generator().manual_seed(seed)
    f1, f2 = (torch.as_tensor(((h >= lo) & (h <= hi)).astype(np.float32)) for lo, hi in ((5000, 10000), (12500, 17000)))
    z = torch.randn(n, m, 2, generator=g)
    a, b = z[..., 0], rho * z[..., 0] + (1 - rho ** 2) ** 0.5 * z[..., 1]
    x = sd * (a[..., None] * f1 + b[..., None] * f2) + 0.3 * torch.randn(n, m, 44, generator=g)
    out = torch.zeros(n, m, 179)
    out[..., 88:132] = x
    return out


def test_layer_score_proper_and_fair(N):
    A = torch.tensor(N.layer_matrix(), dtype=torch.float32)
    n = 60000
    y = _toy(N, n, 1, -0.6, 1.0, 1)[:, 0]
    sd = (y[:, 88:132] @ A.T).std(0)[None]
    sc = lambda m, rho, s, seed=2: float(N.layer_score(_toy(N, n, m, rho, s, seed), y, A, sd, [2], 44, 1.0))
    rh = [-0.95, -0.8, -0.6, -0.4, -0.2, 0.0, 0.4]
    r = [sc(4, k, 1.0) for k in rh]
    ss = [0.7, 0.85, 1.0, 1.15, 1.3]
    q = [sc(4, -0.6, k) for k in ss]
    print("\nscore by member corr (truth -.6):", dict(zip(rh, np.round(r, 5))), "\nscore by member spread (truth 1):", dict(zip(ss, np.round(q, 5))))
    assert rh[int(np.argmin(r))] == -0.6 and ss[int(np.argmin(q))] == 1.0
    grid = {(a, b): sc(4, a, b) for a in (-0.8, -0.6, -0.4) for b in (0.85, 1.0, 1.15)}
    assert min(grid, key=grid.get) == (-0.6, 1.0)
    f = {m: sc(m, -0.6, 1.0, seed=5 + m) for m in (2, 4, 8, 16)}     # fair: the expected score does not depend on the member count
    print("score by member count at the truth:", {k: round(v, 5) for k, v in f.items()})
    assert max(f.values()) - min(f.values()) < 0.004
    b = {m: float(N.layer_score(_toy(N, n, m, -0.6, 1.0, 5 + m), y, A, sd, [2], 44, 0.0)) for m in (2, 16)}
    print("same with alpha 0 (not fair), 2 vs 16 members:", {k: round(v, 5) for k, v in b.items()})
    assert b[2] - b[16] > 0.05


def test_layer_sum_and_difference_needed(N):
    """sum rows only: a wrong corr with a wrong spread gives the sum's true variance; the difference row sees it"""
    A = torch.tensor(N.layer_matrix(), dtype=torch.float32)
    y = _toy(N, 60000, 1, -0.6, 1.0, 1)[:, 0]
    sd = (y[:, 88:132] @ A.T).std(0)[None]
    k = (0.8 / 2.0) ** 0.5                                   # var of the sum: 2 (1 - .6) = 2 k^2 (1 + 0)
    s0, s1 = _toy(N, 60000, 4, -0.6, 1.0, 2), _toy(N, 60000, 4, 0.0, k, 2)
    f = lambda s, r: float(N.layer_score(s, y, A[r:r + 1], sd[:, r:r + 1], [2], 44, 1.0))
    print("\nwrong corr and spread minus truth: sum row", round(f(s1, 4) - f(s0, 4), 5), "difference row", round(f(s1, 5) - f(s0, 5), 5))
    assert abs(f(s1, 4) - f(s0, 4)) < 0.004 < 0.02 < f(s1, 5) - f(s0, 5)


def test_layer_train(N, data, cfgs):
    a = run(N, data[0], {**cfgs["base"], "layer_weight": 0.3})
    b = run(N, data[1], {**cfgs["ft"], "layer_weight": 0.3})
    assert finite(a) and finite(b)
    with pytest.raises(AssertionError):
        same(a, cfgs["base_ck"])
    with pytest.raises(ValueError):
        run(N, data[0], {**cfgs["base"], "layer_weight": 0.3, "layer_vars": ["X"]})


# ---------------------------------------------------------------- 4. dr.20
def _gain_table(N, path, init, seam=None, year_max=2021, seed=None):
    h = heights(N)
    seam = int(np.searchsorted(h, 11000.0)) if seam is None else seam
    P = np.zeros((44, 3))
    P[(h >= 1000) & (h < 5000), 0] = P[(h >= 5000) & (h < h[seam]), 1] = P[seam - 1, 2] = 1
    P /= P.sum(0)
    w = (1 - (h - h[seam]) / 4500).clip(0, 1)
    G = np.zeros((3, 3, 44 - seam, 3))
    G[..., 2] = w[seam:]
    if seed is not None:
        G = G + np.random.default_rng(seed).normal(0, .1, G.shape)
    np.savez(path, P=P, Gb=G, Go=G, lam=np.ones((3, 3, 44 - seam)), heights=h, seam=seam, zone_edges=np.array([30.0, 50.0]), vars=np.array(["u", "v", "T"]), base_sha256=N.file_sha256(init), year_max=year_max, n_rows=1)
    return seam, w


def test_gain_splice(N, data, cfgs, tmp_path):
    p = str(tmp_path / "g.npz")
    seam, w = _gain_table(N, p, cfgs["init"])
    tab, ed = N.load_splice_gain(p, cfgs["init"], seam, [0, 1, 2], "cpu")
    nm = cfgs["base_ck"]["members"][0]["norm"] if "members" in cfgs["base_ck"] else cfgs["base_ck"]["norm"]
    tm, ts = nm["tm"].float(), nm["ts"].float()
    t = (torch.from_numpy(data[1]["target"][:300]) - tm) / ts
    g = torch.Generator().manual_seed(0)
    A, j, z = torch.randn(300, 8, 179, generator=g), torch.randint(8, (300,), generator=g), torch.randint(3, (300,), generator=g)
    a = N.anchor_splice_gain(t, A, j, z, seam, tm, ts, 44, tab)
    b = N.anchor_splice(t, A[torch.arange(300), j], seam, tm, ts, 4, 44, [0, 1, 2], torch.as_tensor(w, dtype=torch.float32))
    print("\ntaper weights as a gain table vs anchor_splice: max difference in sd units", float((a - b).abs().max()))
    assert torch.allclose(a, b, atol=2e-3)
    keep = torch.ones(179, dtype=bool)
    for v in range(3):
        keep[v * 44 + seam:(v + 1) * 44] = False
    assert torch.equal(a[:, keep], t[:, keep])
    for bad in (dict(seam=seam + 1), dict(year_max=2022)):
        _gain_table(N, str(tmp_path / "b.npz"), cfgs["init"], **bad)
        with pytest.raises(ValueError):
            N.load_splice_gain(str(tmp_path / "b.npz"), cfgs["init"], seam, [0, 1, 2], "cpu")
    with pytest.raises(ValueError):
        N.load_splice_gain(p, "models/rebuild/i5e_base.pt", seam, [0, 1, 2], "cpu")       # another init
    with pytest.raises(ValueError):
        N.load_splice_gain(p, cfgs["init"], seam, None, "cpu")                             # RH not in the table
    log = []
    ck = run(N, data[1], {**cfgs["ft"], "ft_anchor_taper": 0.0, "ft_anchor_gain": p}, log=log)
    assert any(s.startswith("ft_anchor_gain:") for s in log) and finite(ck)
    with pytest.raises(ValueError):
        run(N, data[1], {**cfgs["ft"], "ft_anchor_gain": p})                               # taper still set
    with pytest.raises(ValueError):
        run(N, data[0], {**cfgs["base"], "ft_anchor_gain": p})                             # no seam (base stage)


# ---------------------------------------------------------------- 5. dr.25
def test_stability(N, data):
    """what the config-only arm does to the fine-tune targets, and what depart_stab_on_only adds"""
    D = data[1]
    nm = D["meta"]["cond_names"]
    g = lambda k: D["cond"][:, nm.index(k)].astype(float)
    n_ = torch.load("models/rebuild/i5e_base.pt", map_location="cpu", weights_only=True)["members"][0]["norm"]
    tm, ts = n_["tm"].float(), n_["ts"].float()
    c = {**N.DEFAULTS, **_toml("configs/rebuild/gxs_lr4nf4k_s100.toml")}
    doy = np.mod(np.arctan2(g("doy_sin"), g("doy_cos")) / (2 * np.pi) * 365.25, 365.25)
    tab = N.depart_tables(BANK, c["depart_vars"], ts.numpy(), g("lat"), doy, 179, var_scale=c["depart_var_scale"], var_zmin=c["depart_var_zmin"], scale_anom=True, scale_zmax=c["depart_scale_zmax"], scale_zmin=c["depart_scale_zmin"], scale_smooth=c["depart_scale_smooth"])
    rng = np.random.default_rng(0)
    j = tab["start"][tab["key"]] + (rng.random(len(doy)) * tab["cnt"][tab["key"]]).astype(int)
    on = torch.as_tensor(rng.random(len(doy)) < c["depart_prob"])
    t0 = (torch.from_numpy(D["target"]) - tm) / ts
    t = t0 + torch.as_tensor(tab["bank"][j].astype(np.float32)) * on[:, None]
    lev = lambda x: (x[:, 88:132] * ts[88:132] + tm[88:132]).cumsum(1).double().numpy()
    h = heights(N)
    k = np.flatnonzero((h[:-1] >= 500) & (h[1:] <= 750))
    share = lambda x: float((-(np.diff(lev(x), axis=1) / np.diff(h) * 1000)[:, k].min(1) > 10.5).mean())
    print(f"\nshare of rows with > 10.5 K/km inside 500-750 m: data {share(t0):.4f}, + departure {share(t):.4f}")
    out = {}
    for z in (1500.0, 500.0):
        q = N.stab_adjust(t, tm, ts, 2, 44, 2e-5, z)
        out[z] = share(q)
        d = lev(q) - lev(t)
        print(f"  stab 2e-5, zmin {z:.0f}: share {out[z]:.4f}; sd ratio 500-750 m {lev(q)[:, k].std() / lev(t)[:, k].std():.4f}; mean change at {h[0]:.0f} m {d[:, 0].mean():+.3f} K; "
              f"data rows without a departure changed: {(np.abs(d[~on.numpy()]).max(1) > .01).mean():.3f}")
        keep = torch.ones(179, dtype=bool)
        keep[88:132] = False
        assert torch.equal(q[:, keep], t[:, keep])
    assert out[500.0] < 0.02 < out[1500.0]
    q = N.stab_adjust(t, tm, ts, 2, 44, 2e-5, 500.0)
    r = torch.where(on.unsqueeze(1), q, t)
    print(f"  zmin 500 + on_only: share {share(r):.4f}")
    assert torch.equal(r[~on], t0[~on])


def test_stab_on_only_train(N, data, cfgs):
    st = {**cfgs["ft"], "depart_stab_n2": 2e-5, "depart_stab_zmin": 500.0}
    a, b = run(N, data[1], st), run(N, data[1], {**st, "depart_stab_on_only": True})
    with pytest.raises(AssertionError):
        same(a, b)
    same(run(N, data[1], {**st, "depart_prob": 1.0}), run(N, data[1], {**st, "depart_prob": 1.0, "depart_stab_on_only": True}))   # every row on: no difference


# ---------------------------------------------------------------- 6. dr.24
def test_pair_loss(N):
    g = torch.Generator().manual_seed(0)
    b = torch.randn(500, 4, 179, generator=g)
    assert float(N.pair_anchor_loss(b, b, 27, 44, [0, 1, 2])) == 0
    s = b.clone().requires_grad_(True)
    h = torch.as_tensor(heights(N))
    seam = int(np.searchsorted(heights(N), 11000.0))
    w = (1 - (h - h[seam]) / 4500).clamp(0, 1).float()
    N.pair_anchor_loss(s + 1, b, seam, 44, [0, 1, 2], w).backward()
    gr = s.grad.abs().sum((0, 1))
    for v in range(3):
        assert (gr[v * 44:v * 44 + seam] == 0).all() and (gr[v * 44 + seam + 1:(v + 1) * 44] > 0).all()
    assert (gr[132:] == 0).all()                      # RH and surface columns free
    # free member levels fitted to the loss alone: above the taper top they become the base's own, so every marginal is the base's
    x = (b + 0.7 * torch.randn(b.shape, generator=g)).requires_grad_(True)
    below = x.detach().clone()
    opt = torch.optim.Adam([x], lr=0.02)
    for i in range(600):
        opt.param_groups[0]["lr"] = 0.02 * (1 - i / 600)
        opt.zero_grad()
        N.pair_anchor_loss(x, b, seam, 44, [0, 1, 2], w).backward()
        opt.step()
    x = x.detach()
    top = np.flatnonzero(w.numpy() == 0)
    top = top[top > seam]
    d = max(float((x[..., v * 44 + top] - b[..., v * 44 + top]).abs().max()) for v in range(3))
    q = torch.tensor([.01, .1, .5, .9, .99])
    m = max(float((torch.quantile(x[..., v * 44 + k].flatten(), q) - torch.quantile(b[..., v * 44 + k].flatten(), q)).abs().max()) for v in range(3) for k in top)
    print(f"\npair loss fitted alone: above the taper top largest member difference {d:.4f}, largest quantile difference {m:.4f} (units: sd)")
    assert d < 0.02 and m < 0.02
    assert all(torch.equal(x[..., v * 44:v * 44 + seam], below[..., v * 44:v * 44 + seam]) for v in range(3))


def test_pair_train(N, data, cfgs, monkeypatch):
    seen = []
    f = N.pair_anchor_loss
    monkeypatch.setattr(N, "pair_anchor_loss", lambda *a: (seen.append(float(f(*a))), f(*a))[1])
    log = []
    ck = run(N, data[1], {**cfgs["ft"], "ft_anchor_pair": 1.0}, log=log)
    print("\npair loss per call, 2 members:", np.round(seen[:8], 5).tolist())
    assert max(seen[:2]) < 1e-5 and max(seen[2:]) > 1e-4        # step 1: both nets agree on the same noise (right init member, right noise, Student-t draw)
    assert finite(ck)
    for bad in (dict(layer_weight=0.3), dict(antithetic=True), dict(ft_anchor_fade={"T": 3000.0})):
        with pytest.raises(ValueError):
            run(N, data[1], {**cfgs["ft"], "ft_anchor_pair": 1.0, **bad})


# ---------------------------------------------------------------- 7. dr.14
def test_depart_cond(N, data, cfgs, tmp_path):
    rng = np.random.default_rng(0)
    b = str(tmp_path / "resid.npz")
    with np.load(BANK) as d:
        i = rng.choice(len(d["lat"]), 20000, replace=False)
        np.savez(b, depart=d["depart"][i], lat=d["lat"][i], month=d["month"][i])
    p = 5
    tab = dict(mu=rng.normal(size=132), sd=rng.uniform(1, 2, 132), P=rng.normal(size=(p, 132)) / 11, cmean=rng.normal(size=(72, p)), W=rng.normal(size=(6, p, 132)))
    f = str(tmp_path / "c.npz")
    save = lambda **k: np.savez(f, **{**tab, "heights": np.asarray(N.HEIGHTS), "year_max": 2021, "bank_sha256": N.file_sha256(b), **k})
    save()
    g = N.load_depart_cond(f, b)
    D = data[0]
    tm, ts = torch.randn(179).double(), (torch.rand(179) + .5).double()
    raw = torch.from_numpy(D["target"][:200]).double()
    key = torch.randint(0, 72, (200,))
    sh = N.depart_cond_shift((raw - tm) / ts, key, {k: torch.as_tensor(g[k]).double() for k in tab}, tm, ts, 44)
    lev = lambda x: np.concatenate([np.cumsum(x[:, v * 44:(v + 1) * 44], 1) for v in range(3)], 1)
    got = lev((sh * ts).numpy())
    x = ((lev(raw.numpy()) - tab["mu"]) / tab["sd"]) @ tab["P"].T - tab["cmean"][key.numpy()]
    want = np.einsum("bp,bph->bh", x, tab["W"][key.numpy() // 12])
    print("\ndepart_cond_shift vs numpy regression: max difference", np.abs(got - want).max())
    assert np.allclose(got, want, atol=1e-6) and (sh[:, 132:] == 0).all()
    c = {**cfgs["base"], "depart_bank": b, "depart_cond": f}
    save(W=tab["W"] * 0)                                   # a zero regression must be the plain residual bank exactly
    same(run(N, D, c), run(N, D, {**c, "depart_cond": ""}))
    save(W=tab["W"] * 0.1)
    assert finite(run(N, D, c))
    for bad in (dict(depart_bank=BANK), dict(depart_by_shear=True), dict(init=cfgs["init"])):
        with pytest.raises((ValueError, KeyError)) as e:
            run(N, D, {**c, **bad})
        assert "depart_cond" in str(e.value) or "shear15" in str(e.value), str(e.value)
    save(year_max=2023)
    with pytest.raises(ValueError):
        N.load_depart_cond(f, b)


# ---------------------------------------------------------------- 8. resume
def test_resume_does_not_see_the_new_keys(N, data, cfgs, tmp_path):
    """documents a trap: a run resumed with a changed new key is accepted (the check compares steps, seed, members, rows, widths only)"""
    D, out = data[0], str(tmp_path / "r.pt")
    go = lambda **k: N.train(D["cond"], D["target"], D["year"], {**{a: b for a, b in cfgs["base"].items() if a != "members"}, **k}, out=out, device="cpu", log=log.append, meta=dict(D["meta"]), members=1, groups=D["groups"], resume="auto", ckpt_every=5)
    log = []

    class Stop(Exception):
        pass

    def cut(m):                                            # stop right after the first resume checkpoint
        if str(m).startswith("resume checkpoint step"):
            raise Stop
    with pytest.raises(Stop):
        N.train(D["cond"], D["target"], D["year"], {a: b for a, b in cfgs["base"].items() if a != "members"}, out=out, device="cpu", log=cut, meta=dict(D["meta"]), members=1, groups=D["groups"], resume="auto", ckpt_every=5)
    go(layer_weight=0.3)
    assert any("resumed from" in str(m) and "step 5" in str(m) for m in log)
    print("\nresume with layer_weight changed 0 -> 0.3 was accepted at step 5")
