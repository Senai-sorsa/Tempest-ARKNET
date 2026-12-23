"""V3 stage 2 S2-3 / F1a: the upper network. From a column's 18-34 km state (T, U, V, O3 on 9 levels, lnp at 34 km) plus
lat, lon, day of year and hour, predict T, U, V at 36-76 km (21 levels) as a Gaussian per output (mean, sd), trained on the
f1a_cache MERRA-2 D6 columns with the closed-form Gaussian CRPS (NaN targets masked).

The network predicts the residual from "relax": the current api method (fit-year month x 5 deg climatology of the training
years + the 34 km knot offset decaying with e-fold 10 km for T, 30 km for winds), so a zero output = what ships now.
Bars: relax (sd = training residual sd per output), and ridge (linear regression of the residual on the same inputs).

Report per variable and band 36-50 / 50-64 / 66-76 km: MAE of the mean and CRPS for relax, ridge and net, on the check years.
Smoke split while the pull runs: --train 1991 1998 --check 1999 2002 (all fit years: a pipeline check, nothing is picked).
The real run (S2-3): --train 1991 2019 --check 2020 2021 to pick the epoch, then DEV 2022-23 MERRA-2 + MLS / lidar / SABER.

    PYTHONPATH=. python scripts/global/f1a_train.py --test
    PYTHONPATH=. python scripts/global/f1a_train.py --tag f1a_smoke1 --train 1991 1998 --check 1999 2002
"""
import argparse
import glob
import json
import os
import sys
import time

import numpy as np

Z = np.arange(18000.0, 76001.0, 2000.0)
IN_K = Z <= 34_000.0                                              # 9 input levels
OUT_K = Z > 34_000.0                                              # 21 output levels
EFOLD = (10_000.0, 30_000.0, 30_000.0)                            # T, U, V (api MSIS_OFFSET_DECAY_M, UPPER_WIND_EFOLD_M)
LAT_E = np.arange(-90.0, 90.1, 5.0)
BANDS = ((36_000.0, 50_000.0), (50_000.0, 64_000.0), (66_000.0, 76_000.0))
NAMES = ("T", "U", "V")


def _f16():
    import importlib.util
    spec = importlib.util.spec_from_file_location("f1a_cache", os.path.join(os.path.dirname(os.path.abspath(__file__)), "f1a_cache.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m.from_f16


def load(src, years):
    fs = [os.path.join(src, f"{y}.npz") for y in range(years[0], years[1] + 1)]
    fs = [f for f in fs if os.path.exists(f)]
    if not fs:
        sys.exit(f"no cache years {years} in {src}")
    parts = []
    for f in fs:
        with np.load(f) as z:
            n = len(z["lat"])
            X = z["X"] if "X" in z.files else _f16()(z["X16"], z["lnp"])   # s1.31 fp16 layout
            parts.append(dict(X=X, lat=z["lat"], lon=z["lon"], hour=z["hour"], mmdd=z["mmdd"],
                              year=np.full(n, int(z["year"]), np.int16)))
    d = {k: np.concatenate([p[k] for p in parts]) for k in parts[0]}
    d["month"] = (d["mmdd"] // 100 - 1).astype(np.int8)
    d["doy"] = np.array([(np.datetime64(f"{y}-{m // 100:02d}-{m % 100:02d}") - np.datetime64(f"{y}-01-01")).astype(int)
                         for y, m in zip(d["year"], d["mmdd"])], np.float32)
    return d, [int(os.path.basename(f)[:4]) for f in fs]


def build_clim(d):
    """(12, 36 bands, 3, Z) mean T, U, V from training columns; empty cells filled by latitude interpolation."""
    nb = len(LAT_E) - 1
    j = np.clip(((d["lat"] + 90.0) // 5.0).astype(int), 0, nb - 1)
    S = np.zeros((12, nb, 3, Z.size)); N = np.zeros_like(S)
    x = d["X"][:, :3].astype(np.float64)
    ok = np.isfinite(x)
    np.add.at(S, (d["month"], j), np.where(ok, x, 0.0))
    np.add.at(N, (d["month"], j), ok)
    with np.errstate(invalid="ignore"):
        C = np.where(N >= 5, S / np.maximum(N, 1), np.nan)
    lc = 0.5 * (LAT_E[1:] + LAT_E[:-1])
    for m in range(12):
        for v in range(3):
            for k in range(Z.size):
                c = C[m, :, v, k]; g = np.isfinite(c)
                if 0 < g.sum() < nb:
                    C[m, :, v, k] = np.interp(lc, lc[g], c[g])
    return C


def t_from_mask(C, tr, t_from):
    """Opt-in era split (0qg): T clim and T targets from training years >= t_from only (MERRA-2 upper T breaks at the
    2004-08 MLS switch); U, V keep every year. Returns (C with T rebuilt, keep mask of rows whose T targets are used)."""
    keep = tr["year"] >= t_from
    if not keep.any():
        sys.exit(f"--t-from {t_from}: no training years >= {t_from}")
    C = C.copy()
    C[:, :, 0] = build_clim({k: v[keep] for k, v in tr.items()})[:, :, 0]
    return C, keep


def clim_cols(C, d):
    lc = 0.5 * (LAT_E[1:] + LAT_E[:-1])
    j = np.clip(np.searchsorted(lc, d["lat"]) - 1, 0, len(lc) - 2)
    w = np.clip((d["lat"] - lc[j]) / (lc[j + 1] - lc[j]), 0, 1)[:, None, None]
    return (1 - w) * C[d["month"], j] + w * C[d["month"], j + 1]          # (n, 3, Z)


def relax(C, d):
    """api method on the output levels: clim + (knot - clim at 34 km) exp(-dz / H). -> (n, 3, 21)"""
    c = clim_cols(C, d)
    kk = int(np.flatnonzero(Z == 34_000.0)[0])
    off = d["X"][:, :3, kk] - c[:, :, kk]
    dz = Z[OUT_K] - 34_000.0
    dec = np.stack([np.exp(-dz / h) for h in EFOLD])                       # (3, 21)
    return c[:, :, OUT_K] + off[:, :, None] * dec[None]


YEAR_FEATS = ("none", "lin", "lin_mls")
TIME_FEATS = ("utc", "lst", "lst3")                               # lst: local solar time in place of the UTC hour
GEO0 = 27 + 27 + 9 + 1                                            # first geo column: lat, lon sin/cos, doy sin/cos, hour harmonics
# V3 s1.46: lst3 = sin / cos of the 1st-3rd local-solar-time harmonics (diurnal, semidiurnal, terdiurnal tides)


def year_cols(d, mode):
    """Opt-in time inputs: 'lin' = (decimal year - 2000) / 10 (upper-stratosphere drift + the 1998 AMSU switch);
    'lin_mls' adds a 0/1 flag from 2004-08 (MERRA-2 assimilates Aura MLS T at p <= 5 hPa from then on)."""
    if mode == "none":
        return np.zeros((len(d["lat"]), 0), np.float32)
    yr = d["year"].astype(np.float64) + d["doy"] / 365.25
    cols = [(yr - 2000.0) / 10.0]
    if mode == "lin_mls":
        cols.append((yr >= 2004.0 + 212 / 365.25).astype(np.float64))
    return np.stack(cols, 1)


def features(C, d, year_feat="none", time_feat="utc"):
    assert year_feat in YEAR_FEATS, year_feat
    assert time_feat in TIME_FEATS, time_feat
    c = clim_cols(C, d)
    X = d["X"]
    t_an = X[:, :3, IN_K] - c[:, :, IN_K]                                  # T, U, V anomaly 18-34 km (27)
    raw = X[:, :3, IN_K].reshape(len(X), -1)                               # raw too (27): the regime, not only the anomaly
    o3 = X[:, 3, IN_K]                                                     # 9
    lnp = X[:, 4, int(np.flatnonzero(Z == 34_000.0)[0])][:, None]          # 1
    rad = np.deg2rad
    hr = d["hour"] if time_feat == "utc" else (d["hour"] + d["lon"] / 15.0) % 24.0   # D6 has 00 / 12 UTC only: lst covers 24 h
    nh = 3 if time_feat == "lst3" else 1
    geo = np.stack([d["lat"] / 90.0, np.sin(rad(d["lon"])), np.cos(rad(d["lon"])),
                    np.sin(2 * np.pi * d["doy"] / 365.25), np.cos(2 * np.pi * d["doy"] / 365.25)]
                   + [f(2 * np.pi * h * hr / 24.0) for h in range(1, nh + 1) for f in (np.sin, np.cos)], 1)
    return np.concatenate([t_an.reshape(len(X), -1), raw, o3, lnp, geo, year_cols(d, year_feat)], 1).astype(np.float32)


def crps_gauss(mu, sd, y):
    from math import pi
    s = np.maximum(sd, 1e-6)
    z = (y - mu) / s
    from scipy.special import erf
    pdf = np.exp(-0.5 * z ** 2) / np.sqrt(2 * pi)
    cdf = 0.5 * (1 + erf(z / np.sqrt(2)))
    return s * (z * (2 * cdf - 1) + 2 * pdf - 1 / np.sqrt(pi))


def report(mu, sd, y):
    """-> {var: {band: (mae, crps, n)}} on output levels."""
    out = {}
    zo = Z[OUT_K]
    for v, nm in enumerate(NAMES):
        r = {}
        for lo, hi in BANDS:
            k = (zo >= lo) & (zo <= hi)
            yy, mm = y[:, v, k], mu[:, v, k]
            ss = sd[:, v, k] if sd.ndim == 3 else np.broadcast_to(sd[v, k], yy.shape)
            ok = np.isfinite(yy)
            r[f"{lo / 1000:.0f}-{hi / 1000:.0f}"] = (float(np.abs(mm - yy)[ok].mean()), float(crps_gauss(mm, ss, yy)[ok].mean()),
                                                   int(ok.sum()))
        out[nm] = r
    return out


def ridge(F, R, lam=1.0):
    """F (n, p) standardized, R (n, q) with NaN -> W (p+1, q), fitted per output on its finite rows."""
    A = np.c_[F, np.ones(len(F))].astype(np.float64)
    W = np.zeros((A.shape[1], R.shape[1]))
    ok_all = np.isfinite(R).all(1)
    G = A[ok_all].T @ A[ok_all] + lam * np.eye(A.shape[1])
    W[:] = np.linalg.solve(G, A[ok_all].T @ np.nan_to_num(R[ok_all]))
    return W


def n_harm(time_feat):
    return 3 if time_feat == "lst3" else 1


def tide_net(base, q, rank, nh):
    """V3 s1.46 (opt-in): base net + a lat-conditioned rank-`rank` tidal head on the mean. Amplitudes a(lat, doy) of each
    local-time harmonic column (standardized: the affine offset is a lat / doy term the base net absorbs) times `rank`
    learned vertical patterns V (rank, q): mu += sum_h a_rh(lat, doy) x_h @ V."""
    import torch

    class TideNet(torch.nn.Module):
        def __init__(self):
            super().__init__()
            self.base = base
            self.amp = torch.nn.Sequential(torch.nn.Linear(3, 32), torch.nn.SiLU(), torch.nn.Linear(32, rank * 2 * nh))
            self.V = torch.nn.Parameter(0.01 * torch.randn(rank, q))
            self.geo = [GEO0, GEO0 + 3, GEO0 + 4]                         # lat, doy sin, doy cos
            self.hrs = list(range(GEO0 + 5, GEO0 + 5 + 2 * nh))

        def forward(self, F):
            o = self.base(F)
            a = self.amp(F[:, self.geo]).view(-1, rank, 2 * nh)
            c = (a * F[:, None, self.hrs]).sum(-1)                         # (n, rank)
            return torch.cat([o[:, :q] + c @ self.V, o[:, q:]], 1)

    return TideNet()


def train_net(Ftr, Rtr, Fck, Rck, epochs, seed, threads, width=512, depth=3, lr=1e-3, bs=2048, log=print, wd=1e-4, dropout=0.0,
              tide_rank=0, time_feat="lst"):
    import torch
    torch.set_num_threads(threads)
    torch.manual_seed(seed)
    p, q = Ftr.shape[1], Rtr.shape[1]
    layers, w = [], p
    for _ in range(depth):
        layers += [torch.nn.Linear(w, width), torch.nn.SiLU()] + ([torch.nn.Dropout(dropout)] if dropout > 0 else [])
        w = width
    layers.append(torch.nn.Linear(w, 2 * q))
    net = torch.nn.Sequential(*layers)
    if tide_rank > 0:
        net = tide_net(net, q, tide_rank, n_harm(time_feat))
    opt = torch.optim.AdamW(net.parameters(), lr=lr, weight_decay=wd)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, epochs)
    ft, rt = torch.tensor(Ftr), torch.tensor(Rtr, dtype=torch.float32)
    fc, rc = torch.tensor(Fck), torch.tensor(Rck, dtype=torch.float32)
    c0 = 1 / np.sqrt(np.pi)

    def crps(out, y):
        mu, s = out[:, :q], torch.nn.functional.softplus(out[:, q:]) + 1e-3
        ok = torch.isfinite(y)
        y0 = torch.where(ok, y, mu.detach())
        zz = (y0 - mu) / s
        cdf = 0.5 * (1 + torch.erf(zz / np.sqrt(2)))
        pdf = torch.exp(-0.5 * zz ** 2) / np.sqrt(2 * np.pi)
        c = s * (zz * (2 * cdf - 1) + 2 * pdf - c0)
        return (c * ok).sum() / ok.sum()

    best, best_state, hist = np.inf, None, []
    g = torch.Generator().manual_seed(seed)
    for ep in range(epochs):
        net.train()
        perm = torch.randperm(len(ft), generator=g)
        tl = 0.0
        for i in range(0, len(ft), bs):
            j = perm[i:i + bs]
            loss = crps(net(ft[j]), rt[j])
            opt.zero_grad(); loss.backward(); opt.step()
            tl += float(loss) * len(j)
        sched.step()
        net.eval()
        with torch.no_grad():
            cl = float(sum(crps(net(fc[i:i + 8192]), rc[i:i + 8192]) * len(fc[i:i + 8192]) for i in range(0, len(fc), 8192)) / len(fc))
        hist.append((tl / len(ft), cl))
        log(f"  epoch {ep + 1}/{epochs} train crps(std) {tl / len(ft):.4f} check {cl:.4f}")
        if cl < best:
            best, best_state = cl, {k: v.clone() for k, v in net.state_dict().items()}
    net.load_state_dict(best_state)
    with torch.no_grad():
        o = torch.cat([net(fc[i:i + 8192]) for i in range(0, len(fc), 8192)]).numpy()
    return net, o[:, :q], np.log1p(np.exp(o[:, q:])) + 1e-3, hist


def predict(pt, d, threads=4):
    """Saved F1a model + columns dict (X, lat, lon, month, doy, hour) -> (relax, mu, sd), each (n, 3, 21) on Z[OUT_K]."""
    import torch
    torch.set_num_threads(threads)
    ck = torch.load(pt, weights_only=False)
    C, rs = ck["clim"], ck["rs"]
    F = ((features(C, d, ck.get("year_feat", "none"), ck.get("time_feat", "utc")) - ck["fm"]) / ck["fs"]).astype(np.float32)
    w = ck["state"]
    q = rs.size
    tr = ck.get("tide_rank", 0)
    full = w
    if tr:
        w = {k[5:]: v for k, v in w.items() if k.startswith("base.")}
    layers, n_lin = [], len([k for k in w if k.endswith("weight")])
    step = 3 if ck.get("dropout", 0.0) > 0 else 2                         # Dropout adds one module per hidden layer
    for i in range(n_lin):
        lin = torch.nn.Linear(w[f"{step * i}.weight"].shape[1], w[f"{step * i}.weight"].shape[0])
        layers += [lin] + ([torch.nn.SiLU()] + [torch.nn.Identity()] * (step - 2) if i < n_lin - 1 else [])
    net = torch.nn.Sequential(*layers)
    if tr:
        net = tide_net(net, q, tr, n_harm(ck.get("time_feat", "utc")))
    net.load_state_dict(full)
    net.eval()
    with torch.no_grad():
        o = torch.cat([net(torch.tensor(F[i:i + 8192])) for i in range(0, len(F), 8192)]).numpy()
    rx = relax(C, d)
    shp = rx.shape
    return rx, rx + (o[:, :q] * rs).reshape(shp), ((np.log1p(np.exp(o[:, q:])) + 1e-3) * rs).reshape(shp)


def selftest():
    rng = np.random.default_rng(0)
    y = rng.standard_normal(200000)
    assert abs(crps_gauss(np.zeros_like(y), np.ones_like(y), y).mean() - 1 / np.sqrt(np.pi)) < 0.01      # E CRPS = 1/sqrt(pi) for y ~ N(0,1)
    c = crps_gauss(np.zeros(1), np.ones(1), np.zeros(1))[0]
    assert abs(c - (np.sqrt(2) - 1) / np.sqrt(np.pi)) < 1e-6, c           # CRPS(N(0,1), 0) = (sqrt2 - 1)/sqrt(pi)
    # synthetic columns: relax is exact when the anomaly decays with the api e-fold; a net residual of 0 = relax
    n = 3000
    d = {"lat": rng.uniform(-80, 80, n).astype(np.float32), "lon": rng.uniform(-180, 180, n).astype(np.float32),
         "month": rng.integers(0, 12, n).astype(np.int8), "hour": np.zeros(n, np.int8), "doy": np.zeros(n, np.float32)}
    base = np.stack([200 + 0.002 * (Z - 18000), np.full(Z.size, 10.0), np.zeros(Z.size)])
    a = rng.standard_normal((n, 3, 1)) * 3
    dec = np.ones((3, Z.size))
    for v in range(3):
        dec[v] = np.where(Z > 34000, np.exp(-(Z - 34000) / EFOLD[v]), 1.0)
    X = np.zeros((n, 5, Z.size), np.float32)
    X[:, :3] = base[None] + a * dec[None]
    X[:, 3], X[:, 4] = 5.0, 1.0
    d["X"] = X
    C = build_clim(d)
    r = relax(C, d)
    assert np.abs(r - X[:, :3, OUT_K]).max() < 0.5, np.abs(r - X[:, :3, OUT_K]).max()
    F = features(C, d)
    assert F.shape == (n, 27 + 27 + 9 + 1 + 7) and np.isfinite(F).all()
    d["year"] = rng.integers(1991, 2020, n).astype(np.int16)
    assert np.array_equal(features(C, d), F)                                 # year inputs off = old features exactly
    F2 = features(C, d, "lin_mls")
    assert F2.shape == (n, 73) and np.array_equal(F2[:, :71], F)
    Fl = features(C, d, time_feat="lst")                                    # lst: only the 2 hour columns change
    assert np.array_equal(Fl[:, :69], F[:, :69]) and np.allclose(Fl[:, 69], np.sin(2 * np.pi * ((d["lon"] / 15.0) % 24) / 24), atol=1e-5)
    d1 = {k: v[:2].copy() for k, v in d.items() if k != "year"}
    d1["lon"][:] = (-90.0, 0.0); d1["hour"][:] = (0, 18)                    # 00 UTC at 90 W = 18 UTC at 0 E = 18 h local
    f1 = features(C, d1, time_feat="lst")
    assert np.allclose(f1[0, 69:], f1[1, 69:], atol=1e-5)
    assert set(np.unique(F2[:, 72])) <= {0.0, 1.0} and (F2[d["year"] >= 2005, 72] == 1).all() and (F2[d["year"] < 2004, 72] == 0).all()
    # --t-from: T clim from the later years only, U / V clim unchanged, pre-split T targets masked
    d["year"] = np.where(np.arange(n) < n // 2, 1995, 2010).astype(np.int16)
    d["X"] = X.copy(); d["X"][d["year"] < 2005, 0] += 10.0                # an era step in T only
    C0 = build_clim(d)
    Ct, keep = t_from_mask(C0, d, 2005)
    assert np.array_equal(Ct[:, :, 1:], C0[:, :, 1:]) and keep.sum() == n - n // 2
    assert np.nanmax(np.abs(Ct[:, :, 0] - build_clim({k: v[keep] for k, v in d.items()})[:, :, 0])) == 0
    d["X"] = X
    W = ridge((F - F.mean(0)) / (F.std(0) + 1e-6), (X[:, :3, OUT_K] - r).reshape(n, -1))
    assert np.isfinite(W).all()
    # predict() rebuilds a saved net (with and without dropout) and gives the train_net outputs
    import tempfile, torch
    fm, fs = F.mean(0), F.std(0) + 1e-6
    Fn = ((F - fm) / fs).astype(np.float32)
    Rn = (X[:, :3, OUT_K] - r).reshape(n, -1).astype(np.float32)
    rs = np.ones(Rn.shape[1])
    for dp in (0.0, 0.1):
        net, mu, sd, _ = train_net(Fn, Rn, Fn, Rn, 1, 0, 1, width=16, depth=2, log=lambda s: None, dropout=dp)
        with tempfile.TemporaryDirectory() as td:
            pt = os.path.join(td, "t.pt")
            torch.save({"state": net.state_dict(), "fm": fm, "fs": fs, "rs": rs, "clim": C, "dropout": dp}, pt)
            _, mu2, sd2 = predict(pt, d, threads=1)
        assert np.allclose(mu2.reshape(n, -1), r.reshape(n, -1) + mu, atol=1e-3), dp
        assert np.allclose(sd2.reshape(n, -1), sd, atol=1e-4), dp
    # s1.46: lst3 adds 4 hour columns after the lst pair (first harmonic unchanged); tide head trains and reloads
    F3 = features(C, d, time_feat="lst3")
    assert F3.shape[1] == F.shape[1] + 4 and np.array_equal(F3[:, :71], Fl[:, :71])
    assert np.allclose(F3[:, 71], np.sin(4 * np.pi * ((d["lon"] / 15.0) % 24) / 24), atol=1e-5)
    fm3, fs3 = F3.mean(0), F3.std(0) + 1e-6
    Fn3 = ((F3 - fm3) / fs3).astype(np.float32)
    for tf, Fx, mx, sx in (("lst3", Fn3, fm3, fs3), ("lst", ((Fl - Fl.mean(0)) / (Fl.std(0) + 1e-6)).astype(np.float32),
                                                       Fl.mean(0), Fl.std(0) + 1e-6)):
        net, mu, sd, _ = train_net(Fx, Rn, Fx, Rn, 1, 0, 1, width=16, depth=2, log=lambda s: None, tide_rank=4, time_feat=tf)
        with tempfile.TemporaryDirectory() as td:
            pt = os.path.join(td, "t.pt")
            torch.save({"state": net.state_dict(), "fm": mx, "fs": sx, "rs": rs, "clim": C, "dropout": 0.0,
                        "time_feat": tf, "tide_rank": 4}, pt)
            _, mu2, sd2 = predict(pt, d, threads=1)
        assert np.allclose(mu2.reshape(n, -1), r.reshape(n, -1) + mu, atol=1e-3), tf
        assert np.allclose(sd2.reshape(n, -1), sd, atol=1e-4), tf
    print("f1a_train selftest ok")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cache", default="data/kit/v3/f1a/cache")
    ap.add_argument("--tag", default=None)
    ap.add_argument("--train", nargs=2, type=int, default=[1991, 1998])
    ap.add_argument("--check", nargs=2, type=int, default=[1999, 2002])
    ap.add_argument("--epochs", type=int, default=12)
    ap.add_argument("--width", type=int, default=512)
    ap.add_argument("--depth", type=int, default=3)
    ap.add_argument("--threads", type=int, default=4)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--lr", type=float, default=1e-3)
    ap.add_argument("--wd", type=float, default=1e-4)
    ap.add_argument("--year-feat", default="none", choices=YEAR_FEATS, help="time inputs (none = the old 71 features)")
    ap.add_argument("--dropout", type=float, default=0.0, help="hidden-layer dropout (0 = none, the old layout)")
    ap.add_argument("--t-from", type=int, default=None, help="opt-in: T clim / targets from train years >= this only (winds use all)")
    ap.add_argument("--t-from-uv-above", type=float, default=None,
                    help="with --t-from: also mask U / V targets above this height (m) before --t-from (default: winds use all years)")
    ap.add_argument("--time-feat", default="utc", choices=TIME_FEATS,
                    help="opt-in lst: local solar time sin / cos in place of the UTC hour (the net then runs at any hour)")
    ap.add_argument("--tide-rank", type=int, default=0,
                    help="opt-in (s1.46): rank of the lat-conditioned tidal head on the mean (0 = none, the old net); needs lst / lst3")
    ap.add_argument("--test", action="store_true")
    a = ap.parse_args()
    if a.tide_rank and a.time_feat == "utc":
        sys.exit("--tide-rank needs --time-feat lst or lst3")
    selftest()
    if a.test:
        return
    if a.t_from_uv_above is not None and a.t_from is None:
        sys.exit("--t-from-uv-above needs --t-from")
    if max(a.train[1], a.check[1]) > 2021:
        sys.exit("F1a train / check years must be <= 2021 (DEV 2022-23 is a separate scoring step)")
    out_json = f"data/kit/v3/f1a/{a.tag}.json"
    out_pt = f"models/global/f1a/{a.tag}.pt"
    if not a.tag or os.path.exists(out_json) or os.path.exists(out_pt):
        sys.exit("give a new --tag")
    t0 = time.time()
    tr, ytr = load(a.cache, a.train)
    ck, yck = load(a.cache, a.check)
    print(f"train years {ytr} ({len(tr['lat'])} cols), check years {yck} ({len(ck['lat'])} cols)", flush=True)
    C = build_clim(tr)
    keep_t = None
    if a.t_from is not None:
        C, keep_t = t_from_mask(C, tr, a.t_from)
    res = {"train_years": ytr, "check_years": yck, "n_train": len(tr["lat"]), "n_check": len(ck["lat"])}
    Rtr = tr["X"][:, :3, OUT_K] - relax(C, tr)
    if keep_t is not None:
        Rtr[~keep_t, 0] = np.nan
        res["t_from"] = a.t_from
        if a.t_from_uv_above is not None:
            hi = Z[OUT_K] > a.t_from_uv_above
            Rtr[np.ix_(~keep_t, [1, 2], hi)] = np.nan
            res["t_from_uv_above"] = a.t_from_uv_above
    Rck = ck["X"][:, :3, OUT_K] - relax(C, ck)
    rx_ck = relax(C, ck)
    sd_r = np.sqrt(np.nanmean(Rtr ** 2, 0))                                # (3, 21)
    Ftr, Fck = features(C, tr, a.year_feat, a.time_feat), features(C, ck, a.year_feat, a.time_feat)
    fm, fs = Ftr.mean(0), Ftr.std(0) + 1e-6
    Ftr, Fck = (Ftr - fm) / fs, (Fck - fm) / fs
    yck_t = ck["X"][:, :3, OUT_K]
    res["relax"] = report(rx_ck, sd_r, yck_t)
    q = Rtr.shape[1] * Rtr.shape[2]
    W = ridge(Ftr, Rtr.reshape(len(Rtr), q))
    pr_tr = (np.c_[Ftr, np.ones(len(Ftr))] @ W).reshape(Rtr.shape)
    sd_g = np.sqrt(np.nanmean((Rtr - pr_tr) ** 2, 0))
    pr = (np.c_[Fck, np.ones(len(Fck))] @ W).reshape(Rck.shape)
    res["ridge"] = report(rx_ck + pr, sd_g, yck_t)
    print(f"bars done {time.time() - t0:.0f} s", flush=True)
    rs = np.nanstd(Rtr, 0).reshape(-1) + 1e-6                               # per-output scale for the net
    net, mu, sd, hist = train_net(Ftr, (Rtr.reshape(len(Rtr), q) / rs).astype(np.float32), Fck,
                                  (Rck.reshape(len(Rck), q) / rs).astype(np.float32), a.epochs, a.seed, a.threads,
                                  a.width, a.depth, lr=a.lr, log=lambda s: print(s, flush=True), wd=a.wd,
                                  dropout=a.dropout, tide_rank=a.tide_rank, time_feat=a.time_feat)
    res["net"] = report(rx_ck + (mu * rs).reshape(Rck.shape), (sd * rs).reshape(Rck.shape), yck_t)
    res["hist"] = hist
    for nm in ("relax", "ridge", "net"):
        print(nm + ": " + "  ".join(f"{v} " + " ".join(f"{b} {x[0]:.2f}/{x[1]:.2f}" for b, x in r.items())
                                    for v, r in res[nm].items()), flush=True)
    os.makedirs(os.path.dirname(out_json), exist_ok=True); os.makedirs(os.path.dirname(out_pt), exist_ok=True)
    import torch
    torch.save({"state": net.state_dict(), "fm": fm, "fs": fs, "rs": rs, "clim": C, "width": a.width, "depth": a.depth, "dropout": a.dropout, "year_feat": a.year_feat, "time_feat": a.time_feat, "tide_rank": a.tide_rank, "args": vars(a),
                "train_years": ytr, "note": "F1a upper net, residual from relax (api method); smoke unless train covers 1991-2019"}, out_pt)
    with open(out_json, "w") as f:
        json.dump(res, f, indent=1)
    print(f"wrote {out_json}, {out_pt} ({time.time() - t0:.0f} s)")


if __name__ == "__main__":
    main()
