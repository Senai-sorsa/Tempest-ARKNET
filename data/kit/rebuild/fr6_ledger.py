"""FR-6 (Fixing-realism R2-S1 + R1-S1): scale ledger for sub-grid wind (GX21) + Dryden turbulence in flight paths.

Perfect-node test on raw BUFR sondes (gx21_raw_t: u, v, T on 10 m, 2017-19, years <= 2021 only): the "model" sees the
sonde only at the 44 model heights (linear between them, as the flight path does), then adds the sub-grid layers of each
variant. Truth = the raw sonde itself. Score = vector shear |dV| over dz = 50 / 100 / 250 m, quantiles p50 / p90 / p99 in
the bands 0-1, 1-5, 5-12, 12-18 km (pair midpoint), ratio model / truth, only where both truth points are finite.

Dryden as the flight engine calls it by default (dz 2 m, exact_ar, exact_n2, bl_floor0, z0 0.03, h_pbl 1200 m), turbulence
only (no 1-cos gust), sampled at the 10 m points. Ledger variants: GX21 off below h_pbl, or Dryden high-passed at
lambda_c (FFT on the 2 m grid). Nothing here changes a default; read-only on the data.

  fr6_ledger.py run --years 2017,2018 --n 300 --tag dev [--brk JSON] [--seed 0]
  fr6_ledger.py selfcheck
"""
import argparse
import glob
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path[:0] = [HERE, ROOT]
import gx21_subgrid as gx  # noqa: E402
import gx21_raw_refit as rr  # noqa: E402
from tempest_arknet import subgrid as sg  # noqa: E402
from tempest_weather.flight import dryden  # noqa: E402

DIR = os.path.join(HERE, "gx21_raw_t")
DZS = (50, 100, 250)
ZB = ((0, 1000), (1000, 5000), (5000, 12000), (12000, 18000))
Q = (0.5, 0.9, 0.99)
H_PBL = 1200.0
BRK = [[3.1, 1.5, 1500, 0.134, 0.6], [2.8, 1.5, 400, 0.047, 0.6], [3.1, 1.2, 800, 0.248, 0.4]]   # FR-3 early (fit 2017)


def load(years, n, rng):
    """-> X (N, 3, NF) with every model height finite (u, v, T), chosen at random from the given years."""
    xs = []
    for f in sorted(glob.glob(os.path.join(DIR, "*.npz"))):
        d = np.load(f); X = d["X"]
        if X.shape[1] != 3:
            raise ValueError(f"{f}: needs u, v, T (extract --with-t)")
        keep = np.isin(d["year"], years) & np.isfinite(X[:, :, gx.NODE_IDX]).all((1, 2))
        xs.append(X[keep])
    X = np.concatenate(xs)
    return X[rng.choice(len(X), min(n, len(X)), replace=False)] if n else X


def dryden_10m(U, V, T, seed, lam_c=None, l_blend=None):
    """Dryden u, v turbulence (engine defaults) on gx.FINE; lam_c (m): remove wavelengths > lam_c (high-pass) on the 2 m grid."""
    f = dryden.synthesize(gx.H, U, V, T, dz=2.0, seed=seed, run_id=0, exact_ar=True, exact_n2=True, bl_floor0=True, z_top=float(gx.H[-1]), l_blend=l_blend)
    out = []
    for c in ("u_turb", "v_turb"):
        x = f[c]
        if lam_c:
            k = np.fft.rfftfreq(x.shape[1], d=2.0); F = np.fft.rfft(x, axis=1); F[:, k < 1.0 / lam_c] = 0
            x = np.fft.irfft(F, n=x.shape[1], axis=1)
        out.append(np.stack([np.interp(gx.FINE, f["z"], r) for r in x]))
    return out


def shear_q(u, v):
    """-> {(dz, band): (p50, p90, p99)} of |dV| over dz on gx.FINE (pairs with both ends finite)."""
    res = {}
    for dz in DZS:
        k = dz // 10; du = u[:, k:] - u[:, :-k]; dv = v[:, k:] - v[:, :-k]; s = np.hypot(du, dv)
        mid = 0.5 * (gx.FINE[k:] + gx.FINE[:-k])
        for b in ZB:
            x = s[:, (mid > b[0]) & (mid <= b[1])].ravel(); x = x[np.isfinite(x)]
            res[dz, b] = np.quantile(x, Q) if len(x) > 100 else np.full(3, np.nan)
    return res


def variants(brk, lam_list):
    v = {"V0 nodes": (None, 0, None, False), "V1 nodes+Dryden (flight default)": (None, 1, None, False),
         "V2 GX21-ship+Dryden": ("ship", 1, None, False), "V3 GX21-ship off<h_pbl+Dryden": ("ship", 1, None, True),
         "V9 GX21-raw alone": ("raw", 0, None, False), "V5 GX21-raw+Dryden": ("raw", 1, None, False),
         "V6 GX21-raw off<h_pbl+Dryden": ("raw", 1, None, True)}
    for lam in lam_list:
        v[f"V4 GX21-ship+Dryden-hp{lam:g}"] = ("ship", 1, lam, False)
        v[f"V7 GX21-raw+Dryden-hp{lam:g}"] = ("raw", 1, lam, False)
    return v


def rule(r):
    """FR-6 pass (set before the run): 5-12 and 12-18 km, every dz: p50, p90 in [0.9, 1.1], p99 in [0.85, 1.15];
    0-1 km, every dz: p50 / p90 / p99 in [0.9, 1.15]."""
    bad = []
    for (dz, b), x in r.items():
        if b[0] >= 5000:
            lo, hi = np.array([0.9, 0.9, 0.85]), np.array([1.1, 1.1, 1.15])
        elif b == (0, 1000):
            lo, hi = np.full(3, 0.9), np.full(3, 1.15)
        else:
            continue
        if not (np.all(x >= lo) and np.all(x <= hi)):
            bad.append(f"{dz}m {b[0] // 1000}-{b[1] // 1000}km")
    return bad


def run(a):
    rng = np.random.default_rng(a.seed)
    X = load([int(y) for y in a.years.split(",")], a.n, rng)
    brk = json.loads(a.brk) if a.brk else BRK
    lams = [float(x) for x in a.lam.split(",")]
    print(f"FR-6 ledger, tag {a.tag}: years {a.years}, flights {len(X)}, seed {a.seed}, brk {brk}, lam_c {lams}, l_blend {a.l_blend}")
    u, v, T = X[:, 0], X[:, 1], X[:, 2]
    nu, nv, nT = (x[:, gx.NODE_IDX] for x in (u, v, T))
    Gu, Gv = gx.node_interp(u), gx.node_interp(v)
    tru = shear_q(u, v)
    n = len(X)
    sub = {"ship": [sg.draw(n, np.random.default_rng([a.seed, 61, i])) for i in (0, 1)],
           "raw": [rr.delta2(brk, n, np.random.default_rng([a.seed, 62, i]), True) for i in (0, 1)]}
    lb = None if a.l_blend is None else (a.l_blend if a.l_blend == "pbl" else float(a.l_blend))
    dry = {None: dryden_10m(nu, nv, nT, a.seed, None, lb)}
    for lam in lams:
        dry[lam] = dryden_10m(nu, nv, nT, a.seed, lam, lb)
    below = gx.FINE < H_PBL
    out = {}
    for name, (kind, dr, lam, cut) in variants(brk, lams).items():
        mu, mv = Gu.copy(), Gv.copy()
        if kind:
            du, dv = (s.copy() for s in sub[kind])
            if cut:
                du[:, below] = 0; dv[:, below] = 0
            mu += du; mv += dv
        if dr:
            mu += dry[lam][0]; mv += dry[lam][1]
        mu[~np.isfinite(u)] = np.nan; mv[~np.isfinite(v)] = np.nan
        m = shear_q(mu, mv)
        r = {key: m[key] / tru[key] for key in tru}
        bad = rule(r); out[name] = (r, bad)
        print(f"\n{name}: {'PASS' if not bad else 'FAIL ' + ', '.join(bad)}")
        for b in ZB:
            print(f"  {b[0] / 1000:g}-{b[1] / 1000:g} km  " + "  ".join(f"dz{dz}: " + "/".join(f"{x:.2f}" for x in r[dz, b]) for dz in DZS))
    print("\ntruth p50/p90/p99 (m/s): " + "; ".join(f"{b[0] // 1000}-{b[1] // 1000}km dz50 " + "/".join(f"{x:.2f}" for x in tru[50, b]) for b in ZB))
    print("passing:", [k for k, (_, bad) in out.items() if not bad] or "none")


def _check():
    rng = np.random.default_rng(0)
    n = 4; X = np.zeros((n, 3, gx.NF)); X[:, 2] = 288 - 0.0065 * gx.FINE
    X[:, 0] = np.sin(gx.FINE / 3000.0) * 10
    Gu = gx.node_interp(X[:, 0]); assert np.allclose(Gu[:, gx.NODE_IDX], X[:, 0][:, gx.NODE_IDX])
    q = shear_q(X[:, 0], X[:, 1]); assert np.all(np.isfinite(q[50, (0, 1000)]))
    a = dryden_10m(X[:, 0][:, gx.NODE_IDX], X[:, 1][:, gx.NODE_IDX], X[:, 2][:, gx.NODE_IDX], 0)
    b = dryden_10m(X[:, 0][:, gx.NODE_IDX], X[:, 1][:, gx.NODE_IDX], X[:, 2][:, gx.NODE_IDX], 0, 20.0)
    assert a[0].shape == (n, gx.NF) and np.std(b[0]) < np.std(a[0])                 # high-pass removes variance
    assert rule({(50, (0, 1000)): np.array([1.0, 1.0, 1.0]), (50, (5000, 12000)): np.array([1.0, 1.12, 1.0])}) == ["50m 5-12km"]
    print("fr6_ledger self-check ok")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = ap.add_subparsers(dest="cmd", required=True)
    r = s.add_parser("run"); r.add_argument("--years", default="2017,2018"); r.add_argument("--n", type=int, default=300)
    r.add_argument("--tag", required=True); r.add_argument("--brk", default=None); r.add_argument("--seed", type=int, default=0)
    r.add_argument("--lam", default="20,50"); r.add_argument("--l-blend", default=None)   # FR-8 R2-S4: "pbl" or a height in m
    s.add_parser("selfcheck")
    a = ap.parse_args()
    _check() if a.cmd == "selfcheck" else run(a)
