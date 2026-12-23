"""FR-8 / R2-S3: patchy turbulence as a bounded two-state (calm / turbulent) layer process, fitted on Thorpe layers in BUFR T.

Truth: Thorpe overturns in theta of the raw BUFR sondes (gx21_raw_t, 10 m, years <= 2021). theta = T (p0/p)^0.286 with p
from the hydrostatic integral of T (p0 cancels in the sort). Noise: Wilson-style intermediate profile (theta held until it
moves by delta, up and down passes averaged), then an overturn counts if >= 3 points and its theta range >= 2 delta.
Model: per band (gx.BANDS) an alternating renewal process along height: turbulent-layer and gap thickness lognormal,
fitted on the fit years' interior runs, truncated at their p99 (bounded tail: no 10 km pockets), min 30 m / 10 m.
Pass (set before, Fixing-realism R2-S3): on the judge year, per band, layer fraction, layer thickness p50/p90 and gap
p50/p90 within +-25 % of Thorpe truth; and excess kurtosis of the 50 m wind-component shear within +-0.5 of truth, for
the flight stack V7 (nodes + GX21-raw + Dryden-hp20) with Dryden sigma x a inside layers, x b outside (a/b = r,
a^2 f + b^2 (1 - f) = 1: total variance kept). r = 1 is today's V7.

  fr8_thorpe.py run --fit 2017 --judge 2018 --tag dev [--delta 0.1] [--n 300] [--ratios 1,2,3]
  fr8_thorpe.py selfcheck
"""
import argparse
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fr6_ledger as fl  # noqa: E402
import gx21_subgrid as gx  # noqa: E402
import gx21_raw_refit as rr  # noqa: E402

BANDS = gx.BANDS                                                         # m
DZ = 10.0
BRK = [[3.1, 1.5, 1500, 0.134, 0.6], [2.8, 1.5, 400, 0.047, 0.6], [3.1, 1.2, 800, 0.248, 0.3]]   # FR-6 pre-registered


def load(years, months, n, rng):
    """fl.load with an optional month filter (the tars are seasonal: 2017 = Jul, Oct; compare like with like)."""
    if not months:
        return fl.load(years, n, rng)
    import glob
    xs = []
    for f in sorted(glob.glob(os.path.join(fl.DIR, "*.npz"))):
        d = np.load(f); X = d["X"]
        keep = np.isin(d["year"], years) & np.isin(d["month"], months) & np.isfinite(X[:, :, gx.NODE_IDX]).all((1, 2))
        xs.append(X[keep])
    X = np.concatenate(xs)
    return X[rng.choice(len(X), min(n, len(X)), replace=False)] if n else X


def theta(T):
    """T (N, NF) on gx.FINE -> theta up to a constant factor (hydrostatic p, gaps bridged for the integral only)."""
    out = np.full_like(T, np.nan)
    for i, t in enumerate(T):
        ok = np.isfinite(t)
        if ok.sum() < 10:
            continue
        tf = np.interp(gx.FINE, gx.FINE[ok], t[ok])
        lnp = -np.concatenate([[0.0], np.cumsum(0.5 * (1 / tf[1:] + 1 / tf[:-1]) * DZ)]) * 9.80665 / 287.05
        out[i] = np.where(ok, tf * np.exp(-0.2857 * lnp), np.nan)
    return out


def intermediate(x, delta):
    """Wilson et al. intermediate profile of one finite run: hold the value until it moves by >= delta; mean of up/down."""
    def one(y):
        o = np.empty_like(y); c = y[0]
        for j, v in enumerate(y):
            if abs(v - c) >= delta:
                c = v
            o[j] = c
        return o
    return 0.5 * (one(x) + one(x[::-1])[::-1])


def noise_delta(T, delta, k):
    """per-profile threshold max(delta, k * sigma_n): sigma_n = white-noise T level from 2nd differences at 12-17 km
    (var of a 2nd difference of white noise = 6 sigma^2; stratospheric T is smooth on 10 m). k = 0: fixed delta."""
    if not k:
        return np.full(len(T), delta)
    sel = (gx.FINE >= 12000) & (gx.FINE < 17000)
    d2 = np.diff(T[:, sel], 2, axis=1)
    sn = np.sqrt(np.nanmedian(d2 ** 2, axis=1) / 0.4549 / 6.0)             # median of chi2_1 = 0.4549: robust to spikes
    return np.maximum(delta, k * np.nan_to_num(sn, nan=0.0))


def thorpe_mask(th, delta):
    """-> bool (N, NF): True inside an accepted Thorpe overturn; delta scalar or per profile."""
    m = np.zeros(th.shape, bool)
    dl = np.broadcast_to(np.asarray(delta, float), (len(th),))
    for i, p in enumerate(th):
        delta = dl[i]
        ok = np.isfinite(p)
        edges = np.flatnonzero(np.diff(np.r_[0, ok.astype(int), 0]))
        for s, e in zip(edges[::2], edges[1::2]):
            if e - s < 5:
                continue
            x = intermediate(p[s:e], delta)
            idx = np.argsort(x, kind="stable")
            end = np.flatnonzero(np.maximum.accumulate(idx) == np.arange(len(idx)))     # a complete overturn closes here
            st = np.r_[0, end[:-1] + 1]
            for a, b in zip(st, end + 1):
                if b - a >= 3 and x[a:b].max() - x[a:b].min() >= 2 * delta:
                    m[i, s + a:s + b] = True
    return m


def runs(mask, valid, lo, hi):
    """interior runs inside [lo, hi): -> (fraction, layer thicknesses m, gap thicknesses m); runs touching a band edge or
    a data gap are dropped from the thickness lists (they are censored), but count in the fraction."""
    sel = (gx.FINE >= lo) & (gx.FINE < hi)
    lay, gap, on, tot = [], [], 0, 0
    for mk, ok in zip(mask[:, sel], valid[:, sel]):
        on += (mk & ok).sum(); tot += ok.sum()
        lab = np.where(ok, mk.astype(int), -1)
        ch = np.flatnonzero(np.diff(lab)) + 1
        st = np.r_[0, ch]; en = np.r_[ch, len(lab)]
        for a, b in zip(st, en):
            if a == 0 or b == len(lab) or lab[a] < 0 or lab[a - 1] < 0 or lab[b] < 0:
                continue
            (lay if lab[a] == 1 else gap).append((b - a) * DZ)
    return on / max(tot, 1), np.array(lay), np.array(gap)


def fit(mask, valid, gapfit="frac", capq=0.99):
    """-> per band {mu, sd, cap} for layers and gaps (log-space, interior runs). gapfit "frac": the gap mean from the renewal
    identity E[gap] = E[lay] (1 - f) / f (interior gaps are censored short when gaps outrun the band), log-sd from the
    interior gaps, no cap (the bounded tail is for turbulent pockets, not calm stretches); "interior": as the layers."""
    out = []
    for lo, hi in BANDS:
        f, lay, gap = runs(mask, valid, lo, hi)
        p = {k: (float(np.log(x).mean()), float(np.log(x).std()), float(np.quantile(x, 0.99))) for k, x in (("lay", lay), ("gap", gap))}
        p["lay"] = p["lay"][:2] + (float(np.quantile(lay, capq)),)
        if gapfit == "frac":
            sd = p["gap"][1]; mg = lay.mean() * (1 - f) / f
            p["gap"] = (float(np.log(mg) - 0.5 * sd * sd), sd, float("inf"))
        elif gapfit == "mix":                                              # clustered layers: short interior gaps w.p. q, else a long calm gap
            sel = (gx.FINE >= lo) & (gx.FINE < hi)
            k = np.array([(np.diff(np.r_[0, (mk & ok).astype(int)]) == 1).sum() for mk, ok in zip(mask[:, sel], valid[:, sel])])
            q = min((k[k > 0] - 1).sum() / max(k.sum(), 1), 0.95)        # share of layers followed by another in the band (window-biased low)
            ms = gap.mean(); ml = max((lay.mean() * (1 - f) / f - q * ms) / (1 - q), ms)
            p["gap"] = p["gap"][:2] + (float("inf"),); p["long"] = (float(np.log(ml) - 0.5), 1.0, float("inf")); p["q"] = q
        out.append(p)
    return out


def simulate(par, n, rng):
    """alternating renewal mask (n, NF): each band filled independently from 3 km below it (burn-in to stationarity)."""
    m = np.zeros((n, gx.NF), bool)
    for (lo, hi), p in zip(BANDS, par):
        sel = np.flatnonzero((gx.FINE >= lo) & (gx.FINE < hi))
        mean = sum(np.exp(p[k][0] + 0.5 * p[k][1] ** 2) for k in ("lay", "long" if "q" in p else "gap")) / DZ
        burn = int(min(20 * mean, 50000)) + 300
        L = len(sel) + burn
        for i in range(n):
            row = np.zeros(L, bool); z = 0; st = rng.random() < 0.5
            while z < L:
                key = "lay" if st else ("long" if "q" in p and rng.random() > p["q"] else "gap")
                mu, sd, cap = p[key]
                t = min(np.exp(mu + sd * rng.standard_normal()), cap)
                k = max(int(round(t / DZ)), 3 if st else 1)
                row[z:z + k] = st; z += k; st = not st
            m[i, sel] = row[burn:]
    return m


def stats(mask, valid):
    res = []
    for lo, hi in BANDS:
        f, lay, gap = runs(mask, valid, lo, hi)
        q = lambda x: np.quantile(x, [0.5, 0.9]) if len(x) > 20 else np.full(2, np.nan)  # noqa: E731
        res.append(np.r_[f, q(lay), q(gap)])
    return np.array(res)                                                   # (band, [frac, lay50, lay90, gap50, gap90])


def kurt(u, v):
    """excess kurtosis of the 50 m component shear per band (u and v pooled, finite pairs)."""
    k = 5; out = []
    mid = 0.5 * (gx.FINE[k:] + gx.FINE[:-k])
    d = np.concatenate([(u[:, k:] - u[:, :-k]), (v[:, k:] - v[:, :-k])])
    for lo, hi in BANDS:
        x = d[:, (mid >= lo) & (mid < hi)].ravel(); x = x[np.isfinite(x)]; x = x - x.mean()
        out.append(float((x ** 4).mean() / (x ** 2).mean() ** 2 - 3.0))
    return np.array(out)


def run(a):
    rng = np.random.default_rng(a.seed)
    fy = [int(y) for y in a.fit.split(",")]; jy = [int(y) for y in a.judge.split(",")]
    mo = [int(m) for m in a.months.split(",")] if a.months else None
    if a.split:                                                                # random flight halves of the fit years (judge years ignored)
        XA = load(fy, mo, 0, rng); h = rng.permutation(len(XA)); XF, XJall = XA[h[:len(XA) // 2]], XA[h[len(XA) // 2:]]; jy = fy
    else:
        XF = load(fy, mo, a.nfit, rng); XJall = load(jy, mo, a.nlay, rng)
    XJ = XJall[:a.n]
    print(f"FR-8 R2-S3 Thorpe, tag {a.tag}: fit {fy} ({len(XF)}), judge {jy} ({len(XJ)}), delta {a.delta} K, k {a.k}, seed {a.seed}, months {a.months}, gapfit {a.gapfit}", flush=True)
    mF = thorpe_mask(theta(XF[:, 2]), noise_delta(XF[:, 2], a.delta, a.k)); vF = np.isfinite(XF[:, 2])
    par = fit(mF, vF, a.gapfit, a.capq)
    print("fit (median m, log-sd, cap m): " + "; ".join(f"{b}: lay {np.exp(p['lay'][0]):.0f}/{p['lay'][1]:.2f}/{p['lay'][2]:.0f} gap {np.exp(p['gap'][0]):.0f}/{p['gap'][1]:.2f}/{p['gap'][2]:.0f}" for b, p in zip(gx.BANDS, par)))
    vJ = np.isfinite(XJall[:, 2])
    tru = stats(thorpe_mask(theta(XJall[:, 2]), noise_delta(XJall[:, 2], a.delta, a.k)), vJ)
    simall = simulate(par, len(XJall), np.random.default_rng([a.seed, 81]))
    mod = stats(simall, vJ); sim = simall[:len(XJ)]
    bad = []
    names = ["frac", "lay50", "lay90", "gap50", "gap90"]
    for b, (t, m) in enumerate(zip(tru, mod)):
        r = m / t
        bad += [f"{gx.BANDS[b]} {nm}" for nm, x in zip(names, r) if not (0.75 <= x <= 1.25)]
        print(f"  band {gx.BANDS[b]}: truth " + " ".join(f"{nm} {x:.3g}" for nm, x in zip(names, t)) + " | model/truth " + " ".join(f"{x:.2f}" for x in r))
    # kurtosis: V7 with patch-modulated Dryden-hp20 on the judge flights
    u, v, T = XJ[:, 0], XJ[:, 1], XJ[:, 2]
    nu, nv, nT = (x[:, gx.NODE_IDX] for x in (u, v, T))
    dry = fl.dryden_10m(nu, nv, nT, a.seed, 20.0)
    brk = [list(b) for b in BRK]
    if a.s:
        for b, sv in zip(brk, a.s.split(",")):
            b[4] = float(sv)
    sub = [rr.delta2(brk, len(XJ), np.random.default_rng([a.seed, 62, i]), True) for i in (0, 1)]
    print(f"  stack V7, GX21-raw s {[b[4] for b in brk]}, layer modulation on {a.mod}", flush=True)
    kt = kurt(u, v)
    f = np.array([sim[:, (gx.FINE >= lo) & (gx.FINE < hi)].mean() for lo, hi in BANDS])
    band_of = np.searchsorted([hi for _, hi in BANDS], gx.FINE, side="right").clip(0, len(BANDS) - 1)
    print(f"  shear-50 m excess kurtosis truth: " + " ".join(f"{x:.2f}" for x in kt))
    best = {}
    for r in [float(x) for x in a.ratios.split(",")]:
        b_ = 1.0 / np.sqrt(r * r * f + (1 - f)); a_ = r * b_
        fac = np.where(sim, a_[band_of], b_[band_of])
        fd = fac if a.mod in ("dryden", "both") else 1.0; fs = fac if a.mod in ("sub", "both") else 1.0
        mu = gx.node_interp(u) + sub[0] * fs + dry[0] * fd; mv = gx.node_interp(v) + sub[1] * fs + dry[1] * fd
        mu[~np.isfinite(u)] = np.nan; mv[~np.isfinite(v)] = np.nan
        km = kurt(mu, mv)
        kb = [f"{gx.BANDS[i]} kurt" for i in range(len(BANDS)) if abs(km[i] - kt[i]) > 0.5]
        best[r] = kb
        print(f"  r={r:g}: kurtosis " + " ".join(f"{x:.2f}" for x in km) + (" PASS" if not kb else " FAIL " + ", ".join(kb)))
    ok_r = [r for r, kb in best.items() if not kb]
    print(f"layer stats: {'PASS' if not bad else 'FAIL ' + ', '.join(bad)}; kurtosis passing r: {ok_r or 'none'}")
    print("params " + json.dumps(par))


def _check():
    rng = np.random.default_rng(0)
    # a profile stable everywhere except one clean 100 m overturn: exactly that overturn is found
    T = np.tile(300.0 - 0.002 * gx.FINE, (1, 1)).copy()
    th = theta(T); th[0, 100:110] = th[0, 100:110][::-1] + 0.0                 # reverse 10 points -> overturn of 10
    m = thorpe_mask(th, 0.01)
    assert m[0, 100:110].all() and m[0].sum() == 10, m[0].sum()
    assert not thorpe_mask(th, 0.5)[0].any()                                  # the flip spans < 2 delta: rejected as noise
    mk = np.zeros((1, gx.NF), bool); mk[0, [1, 2, 5, 6, 7]] = True; ok = np.ones_like(mk); ok[0, 9:] = False
    f, lay, gap = runs(mk, ok, 0, 1e9)                                           # edge runs and the run before the gap are censored
    assert list(lay) == [20.0, 30.0] and list(gap) == [20.0] and abs(f - 5 / 9) < 1e-12, (lay, gap, f)
    sim = simulate([{"lay": (np.log(300), 0.5, 900), "gap": (np.log(900), 0.5, 3000)}] * len(BANDS), 50, rng)
    fr = sim.mean()
    assert 0.15 < fr < 0.35, fr
    Tn = np.tile(220.0 + 0 * gx.FINE, (2, 1)) + np.r_[0.05, 0.3][:, None] * np.random.default_rng(3).standard_normal((2, gx.NF))
    dn = noise_delta(Tn, 0.1, 2.0)
    assert abs(dn[0] - 0.1) < 1e-12 and 0.5 < dn[1] < 0.7, dn                 # recovers 2 x 0.3 K noise; floor at delta
    print("fr8_thorpe self-check ok")


if __name__ == "__main__":
    p = argparse.ArgumentParser(); s = p.add_subparsers(dest="cmd", required=True)
    r = s.add_parser("run"); r.add_argument("--fit", default="2017"); r.add_argument("--judge", default="2018")
    r.add_argument("--tag", required=True); r.add_argument("--delta", type=float, default=0.1); r.add_argument("--seed", type=int, default=0)
    r.add_argument("--n", type=int, default=300); r.add_argument("--nfit", type=int, default=0); r.add_argument("--ratios", default="1,2,3")
    r.add_argument("--nlay", type=int, default=0); r.add_argument("--gapfit", default="frac", choices=("frac", "interior", "mix")); r.add_argument("--capq", type=float, default=0.99); r.add_argument("--months", default=None); r.add_argument("--k", type=float, default=0.0); r.add_argument("--split", action="store_true")
    r.add_argument("--s", default=None, help="GX21-raw patchiness per band, e.g. 0.3,0.2,0.1"); r.add_argument("--mod", default="dryden", choices=("dryden", "sub", "both"))
    s.add_parser("selfcheck")
    a = p.parse_args()
    run(a) if a.cmd == "run" else _check()
