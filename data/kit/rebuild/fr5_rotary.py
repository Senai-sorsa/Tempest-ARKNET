"""FR-5 (Fixing-realism.md R1-S4, 2026-12-11): rotary (polarised) u-v GX21 sub-grid draws. Opt-in, new; nothing reads it.

    python data/kit/rebuild/fr5_rotary.py judge --tag T [--fit-years 2017,2018] [--brk JSON]
    python data/kit/rebuild/fr5_rotary.py selfcheck

GX21 draws u and v independently (rotary share 0.5). Here w = u' + i v' is drawn from one complex spectral series whose
clockwise-with-height (negative vertical wavenumber) energy share f is fitted per band x hemisphere on raw BUFR sub-grid
residuals (data/kit/rebuild/gx21_raw, raw minus 44-node interpolation). Same |k| spectrum and total variance as GX21.
Rule (FINISHING_PLAN FR-5, set before the run): fit 2017-18, judge 2019; per band |share model - truth| <= 0.05 and
|corr(u', v') model - truth| <= 0.05; vs independent GX21: D ratio 30-500 m in [0.98, 1.02], increment kurtosis at
30 and 100 m in [0.95, 1.05].
"""
import argparse
import glob
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gx21_subgrid as gx  # noqa: E402
import gx21_raw_refit as rr  # noqa: E402

DIR = os.path.join(HERE, "gx21_raw")
BRK = [[3.1, 1.5, 1500.0, 0.134, 0.6], [2.8, 1.5, 400.0, 0.047, 0.6], [3.1, 1.2, 800.0, 0.248, 0.4]]  # early FR-3 fit
KMIN, KMAX = 1 / 1000.0, 1 / 100.0            # wavelengths 100-1000 m
MIN_HEMI = 100


def load():
    fs = sorted(glob.glob(os.path.join(DIR, "*.npz")))
    d = [np.load(f) for f in fs]
    X = np.concatenate([z["X"][:, :2] for z in d]).astype(float)
    lat, year = (np.concatenate([z[k] for z in d]) for k in ("lat", "year"))
    if year.max() > rr.LAST_YEAR:
        raise SystemExit("data after 2021 found; not used")
    return X, lat, year


def rotary(R, band):
    """pooled clockwise-with-height energy share at 100-1000 m wavelengths of residual R (n, 2, NF) in band; rows with
    any gap in the band are dropped. Returns share, n used."""
    a, b = band
    m = (gx.FINE >= a) & (gx.FINE < b)
    w = R[:, 0, m] + 1j * R[:, 1, m]
    w = w[np.isfinite(w).all(1)]
    if len(w) == 0:
        return np.nan, 0
    L = w.shape[1]
    w = w - w.mean(1, keepdims=True)
    W = np.fft.fft(w * np.hanning(L)[None], axis=1)
    k = np.fft.fftfreq(L, d=10.0)
    sel = (np.abs(k) >= KMIN) & (np.abs(k) <= KMAX)
    e = np.abs(W[:, sel]) ** 2
    return float(e[:, k[sel] < 0].sum() / e.sum()), len(w)


def uv_corr_sig(R, band, rng, nb=300):
    """u'-v' correlation and its flight-bootstrap SE; returns rho if |rho| > 2 SE else 0 (noise is not fitted)."""
    a, b = band
    m = (gx.FINE >= a) & (gx.FINE < b)
    u, v = R[:, 0, m], R[:, 1, m]
    ok = np.isfinite(u) & np.isfinite(v)
    u, v = np.where(ok, u, 0.0), np.where(ok, v, 0.0)
    n_ = ok.sum(1).astype(float)
    S = np.stack([n_, u.sum(1), v.sum(1), (u * u).sum(1), (v * v).sum(1), (u * v).sum(1)], 1)

    def r_of(t):
        nn, su, sv, suu, svv, suv = t
        cu, cv = suu / nn - (su / nn) ** 2, svv / nn - (sv / nn) ** 2
        return (suv / nn - su * sv / nn ** 2) / np.sqrt(cu * cv)
    r = r_of(S.sum(0))
    bs = [r_of(S[rng.integers(0, len(S), len(S))].sum(0)) for _ in range(nb)]
    se = float(np.std(bs))
    return (float(r) if abs(r) > 2 * se else 0.0), float(r), se


def uv_corr(R, band):
    a, b = band
    m = (gx.FINE >= a) & (gx.FINE < b)
    u, v = R[:, 0, m].ravel(), R[:, 1, m].ravel()
    ok = np.isfinite(u) & np.isfinite(v)
    return float(np.corrcoef(u[ok], v[ok])[0, 1])


def complex_unit(bs, bl, lb, n, f, rng):
    """n complex unit draws on FINE, |k| spectrum as rr.spectral2; clockwise (k < 0) energy share f."""
    N = 4096
    k = np.fft.fftfreq(N, d=10.0)
    ak = np.abs(k)
    kb = 1.0 / lb
    a = np.zeros(N)
    nz = ak > 0
    a[nz] = np.where(ak[nz] <= kb, ak[nz] ** (-(bl + 1) / 2), kb ** (-(bl + 1) / 2) * (ak[nz] / kb) ** (-(bs + 1) / 2))
    pol = np.where(k < 0, np.sqrt(2 * f), np.sqrt(2 * (1 - f)))
    z = (rng.standard_normal((n, N)) + 1j * rng.standard_normal((n, N))) * a * pol
    return np.fft.ifft(z, axis=1)[:, :gx.NF]


_SCALE = {}


def scale(bs, bl, lb):
    """per-component sd of rr.spectral2 / of complex_unit(f=0.5): keeps GX21's total variance."""
    key = (bs, bl, lb)
    if key not in _SCALE:
        r = np.random.default_rng(123)
        a = rr.spectral2(bs, bl, lb, 8000, r)
        c = complex_unit(bs, bl, lb, 8000, 0.5, r).real
        _SCALE[key] = float(np.std(a - gx.node_interp(a)) / np.std(c - gx.node_interp(c)))   # sub-grid (node-removed) sd
    return _SCALE[key]


def delta_rot(brk, fshare, n, rng, patchy=True, rho=None, patch_seed=None):
    """(n, 2, NF) sub-grid delta. fshare: (n, 3) clockwise share per flight x band (input share, see calib); None =
    independent u, v (GX21). rho: (n, 3) u'-v' correlation (v' = rho u' + sqrt(1 - rho^2) v'). patch_seed: the same
    lognormal patchiness for every arm (common random numbers)."""
    prng = np.random.default_rng(patch_seed) if patch_seed is not None else rng
    d = np.zeros((n, 2, gx.NF))
    for b, (bs, bl, lb, amp, s) in enumerate(brk):
        if fshare is None:
            w = np.stack([rr.spectral2(bs, bl, lb, n, rng), rr.spectral2(bs, bl, lb, n, rng)], 1)
        else:
            c = np.zeros((n, gx.NF), complex)
            for f in np.unique(fshare[:, b]):
                i = fshare[:, b] == f
                c[i] = complex_unit(bs, bl, lb, int(i.sum()), float(f), rng) * scale(bs, bl, lb)
            w = np.stack([c.real, c.imag], 1)
        if rho is not None:
            r = rho[:, b][:, None]
            w = np.stack([w[:, 0], r * w[:, 0] + np.sqrt(1 - r ** 2) * w[:, 1]], 1)
        w = (w - gx.node_interp(w)) * amp
        if patchy and s > 0:
            w = w * np.exp(s * prng.standard_normal((n, 1, len(gx.H) - 1)) - s * s)[..., gx.SEG]
        sel = gx.BAND_OF_SEG[gx.SEG] == b
        d[:, :, sel] = w[:, :, sel]
    return d


def calib(brk, rng):
    """per band: slope k of measured sub-grid share vs input share (node removal dilutes polarisation); input share
    for a target t is 0.5 + (t - 0.5) / k."""
    out = []
    for b, band in enumerate(gx.BANDS):
        d = delta_rot(brk, np.full((400, 3), 0.9), 400, rng, patchy=False)
        out.append((rotary(d, band)[0] - 0.5) / 0.4)
    return out


def kurt_incr(R, band, s):
    a, b = band
    k = s // 10
    dx = (R[..., k:] - R[..., :-k])[..., (gx.FINE[:-k] >= a) & (gx.FINE[:-k] + s <= b)].ravel()
    dx = dx[np.isfinite(dx)]
    return float(np.mean(dx ** 4) / np.mean(dx ** 2) ** 2)


def judge(a):
    brk = json.loads(a.brk) if a.brk else BRK
    rng = np.random.default_rng(a.seed)
    X, lat, year = load()
    R = X - gx.node_interp(X)
    fy = [int(y) for y in a.fit_years.split(",")]
    fi, ji = np.isin(year, fy), ~np.isin(year, fy)
    hemi = np.where(lat < 0, 1, 0)
    print(f"[{a.tag}] fit {fi.sum()} flights ({a.fit_years}; SH {int((hemi[fi] == 1).sum())}), judge {ji.sum()} (SH {int((hemi[ji] == 1).sum())})")
    share = {}
    for b, band in enumerate(gx.BANDS):
        pooled, _ = rotary(R[fi], band)
        for h in (0, 1):
            sh, n = rotary(R[fi & (hemi == h)], band)
            share[(b, h)] = sh if n >= MIN_HEMI else pooled
        print(f"  fit band {band}: clockwise share NH {share[(b, 0)]:.3f} SH {share[(b, 1)]:.3f} (pooled {pooled:.3f})")
    rho = {}
    for b, band in enumerate(gx.BANDS):
        for h in (0, 1):
            g = fi & (hemi == h)
            rho[(b, h)], r_raw, se = uv_corr_sig(R[g] if g.sum() >= MIN_HEMI else R[fi], band, rng)
            print(f"  fit rho band {b} hemi {h}: {r_raw:+.3f} +- {se:.3f} -> {rho[(b, h)]:+.3f}")
    k = calib(brk, rng)
    fin = {key: float(np.clip(0.5 + (v - 0.5) / k[key[0]], 0.02, 0.98)) for key, v in share.items()}
    print("  calib slope " + " ".join(f"{x:.3f}" for x in k) + " | rho " + json.dumps({f"{q[0]}{q[1]}": round(v, 3) for q, v in rho.items()}))
    nj = int(ji.sum())
    fsh = np.array([[fin[(b, h)] for b in range(3)] for h in hemi[ji]])
    rh = np.array([[rho[(b, h)] for b in range(3)] for h in hemi[ji]])
    d_rot = delta_rot(brk, np.repeat(fsh, 3, 0), 3 * nj, rng, rho=np.repeat(rh, 3, 0), patch_seed=a.seed + 99)
    d_ind = delta_rot(brk, None, 3 * nj, rng, patch_seed=a.seed + 99)   # 3 draws per judge flight
    # invariance check (D, kurtosis) on patchiness-free fields: the common lognormal patch cancels in the rot/indep ratio
    # exactly in expectation, but its 4th moment makes the patchy ratio swing 0.7-1.2 between seeds (null test)
    n3 = 3 * nj
    fsh3, rh3 = np.repeat(fsh, 3, 0), np.repeat(rh, 3, 0)
    g_rot = delta_rot(brk, fsh3, n3, rng, patchy=False, rho=rh3)
    g_ind = delta_rot(brk, None, n3, rng, patchy=False)
    nanm = np.repeat(~np.isfinite(R[ji]), 3, 0)
    d_rot[nanm], d_ind[nanm] = np.nan, np.nan                       # same coverage as the truth
    ok = True
    for b, band in enumerate(gx.BANDS):
        groups = [("all", np.ones(nj, bool))] + [(nm, hemi[ji] == h) for nm, h in (("NH", 0), ("SH", 1)) if (hemi[ji] == h).sum() >= MIN_HEMI]
        for nm, g in groups:
            g3 = np.repeat(g, 3)
            t, _ = rotary(R[ji][g], band)
            mr, _ = rotary(d_rot[g3], band)
            mi, _ = rotary(d_ind[g3], band)
            ct, cr, ci = uv_corr(R[ji][g], band), uv_corr(d_rot[g3], band), uv_corr(d_ind[g3], band)
            good = abs(mr - t) <= 0.05 and abs(cr - ct) <= 0.05
            ok &= good
            print(f"  band {band[0] // 1000:>2}-{band[1] // 1000:>2} km {nm}: cw share truth {t:.3f} rot {mr:.3f} indep {mi:.3f} | "
                  f"corr(u',v') truth {ct:+.3f} rot {cr:+.3f} indep {ci:+.3f}  {'ok' if good else 'out'}")
        dr = rr.sfun(g_rot, rr.DZS, band) / rr.sfun(g_ind, rr.DZS, band)
        kr = [kurt_incr(g_rot, band, s) / kurt_incr(g_ind, band, s) for s in (30, 100)]
        good = bool(np.all((dr >= 0.98) & (dr <= 1.02)) and all(0.95 <= x <= 1.05 for x in kr))
        ok &= good
        print(f"    rot/indep D ratio {' '.join(f'{x:.3f}' for x in dr)} | kurtosis ratio 30 m {kr[0]:.3f} 100 m {kr[1]:.3f}  {'ok' if good else 'out'}")
    print(f"[{a.tag}] rule: {'PASS' if ok else 'FAIL'}  shares {json.dumps({f'{k[0]}{k[1]}': round(v, 3) for k, v in share.items()})}")


def _check():
    rng = np.random.default_rng(0)
    for f in (0.2, 0.5, 0.8):
        c = complex_unit(2.0, 1.5, 600.0, 200, f, rng)
        R = np.stack([c.real, c.imag], 1)
        sh, _ = rotary(R, (2000, 10000))
        assert abs(sh - f) < 0.03, (f, sh)
    ang = gx.FINE / 300.0                                            # a vector turning clockwise with height
    R = np.stack([np.cos(-ang), np.sin(-ang)])[None].repeat(3, 0)
    assert rotary(R, (2000, 10000))[0] > 0.95
    s = scale(2.0, 1.5, 600.0)
    r = np.random.default_rng(5)
    v1 = np.var(rr.spectral2(2.0, 1.5, 600.0, 1000, r))
    v2 = np.var((complex_unit(2.0, 1.5, 600.0, 1000, 0.8, r) * s).real) + np.var((complex_unit(2.0, 1.5, 600.0, 1000, 0.8, r) * s).imag)
    assert abs(v2 / (2 * v1) - 1) < 0.08, v2 / (2 * v1)                # total variance kept for f != 0.5
    R2 = rng.standard_normal((300, 2, gx.NF))
    R2[:, 1] = 0.3 * R2[:, 0] + np.sqrt(1 - 0.09) * R2[:, 1]
    assert abs(uv_corr_sig(R2, (2000, 10000), rng)[0] - 0.3) < 0.02 and uv_corr_sig(rng.standard_normal((300, 2, gx.NF)), (2000, 10000), rng)[0] == 0.0
    d = delta_rot(BRK, np.full((4, 3), 0.7), 4, rng)
    assert np.allclose(d[..., gx.NODE_IDX], 0, atol=1e-12)
    print("self-check ok")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    j = sub.add_parser("judge")
    j.add_argument("--tag", required=True)
    j.add_argument("--fit-years", default="2017,2018")
    j.add_argument("--brk", default=None)
    j.add_argument("--seed", type=int, default=0)
    sub.add_parser("selfcheck")
    a = p.parse_args()
    judge(a) if a.cmd == "judge" else _check()
