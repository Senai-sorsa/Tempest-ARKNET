"""FR-4 (Fixing-realism.md R1-S3 + R7-S2, 2026-12-11): state-aware GX21 sub-grid amplitude. Opt-in, new; nothing reads it.

    python data/kit/rebuild/fr4_cond_amp.py judge --tag T [--brk "[[bs,bl,lb,amp,s],...]"]
    python data/kit/rebuild/fr4_cond_amp.py selfcheck

Data: gx21_raw_refit.py extract --with-t -> data/kit/rebuild/gx21_raw_t/*.npz (u, v, T on the 10 m FINE grid, years <= 2021).
Layer = node segment (the unit GX21 patchiness already acts on; spec said 500 m, segments are 100-1000 m).
obs  = log rms of the sub-grid residual (raw minus its 44-node interpolation, u and v pooled) in the segment.
pred = OLS of obs on segment dummies (the stationary baseline) + the sonde's own resolved state from the node
       interpolation: log N2, log |dV/dz|, log Ri, z - z_trop (WMO, R7-S2), its Gaussian bump, above-trop flag,
       speed / profile max, |lat|, season (hemisphere-folded).
Rule (FINISHING_PLAN FR-4, set before the run): fit 2017-18, judge 2019 and leave-station-block-out CV (5 blocks);
PASS when Spearman rho(pred, obs) > 0.3 on both and the +-1 km tropopause D ratio (model/truth, mean over 30-100 m)
is in [0.9, 1.1]. Also printed: the segment-only baseline rho and within-segment rho (the real gain), and the
stationary arm's tropopause ratio for reference.
"""
import argparse
import glob
import json
import os
import sys
import zlib

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gx21_subgrid as gx  # noqa: E402
import gx21_raw_refit as rr  # noqa: E402

DIR = os.path.join(HERE, "gx21_raw_t")
G0, CP = 9.80665, 1004.0
NSEG = len(gx.H) - 1
LO, HI = gx.H[:-1], gx.H[1:]
MID = 0.5 * (LO + HI)
# early wider-grid broken fit (gx21_raw_early_brk2.log, fit 2017); override with --brk once the final FR-3 fit exists
BRK = [[3.1, 1.5, 1500.0, 0.134, 0.6], [2.8, 1.5, 400.0, 0.047, 0.6], [3.1, 1.2, 800.0, 0.248, 0.4]]


def load():
    fs = sorted(glob.glob(os.path.join(DIR, "*.npz")))
    if not fs:
        raise SystemExit(f"no files in {DIR}")
    d = [np.load(f) for f in fs]
    X = np.concatenate([z["X"] for z in d]).astype(float)
    if X.shape[1] != 3:
        raise SystemExit("need (u, v, T): run extract --with-t")
    meta = {k: np.concatenate([z[k] for z in d]) for k in ("lat", "year", "month", "sid")}
    if meta["year"].max() > rr.LAST_YEAR:
        raise SystemExit("data after 2021 found; not used")
    return X, meta


def tropopause(T):
    """WMO lapse-rate tropopause (m) on FINE per row: lowest z > 5 km with lapse < 2 K/km there and averaged over the
    next 2 km. NaN when none."""
    lapse = -np.diff(T, axis=1) / 10.0 * 1000.0                       # K/km at FINE[:-1] midpoints
    k2 = 200                                                         # 2 km in 10 m steps
    c = np.nancumsum(np.nan_to_num(lapse), axis=1)
    avg = np.full_like(lapse, np.nan)
    avg[:, :-k2] = (c[:, k2:] - c[:, :-k2]) / k2
    ok = (lapse < 2.0) & (avg < 2.0) & (gx.FINE[None, :-1] > 5000.0)
    zt = np.where(ok.any(1), gx.FINE[np.argmax(ok, 1)], np.nan)
    return zt


def features(X, meta):
    """per flight x segment: obs log rms residual (NaN when < 80 % covered), design matrix (no segment dummies)."""
    G = gx.node_interp(X)
    R = X[:, :2] - G[:, :2]
    n = len(X)
    obs = np.full((n, NSEG), np.nan)
    for s in range(NSEG):
        m = gx.SEG == s
        r = R[:, :, m]
        cov = np.isfinite(r).all(1).mean(1)
        rms = np.sqrt(np.nanmean(r ** 2, axis=(1, 2)))
        obs[:, s] = np.where((cov >= 0.8) & (rms > 0), np.log(np.maximum(rms, 1e-6)), np.nan)
    Gn = G[:, :, gx.NODE_IDX]                                        # node values (n, 3, 44)
    dz = np.diff(gx.H)
    du, dv, dT = (np.diff(Gn[:, i], axis=1) / dz for i in range(3))
    Tm = 0.5 * (Gn[:, 2, 1:] + Gn[:, 2, :-1])
    N2 = G0 / Tm * (dT + G0 / CP)
    S = np.hypot(du, dv)
    spd = np.hypot(Gn[:, 0], Gn[:, 1])
    spm = 0.5 * (spd[:, 1:] + spd[:, :-1]) / np.maximum(np.nanmax(spd, 1, keepdims=True), 1.0)
    zt = tropopause(G[:, 2])
    dzt = np.clip((MID[None] - np.nan_to_num(zt, nan=11000.0)[:, None]) / 1000.0, -6, 6)
    lat = np.abs(meta["lat"])[:, None] * np.ones((1, NSEG)) / 90.0
    mon = np.where(meta["lat"] < 0, (meta["month"] + 6 - 1) % 12 + 1, meta["month"])   # fold SH seasons
    ph = 2 * np.pi * (mon - 1) / 12.0
    F = np.stack([np.log(np.clip(N2, 1e-6, None)), np.log(np.clip(S, 1e-4, None)),
                  np.log(np.clip(N2, 1e-6, None) / np.clip(S, 1e-4, None) ** 2), dzt, np.exp(-dzt ** 2),
                  (dzt > 0).astype(float), spm, lat,
                  np.cos(ph)[:, None] * np.ones((1, NSEG)), np.sin(ph)[:, None] * np.ones((1, NSEG))], -1)
    return obs, F, zt


def design(F, state=True):
    n = F.shape[0]
    D = np.broadcast_to(np.eye(NSEG), (n, NSEG, NSEG))              # segment dummies = stationary baseline
    return np.concatenate([D, F], -1) if state else D


def ols(F, obs, state=True):
    A = design(F, state).reshape(-1, NSEG + (F.shape[-1] if state else 0))
    y = obs.reshape(-1)
    ok = np.isfinite(y) & np.isfinite(A).all(1)
    beta, *_ = np.linalg.lstsq(A[ok], y[ok], rcond=None)
    return beta


def predict(beta, F, state=True):
    return design(F, state) @ beta


def spearman(a, b):
    ok = np.isfinite(a) & np.isfinite(b)
    ra, rb = (np.argsort(np.argsort(x[ok])).astype(float) for x in (a, b))
    return float(np.corrcoef(ra, rb)[0, 1])


def within(a, b):
    """rho of anomalies from each segment's mean: the ranking the stationary baseline cannot give."""
    am, bm = a - np.nanmean(np.where(np.isfinite(b), a, np.nan), 0), b - np.nanmean(b, 0)
    return spearman(am, bm)


def tropo_ratio(Y, zt, mult, brk, rng, half=1000.0):
    """D ratio model/truth, mean over dz 30, 50, 100 m, pairs inside +-half m of each flight's own tropopause (half=inf: all)."""
    G = gx.node_interp(Y[:, :2])
    d = np.stack([rr.delta2([q[:4] + [0.0] for q in brk], len(Y), rng, False) for _ in range(2)], 1)
    M = G + d * mult[:, None][..., gx.SEG]
    out = []
    for s in (30, 50, 100):
        k = s // 10
        win = np.abs(gx.FINE[None, :-k] + s / 2 - zt[:, None]) <= half
        dt = (Y[:, :2, k:] - Y[:, :2, :-k]) ** 2
        dm = (M[:, :, k:] - M[:, :, :-k]) ** 2
        w = win[:, None] & np.isfinite(dt) & np.isfinite(dm)   # profile tops: NaN in truth or model
        out.append(float(dm[w].mean() / dt[w].mean()))
    return float(np.mean(out)), out


def multiplier(pred, obs_fit_pred, band_s, rng):
    """per flight x segment amplitude factor: exp(pred - c_b) normalised so mean m^2 = 1 per band on the fit set
    (marginal band variance kept), times leftover lognormal patchiness sqrt(s^2 - var(pred anomaly))."""
    m = np.ones_like(pred)
    for b in range(3):
        sel = gx.BAND_OF_SEG == b
        pf = obs_fit_pred[:, sel]
        c = 0.5 * np.log(np.nanmean(np.exp(2 * (pf - np.nanmean(pf, 0)))))
        an = pred[:, sel] - np.nanmean(pf, 0)
        s_left = np.sqrt(max(band_s[b] ** 2 - float(np.nanvar(pf - np.nanmean(pf, 0))), 0.0))
        m[:, sel] = np.exp(an - c + s_left * rng.standard_normal(an.shape) - s_left ** 2)
    return np.nan_to_num(m, nan=1.0)


def judge(a):
    brk = json.loads(a.brk) if a.brk else BRK
    rng = np.random.default_rng(a.seed)
    X, meta = load()
    obs, F, zt = features(X, meta)
    fit_y = [int(y) for y in a.fit_years.split(",")]
    fi, ji = np.isin(meta["year"], fit_y), ~np.isin(meta["year"], fit_y)
    print(f"[{a.tag}] {fi.sum()} fit flights ({a.fit_years}), {ji.sum()} judge; tropopause found {np.isfinite(zt).mean():.2f}")
    beta, beta0 = ols(F[fi], obs[fi]), ols(F[fi], obs[fi], False)
    pj, p0 = predict(beta, F[ji]), predict(beta0, F[ji], False)
    r_t, r_t0, w_t = spearman(pj, obs[ji]), spearman(p0, obs[ji]), within(pj, obs[ji])
    print(f"  time split: rho {r_t:.3f} (segment-only {r_t0:.3f}), within-segment rho {w_t:.3f}")
    blk = np.array([zlib.crc32(str(s).encode()) % 5 for s in meta["sid"]])   # repeatable station blocks
    pc = np.full_like(obs, np.nan)
    for k in range(5):
        tr, te = fi & (blk != k), fi & (blk == k)
        pc[te] = predict(ols(F[tr], obs[tr]), F[te])
    r_c, w_c = spearman(pc[fi], obs[fi]), within(pc[fi], obs[fi])
    print(f"  station-block CV: rho {r_c:.3f}, within-segment rho {w_c:.3f}")
    names = ["logN2", "logS", "logRi", "z-ztrop", "trop bump", "above trop", "speed/max", "|lat|", "cos season", "sin season"]
    print("  coef " + ", ".join(f"{n} {b:+.3f}" for n, b in zip(names, beta[NSEG:])))
    sel = ji & np.isfinite(zt)
    band_s = [q[4] for q in brk]
    m_c = multiplier(predict(beta, F[sel]), predict(beta, F[fi]), band_s, rng)
    m_s = np.exp(np.array(band_s)[gx.BAND_OF_SEG][None] * rng.standard_normal((sel.sum(), NSEG)) - np.array(band_s)[gx.BAND_OF_SEG][None] ** 2)
    tr_c, tc = tropo_ratio(X[sel], zt[sel], m_c, brk, rng)
    tr_s, ts = tropo_ratio(X[sel], zt[sel], m_s, brk, rng)
    print(f"  tropopause +-1 km D ratio: cond {tr_c:.3f} ({', '.join(f'{x:.3f}' for x in tc)}), "
          f"stationary {tr_s:.3f} ({', '.join(f'{x:.3f}' for x in ts)})")
    ok = r_t > 0.3 and r_c > 0.3 and 0.9 <= tr_c <= 1.1
    print(f"[{a.tag}] rule: {'PASS' if ok else 'FAIL'}" + ("  (note: segment-only baseline alone > 0.3)" if r_t0 > 0.3 else ""))


def export(a):
    """0oe: the ship-path constants of the time-split fit (tempest_arknet/subgrid.py FR4_*): coef (10), K_SEG (per-segment fit
    mean of F.coef), per-band c and var of the fit anomaly; plus the judge-year D ratio over the whole column and per band
    (cond vs stationary) so a default flip sees more than the +-1 km tropopause window."""
    brk = json.loads(a.brk) if a.brk else BRK
    rng = np.random.default_rng(a.seed)
    X, meta = load()
    obs, F, zt = features(X, meta)
    fit_y = [int(y) for y in a.fit_years.split(",")]
    fi, ji = np.isin(meta["year"], fit_y), ~np.isin(meta["year"], fit_y)
    coef = ols(F[fi], obs[fi])[NSEG:]
    lin = F[fi] @ coef
    kseg = np.nanmean(lin, 0)
    an = lin - kseg
    c = [float(0.5 * np.log(np.nanmean(np.exp(2 * an[:, gx.BAND_OF_SEG == b])))) for b in range(3)]
    var = [float(np.nanvar(an[:, gx.BAND_OF_SEG == b])) for b in range(3)]
    out = dict(coef=[round(float(x), 5) for x in coef], kseg=[round(float(x), 5) for x in kseg], c=[round(x, 5) for x in c], var=[round(x, 5) for x in var])
    print("FR4_CONST " + json.dumps(out))
    sel = ji & np.isfinite(zt)
    band_s = [q[4] for q in brk]
    m_c = multiplier(predict(ols(F[fi], obs[fi]), F[sel]), predict(ols(F[fi], obs[fi]), F[fi]), band_s, rng)
    m_s = np.exp(np.array(band_s)[gx.BAND_OF_SEG][None] * rng.standard_normal((sel.sum(), NSEG)) - np.array(band_s)[gx.BAND_OF_SEG][None] ** 2)
    for nm, m in (("cond", m_c), ("stationary", m_s)):
        r_all, parts = tropo_ratio(X[sel], np.full(sel.sum(), 9000.0), m, brk, rng, half=np.inf)
        bands = []
        for lo, hi in ((0, 2000), (2000, 10000), (10000, 18000)):
            mid = 0.5 * (lo + hi)
            bands.append(tropo_ratio(X[sel], np.full(sel.sum(), mid), m, brk, rng, half=0.5 * (hi - lo))[0])
        print(f"[{a.tag}] whole-column D ratio {nm} {r_all:.3f} ({', '.join(f'{x:.3f}' for x in parts)}); per band " + ", ".join(f"{x:.3f}" for x in bands))


def _check():
    rng = np.random.default_rng(0)
    T = 288.0 - 0.0065 * gx.FINE
    T = np.where(gx.FINE > 11000, 288.0 - 0.0065 * 11000, T)[None]
    zt = tropopause(T)
    assert abs(zt[0] - 11000) <= 20, zt
    n = 400
    Z = rng.standard_normal((n, NSEG)) + np.arange(NSEG)[None] * 0.1
    F = np.stack([Z, rng.standard_normal((n, NSEG))], -1)
    obs = 0.8 * F[..., 0] + 0.05 * rng.standard_normal((n, NSEG))
    b = ols(F, obs)
    assert abs(b[NSEG] - 0.8) < 0.02 and abs(b[NSEG + 1]) < 0.02, b[NSEG:]
    assert within(predict(b, F), obs) > 0.9 and spearman(np.arange(5.0), np.arange(5.0) ** 2) > 0.999
    m = multiplier(predict(b, F), predict(b, F), [0.6, 0.6, 0.4], rng)
    for k in range(3):
        assert abs(np.mean(m[:, gx.BAND_OF_SEG == k] ** 2) - 1) < 0.15, k
    print("self-check ok")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    j = sub.add_parser("judge")
    j.add_argument("--tag", required=True)
    j.add_argument("--fit-years", default="2017,2018")
    j.add_argument("--brk", default=None, help="JSON per-band [bs, bl, lb, amp, s] from the final FR-3 fit")
    j.add_argument("--seed", type=int, default=0)
    e = sub.add_parser("export")
    e.add_argument("--tag", required=True)
    e.add_argument("--fit-years", default="2017,2018")
    e.add_argument("--brk", default=None)
    e.add_argument("--seed", type=int, default=0)
    sub.add_parser("selfcheck")
    a = p.parse_args()
    {"judge": judge, "export": export}.get(a.cmd, lambda a: _check())(a)
