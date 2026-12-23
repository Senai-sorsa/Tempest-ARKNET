"""FR-10 / R1-S5: temperature sub-grid T' coupled to the sub-grid wind (gravity-wave polarisation), read-only harness.

Perfect-node test on raw BUFR sondes (gx21_raw_t, u v T on the 10 m grid): model = sonde at the 44 heights, linear, plus
GX21-raw u', v' (tempest_arknet.subgrid PARAMS_RAW) plus T'. T' per band b:
    T' = a_b * (T N / g) * [c * Hz(u'_phi) + sqrt(1 - c^2) * Hz(u2'_phi)],   phi ~ U(0, pi) per profile-band,
Hz = Hilbert transform in z (quadrature, the hydrostatic GW polarisation), then node-zeroed (T' = 0 at every model height);
u2' is an independent draw of the same spectrum. a_b is fitted so rms(T') matches the truth residual rms; c is fitted so the
mean per profile-band max-over-phi |corr(T', Hz(u'_phi))| matches truth (the same statistic, same bias, on both sides).
Fit years / judge years are arguments (dev: fit 2017, judge 2018; final: fit 2017-18, judge 2019).
Scores per band 0-2 / 2-10 / 10-18 km: T structure function D_T at dz 50/100/250 (10/30 reported, sensor-noise dominated),
share of Ri < 0.25 on 50 m layers, density change vs straight-line T (hydrostatic, same surface p).

    python -E -P -W ignore data/kit/rebuild/fr10_tsub.py run --fit 2017 --judge 2018 --tag dev
    python -E -P -W ignore data/kit/rebuild/fr10_tsub.py selfcheck
"""
import argparse
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path[:0] = [HERE, ROOT]
import fr6_ledger as fl  # noqa: E402
import gx21_subgrid as gx  # noqa: E402
from tempest_arknet import subgrid as sg  # noqa: E402

G, RD, GAMMA = 9.80665, 287.05, 0.0098
DZS = (10, 30, 50, 100, 250); PASS_DZ = (50, 100, 250)
BAND = np.array([next(i for i, (a, b) in enumerate(gx.BANDS) if a <= z < b or (i == 2 and z == b)) for z in gx.FINE])
PHIS = np.radians(np.arange(0, 180, 10))


def hilbert_z(x):
    F = np.fft.rfft(x, axis=-1); F[..., 1:] *= -1j; F[..., 0] = 0
    if x.shape[-1] % 2 == 0:
        F[..., -1] = 0
    return np.fft.irfft(F, n=x.shape[-1], axis=-1)


def nz(x):
    """Node-zero along the last axis (x - linear interp of x at the model heights)."""
    return x - gx.node_interp(x)


def fill(x):
    """NaN gaps -> linear interp (for the Hilbert step only; stats keep the NaN mask)."""
    out = x.copy(); i = np.arange(x.shape[-1])
    for r in out.reshape(-1, x.shape[-1]):
        ok = np.isfinite(r)
        if ok.sum() >= 2 and not ok.all():
            r[~ok] = np.interp(i[~ok], i[ok], r[ok])
    return out


def nt_scale(Tn):
    """T N / g on the fine grid from the straight-line node T (N^2 floored at 1e-5 s^-2)."""
    dT = np.gradient(Tn, gx.FINE, axis=-1)
    n2 = np.maximum(G / Tn * (dT + GAMMA), 1e-5)
    return Tn * np.sqrt(n2) / G


def proj(u, v, phi):
    return u * np.cos(phi)[..., None] + v * np.sin(phi)[..., None]


def maxcorr(tp, up, vp):
    """Per profile and band: max over phi of |corr(T', Hz(u'_phi))| on finite points -> (n, 3)."""
    hu, hv = nz(hilbert_z(fill(up))), nz(hilbert_z(fill(vp)))   # node-zeroed like T'
    out = np.full((len(tp), 3), np.nan)
    for b in range(3):
        sel = BAND == b
        t = tp[:, sel]; ok = np.isfinite(t) & np.isfinite(up[:, sel])
        best = np.zeros(len(tp))
        for ph in PHIS:
            h = np.cos(ph) * hu[:, sel] + np.sin(ph) * hv[:, sel]
            for i in range(len(tp)):
                k = ok[i]
                if k.sum() > 50:
                    best[i] = max(best[i], abs(np.corrcoef(t[i, k], h[i, k])[0, 1]))
        out[:, b] = np.where(ok.sum(1) > 50, best, np.nan)
    return out


def unit(x, sel):
    return x / np.sqrt(np.mean(x[:, sel] ** 2))


def sheet(u, v, Tn):
    """Sheet series: node-zeroed T whose N^2 anomaly follows the local shear-squared anomaly (stable where sheared)."""
    s2 = np.gradient(u, gx.FINE, axis=-1) ** 2 + np.gradient(v, gx.FINE, axis=-1) ** 2
    x = s2 - gx.node_interp(s2)
    return nz(np.cumsum(x, -1) * 10.0 * Tn / G)


def tprime(u1, v1, Tn, a, c, rng, above_m=0.0, w=None, uv=None, tbeta=None):
    """Model T' (n, NF) from the drawn sub-grid wind u1, v1, an independent draw for the incoherent part, node T.
    w (3,) set: the coherent part is the shear-sheet series of the full model wind uv = (u, v) instead of the GW Hilbert term."""
    n = len(u1); d2 = sg.draw(n, rng, sg.PARAMS_RAW); d3 = sg.draw(n, rng, sg.PARAMS_RAW)
    phi = rng.uniform(0, np.pi, (n, 3))
    sc = nt_scale(Tn); out = np.zeros_like(u1)
    sh = sheet(uv[0], uv[1], Tn) if w is not None else None
    for b in range(3):
        sel = BAND == b
        if w is not None:
            if tbeta is not None and tbeta[b] is not None:     # own small-scale slope for the incoherent T part
                p = sg.PARAMS_RAW[b]; d2 = d2.copy(); d2[:, sel] = nz(sg._spectral(tbeta[b], n, rng, p[1], p[2]))[:, sel]
                inc = unit(sc * d2, sel)
            else:
                inc = unit(sc * nz(hilbert_z(proj(d2, d3, phi[:, b]))), sel)
            out[:, sel] = (a[b] * (w[b] * unit(sh, sel) + np.sqrt(1 - w[b] ** 2) * inc))[:, sel]
            continue
        coh = nz(hilbert_z(proj(u1, v1, phi[:, b])))
        inc = nz(hilbert_z(proj(d2, d3, phi[:, b])))
        out[:, sel] = (a[b] * sc * (c[b] * coh + np.sqrt(1 - c[b] ** 2) * inc))[:, sel]
    out[:, gx.FINE < above_m] = 0.0
    return out


def d_t(T):
    """T structure function per band and dz -> (3, len(DZS))."""
    r = np.zeros((3, len(DZS)))
    for j, dz in enumerate(DZS):
        k = dz // 10; d = (T[:, k:] - T[:, :-k]) ** 2; zb = BAND[:-k]
        for b in range(3):
            r[b, j] = np.nanmean(d[:, zb == b])
    return r


def ri_share(u, v, T):
    k = 5; dz = 50.0
    du, dv, dT = (x[:, k:] - x[:, :-k] for x in (u, v, T)); Tm = 0.5 * (T[:, k:] + T[:, :-k])
    n2 = G / Tm * (dT / dz + GAMMA); s2 = (du ** 2 + dv ** 2) / dz ** 2
    ri = n2 / np.maximum(s2, 1e-8); zb = BAND[:-k]; ok = np.isfinite(ri)
    return np.array([np.mean(ri[ok & (zb == b)[None]] < 0.25) for b in range(3)])


def rho_change(Tl, Tm):
    """p99 |rho(Tm)/rho(Tl) - 1| with hydrostatic p from the same surface pressure."""
    dz = 10.0
    lp = lambda T: -np.cumsum(G / (RD * T), -1) * dz
    r = np.exp(lp(Tm) - lp(Tl)) * Tl / Tm - 1
    return float(np.nanquantile(np.abs(r), 0.99))


def resid(X):
    return X - gx.node_interp(X)


def model(X, a, c, seed, above_m=0.0, w=None, tbeta=None):
    rng = np.random.default_rng([seed, 105]); n = len(X)
    nodes = gx.node_interp(X)
    u1 = sg.draw(n, rng, sg.PARAMS_RAW); v1 = sg.draw(n, rng, sg.PARAMS_RAW)
    uv = (nodes[:, 0] + u1, nodes[:, 1] + v1)
    tp = tprime(u1, v1, nodes[:, 2], a, c, rng, above_m, w, uv, tbeta) if a is not None else np.zeros_like(u1)
    return nodes[:, 0] + u1, nodes[:, 1] + v1, nodes[:, 2] + tp, (u1, v1, tp)


def fit(X, seed, cgrid=(0.0, 0.25, 0.5, 0.75, 1.0)):
    R = resid(X); tm = np.nanmean(maxcorr(R[:, 2], R[:, 0], R[:, 1]), 0)
    rms_t = np.array([np.sqrt(np.nanmean(R[:, 2][:, BAND == b] ** 2)) for b in range(3)])
    best = None
    for cv in cgrid:
        c = np.full(3, cv); _, _, _, (u1, v1, tp) = model(X, np.ones(3), c, seed)
        a = rms_t / np.array([np.sqrt(np.mean(tp[:, BAND == b] ** 2)) for b in range(3)])
        mc = np.nanmean(maxcorr(tp, u1, v1), 0)
        best = [(cv, mc)] if best is None else best + [(cv, mc)]
    mcs = np.array([m for _, m in best]); cg = np.array(cgrid)
    c = np.array([np.interp(tm[b], mcs[:, b], cg) if np.all(np.diff(mcs[:, b]) > 0) else cg[np.argmin(np.abs(mcs[:, b] - tm[b]))]
                  for b in range(3)])
    _, _, _, (u1, v1, tp) = model(X, np.ones(3), c, seed)
    a = rms_t / np.array([np.sqrt(np.mean(tp[:, BAND == b] ** 2)) for b in range(3)])
    return a, c, tm, mcs, rms_t


def fit_sheet(X, seed, rms_t, wgrid=(0.0, 0.3, 0.5, 0.7, 0.8, 0.85, 0.9, 0.95), joint=False, tbeta=None):
    """w per band matching the fit-set Ri<0.25 share (a = truth residual rms, since the sheet mix is unit-rms)."""
    tr = ri_share(*X.transpose(1, 0, 2)); tdt = d_t(X[:, 2]); got = []; loss = []
    jd = [DZS.index(d) for d in PASS_DZ]
    for wv in wgrid:
        u, v, T, _ = model(X, rms_t, None, seed, 0.0, np.full(3, wv), tbeta); ri = ri_share(u, v, T); got.append(ri)
        dt = d_t(T) / tdt
        loss.append([max(np.abs(np.log(dt[b, jd])).max() / np.log(1.1), abs(np.log(ri[b] / tr[b])) / np.log(1.2)) if joint
                     else abs(ri[b] - tr[b]) for b in range(3)])
    got = np.array(got); wg = np.array(wgrid); loss = np.array(loss)
    w = wg[np.argmin(loss, 0)]
    fit_sheet.loss = loss.min(0)
    return w, tr, got


def run(a):
    rng = np.random.default_rng(a.seed)
    Xf = fl.load([int(y) for y in a.fit.split(",")], a.nfit, rng); Xj = fl.load([int(y) for y in a.judge.split(",")], a.n, rng)
    print(f"fit {a.fit}: {len(Xf)} sondes; judge {a.judge}: {len(Xj)} sondes", flush=True)
    A, C, tm, mcs, rms_t = fit(Xf, a.seed)
    print(f"truth T' rms per band {np.round(rms_t, 3)} K; truth max-corr {np.round(tm, 3)}; model max-corr by c grid\n{np.round(mcs, 3)}")
    print(f"fitted a {np.round(A, 3)}  c {np.round(C, 3)}", flush=True)
    tr_dt = d_t(Xj[:, 2]); tr_ri = ri_share(*Xj.transpose(1, 0, 2))
    Rj = resid(Xj); print(f"judge truth max-corr {np.round(np.nanmean(maxcorr(Rj[:, 2], Rj[:, 0], Rj[:, 1]), 0), 3)}")
    arms = {"lineT": (None, None, 0.0), "indep_c0": (A, np.zeros(3), 0.0), "coupled": (A, C, 0.0), "coupled_above2k": (A, C, 2000.0)}
    TB = None
    if a.tbeta:
        tdt = d_t(Xf[:, 2]); jd = [DZS.index(d) for d in PASS_DZ]; TB = [None, None, None]
        for b in a.tbeta_bands:
            best = None
            for bt in a.tbeta:
                tb = [None, None, None]; tb[b] = bt
                _, _, T, _ = model(Xf, rms_t, None, a.seed, 0.0, np.full(3, 0.5), tb)
                l = np.abs(np.log(d_t(T)[b, jd] / tdt[b, jd])).max(); print(f"  tbeta band {b} beta {bt}: max|log D_T ratio| {l:.3f}")
                best = (l, bt) if best is None or l < best[0] else best
            TB[b] = best[1]
        print(f"fitted tbeta {TB}", flush=True)
    if a.sheet and a.tbeta2d:                         # band-3 slope and sheet weight fitted together (joint loss)
        best = None
        for bt in a.tbeta2d:
            tb = list(TB) if TB else [None, None, None]; tb[2] = bt
            Wb, _, _ = fit_sheet(Xf, a.seed, rms_t, joint=True, tbeta=tb); l = fit_sheet.loss[2]
            print(f"  2d band 2 beta {bt}: w {Wb[2]} loss {l:.3f}", flush=True)
            best = (l, bt) if best is None or l < best[0] else best
        TB = list(TB) if TB else [None, None, None]; TB[2] = best[1]; print(f"fitted tbeta (2d) {TB}", flush=True)
    if a.sheet:
        W, trf, got = fit_sheet(Xf, a.seed, rms_t, joint=a.joint, tbeta=TB)
        print(f"sheet: fit Ri<0.25 truth {np.round(trf, 3)}; by w grid {np.round(got, 3).tolist()}; fitted w {W}", flush=True)
        arms = {"lineT": arms["lineT"], "sheet": (rms_t, None, 0.0, W, TB), "sheet_above2k": (rms_t, None, 2000.0, W, TB)}
    if a.cfix is not None:
        arms["coupled_cfix"] = (A, np.full(3, a.cfix), 0.0)
    for name, arm in arms.items():
        aa, cc, ab = arm[:3]; ww = arm[3] if len(arm) > 3 else None; tb = arm[4] if len(arm) > 4 else None
        for sd in (a.seed, a.seed + 1):
            u, v, T, _ = model(Xj, aa, cc, sd, ab, ww, tb)
            r_dt = d_t(T) / tr_dt; r_ri = ri_share(u, v, T) / tr_ri
            rho = rho_change(gx.node_interp(Xj)[:, 2], T)
            okb = [bool(np.all((r_dt[b, [DZS.index(d) for d in PASS_DZ]] >= 0.9) & (r_dt[b, [DZS.index(d) for d in PASS_DZ]] <= 1.1))
                        and 0.8 <= r_ri[b] <= 1.2) for b in range(3)]
            print(f"{name:16s} seed {sd}  D_T ratio dz {DZS}: " + " | ".join(" ".join(f"{x:.2f}" for x in r_dt[b]) for b in range(3))
                  + f"  Ri<0.25 share ratio {np.round(r_ri, 2)} (truth {np.round(tr_ri, 3)})  rho p99 {100 * rho:.3f} %"
                  + f"  band pass {okb}  {'PASS' if all(okb) and rho < 0.005 else 'FAIL'}", flush=True)


def _check():
    x = np.sin(np.linspace(0, 40 * np.pi, 1800, endpoint=False))[None]
    h = hilbert_z(x); assert np.allclose(h, -np.cos(np.linspace(0, 40 * np.pi, 1800, endpoint=False)), atol=1e-6)
    r = np.random.default_rng(0).standard_normal((2, gx.NF)); assert np.allclose(nz(r)[:, gx.NODE_IDX], 0)
    T = np.full((3, gx.NF), 250.0); assert rho_change(T, T) == 0.0
    rng = np.random.default_rng(1); n = 40
    u1, v1 = sg.draw(n, rng, sg.PARAMS_RAW), sg.draw(n, rng, sg.PARAMS_RAW)
    Tn = np.tile(288.0 - 0.0065 * gx.FINE, (n, 1))
    tp1 = tprime(u1, v1, Tn, np.ones(3), np.ones(3), np.random.default_rng(2))
    tp0 = tprime(u1, v1, Tn, np.ones(3), np.zeros(3), np.random.default_rng(2))
    assert np.allclose(tp1[:, gx.NODE_IDX], 0) and np.allclose(tp0[:, gx.NODE_IDX], 0)
    m1, m0 = np.nanmean(maxcorr(tp1, u1, v1), 0), np.nanmean(maxcorr(tp0, u1, v1), 0)
    assert np.all(m1 > 0.9) and np.all(m0 < m1 - 0.3), (m1, m0)
    uv = (np.cumsum(u1, -1), v1)
    ts = tprime(u1, v1, Tn, np.ones(3), None, np.random.default_rng(2), 0.0, np.ones(3), uv)
    assert np.allclose(ts[:, gx.NODE_IDX], 0) and all(abs(np.sqrt(np.mean(ts[:, BAND == b] ** 2)) - 1) < 1e-9 for b in range(3))
    print("fr10_tsub self-check ok")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); sp = ap.add_subparsers(dest="cmd", required=True)
    r = sp.add_parser("run"); r.add_argument("--fit", default="2017"); r.add_argument("--judge", default="2018")
    r.add_argument("--n", type=int, default=300); r.add_argument("--nfit", type=int, default=300)
    r.add_argument("--seed", type=int, default=0); r.add_argument("--tag", default="dev"); r.add_argument("--cfix", type=float)
    r.add_argument("--sheet", action="store_true"); r.add_argument("--joint", action="store_true")
    r.add_argument("--tbeta", type=lambda x: [float(t) for t in x.split(",")]); r.add_argument("--tbeta2d", type=lambda x: [float(t) for t in x.split(",")])
    r.add_argument("--tbeta-bands", type=lambda x: [int(t) for t in x.split(",")], default=[2])
    sp.add_parser("selfcheck")
    a = ap.parse_args()
    _check() if a.cmd == "selfcheck" else run(a)
