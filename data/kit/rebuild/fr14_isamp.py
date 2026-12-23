"""FR-14 / R10-S1: importance sampling of the max-q load proxy with the existing Sobol batch (read-only kit check, no model change).

Proxy = FR-0 metric 9: max over the 8-14 km layers of rho * V^2 * |dV/dz| (V layer mean, vector shear).
IS = mean shift mu of the latent normals behind the first k Sobol columns; 200 plain pilot members set the direction (mean latent of the pilot top 10 %),
1 800 members are drawn from N(mu, I); all 2 000 carry the exact mixture likelihood ratio phi(z) / (0.1 phi(z) + 0.9 phi(z - mu)) (<= 10).
Reference = plain n 20 000. Variants (shift length a x k) chosen on the 2022 cases, scored once on the 2023 cases. Pass rule: FINISHING_PLAN FR-14.
"""
import argparse
import os
import sys

import numpy as np
from scipy.special import ndtr

sys.path.insert(0, os.getcwd())                          # run from the repo root, like the other kit scripts

N_REF, N, N_PILOT, TOP, MIX = 20000, 2000, 200, 0.10, 0.9
CASES = {2022: [("Cape Canaveral", 28.49, -80.58, "2022-01-20T12:00Z"), ("Vandenberg", 34.74, -120.57, "2022-02-10T12:00Z"), ("Wallops", 37.84, -75.48, "2022-03-10T12:00Z")],
         2023: [("Cape Canaveral", 28.49, -80.58, "2023-01-20T12:00Z"), ("Vandenberg", 34.74, -120.57, "2023-02-10T12:00Z"), ("Wallops", 37.84, -75.48, "2023-03-10T12:00Z")]}
VARIANTS = [(a, k) for k in (6, 12) for a in (1.0, 1.5, 2.0, 2.5)]
KMAX = 12


def proxy(b):
    """batch -> (N,) max over 8-14 km layers of rho V^2 |dV/dz| (SI units, Pa / s)."""
    z = np.asarray(b["z"], float)
    dz = np.diff(z)
    lay = (z[:-1] >= 8000.0) & (z[1:] <= 14000.0)
    u, v, rho = b["u"], b["v"], b["rho"]
    shear = np.hypot(np.diff(u, axis=1), np.diff(v, axis=1)) / dz[None]
    um, vm, rm = 0.5 * (u[:, 1:] + u[:, :-1]), 0.5 * (v[:, 1:] + v[:, :-1]), 0.5 * (rho[:, 1:] + rho[:, :-1])
    return (rm * (um ** 2 + vm ** 2) * shear)[:, lay].max(1)


def wquantile(x, w, q):
    o = np.argsort(x)
    c = np.cumsum(w[o])
    return float(x[o][np.searchsorted(c, q * c[-1])])


def mixture_weight(zk, mu):
    """exact LR of N(0, I) against the 0.1 N(0, I) + 0.9 N(mu, I) mixture (bounded by 1 / (1 - MIX))."""
    r = np.exp(zk @ mu - 0.5 * mu @ mu)                 # phi(z - mu) / phi(z)
    return 1.0 / ((1 - MIX) + MIX * r)


def draw_is(eng, a, k, rng, run_id):
    zp = rng.standard_normal((N_PILOT, KMAX))
    pp = proxy(eng.sample_sobol(ndtr(zp), run_id=run_id))
    top = pp >= np.quantile(pp, 1 - TOP)
    d = zp[top, :k].mean(0)
    mu = np.zeros(KMAX)
    mu[:k] = a * d / max(np.linalg.norm(d), 1e-9)
    n2 = N - N_PILOT
    z2 = rng.standard_normal((n2, KMAX))
    m = rng.random(n2) < MIX                           # mixture draw: 90 % shifted, 10 % plain
    z2[m] += mu
    p2 = proxy(eng.sample_sobol(ndtr(z2), run_id=run_id + 10_000))
    z = np.vstack([zp, z2])
    w = np.concatenate([np.ones(N_PILOT), mixture_weight(z2, mu)])   # pilot members are plain draws: weight 1
    return np.concatenate([pp, p2]), w


def engine(lat, lon, when, elev=10.0, n_pool=1024):
    """the regional engine refuses these sites: build its pool from the global generator (api.global_atmosphere) instead."""
    import pandas as pd
    from tempest_arknet import api
    from tempest_weather import _core
    from tempest_weather.flight import TempestFlightSimEngine
    df, _ = api.global_atmosphere(lat, lon, pd.Timestamp(when), n=n_pool, seed=0, elevation=elev)
    H = [int(h) for h in _core.HEIGHTS]
    atm = {c: df[[f"{c}_{h}" for h in H]].to_numpy(np.float64) for c in ("u", "v", "T", "RH")}
    atm.update({c: df[c].to_numpy(np.float64) for c in ("t2m", "sp", "rh2m")})
    return TempestFlightSimEngine(atm=atm, info={"elevation_m": elev})


def case_eval(name, lat, lon, when, variants, reps):
    eng = engine(lat, lon, when)
    ref = proxy(eng.sample_sobol(ndtr(np.random.default_rng(7).standard_normal((N_REF, KMAX))), run_id=999_999))
    r99 = float(np.quantile(ref, 0.99))
    rb = np.random.default_rng(8)
    boot = np.array([np.quantile(ref[rb.integers(0, N_REF, N_REF)], 0.99) for _ in range(400)])
    lo, hi = np.quantile(boot, [0.025, 0.975])
    plain = np.array([np.quantile(proxy(eng.sample_sobol(ndtr(np.random.default_rng([1, r]).standard_normal((N, KMAX))), run_id=r)), [0.99, 0.999])
                      for r in range(reps)])
    print(f"{name} {when}: ref p99 {r99:.4g} CI [{lo:.4g}, {hi:.4g}] sd {boot.std():.3g}; p99.9 {np.quantile(ref, 0.999):.4g}; "
          f"plain n {N} p99 mean {plain[:, 0].mean():.4g} sd {plain[:, 0].std():.3g}", flush=True)
    out = {}
    for a, k in variants:
        q = []
        for r in range(reps):
            x, w = draw_is(eng, a, k, np.random.default_rng([2, r]), 20_000 + r)
            q.append((wquantile(x, w, 0.99), wquantile(x, w, 0.999)))
        q = np.array(q)
        ok = bool(lo <= q[:, 0].mean() <= hi and q[:, 0].std() <= plain[:, 0].std())
        out[(a, k)] = (ok, q[:, 0].std() / plain[:, 0].std(), abs(q[:, 0].mean() - r99) / max(hi - lo, 1e-12))
        print(f"  a {a:3.1f} k {k:2d}: IS p99 mean {q[:, 0].mean():.4g} sd {q[:, 0].std():.3g} (sd / plain-2000 {out[(a, k)][1]:.2f}, "
              f"sd / ref-20000 boot {q[:, 0].std() / boot.std():.2f}); p99.9 mean {q[:, 1].mean():.4g} -> {'PASS' if ok else 'FAIL'}", flush=True)
    return out


def run(a):
    sel = {}
    for c in CASES[2022]:
        for v, r in case_eval(*c, VARIANTS, a.reps).items():
            sel.setdefault(v, []).append(r)
    best = min(sel, key=lambda v: (not all(r[0] for r in sel[v]), max(r[1] for r in sel[v])))
    print(f"chosen on 2022: a {best[0]} k {best[1]} (all pass {all(r[0] for r in sel[best])}, worst sd ratio {max(r[1] for r in sel[best]):.2f})", flush=True)
    res = [case_eval(*c, [best], a.reps)[best][0] for c in CASES[2023]]
    print(f"verdict (2023, every case): {'PASS' if all(res) else 'FAIL'} {res}", flush=True)


def _check():
    rng = np.random.default_rng(0)
    # weights are exact: E_mix[w f(z)] = E_0[f(z)] for f = 1{z0 > 2.5}
    mu = np.zeros(KMAX)
    mu[0] = 2.0
    z = rng.standard_normal((400000, KMAX))
    z[rng.random(len(z)) < MIX] += mu
    w = mixture_weight(z, mu)
    est = np.mean(w * (z[:, 0] > 2.5))
    assert abs(est - (1 - ndtr(2.5))) < 3e-4, est
    assert w.max() <= 1 / (1 - MIX) + 1e-9
    x = np.arange(1000.0)
    assert abs(wquantile(x, np.ones(1000), 0.99) - 990) <= 1
    b = {"z": np.array([7000.0, 9000.0, 11000.0, 15000.0]), "u": np.array([[0.0, 10.0, 30.0, 0.0]]), "v": np.zeros((1, 4)), "rho": np.ones((1, 4))}
    assert abs(proxy(b)[0] - 20.0 ** 2 * 0.01) < 1e-9, proxy(b)          # only the 9-11 km layer is inside 8-14 km
    print("self-check ok")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["check", "run"])
    ap.add_argument("--reps", type=int, default=30)
    a = ap.parse_args()
    _check() if a.cmd == "check" else run(a)
