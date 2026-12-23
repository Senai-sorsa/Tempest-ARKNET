"""V3-20c (0pd): anchor spacing for the 4D corridor (tempest_arknet.corridor.ANCHOR_KM). Sizing diagnostic, DEV 2022-23.

Between two anchor columns the corridor VP-blends them. How much CRPS does that cost against the column's own sample,
as a function of the anchor gap? Triples P, M, Q of ERA5 store points with M within 40 km of the great-circle midpoint and
the P-Q gap in three bins (120-250, 250-400, 400-600 km). At M: own column (ceiling), VP blend of P and Q (codes
correlated by the fitted kernel, as the corridor makes them), the nearest anchor. CRPS vs the ERA5 store truth, NaN-aware,
relative to own per variable.

Decision rule (set before the run, V3_WORKPLAN V3-20c): penalty pen(gap) = CRPS_vp / CRPS_own - 1 (mean over u, v, T);
fit pen = b * gap through the origin on the three bin means; ANCHOR_KM = the gap where pen = 0.03, clipped to [25, 200]
km (flagged when below 120 km, the smallest gap measured: an extrapolation). If vp is not below nearest in every bin, the
blend is not worth it and the corridor should use nearest-anchor (stepwise) columns instead.

Run: PYTHONPATH=. python -I scripts/global/v3_20c_anchor_spacing.py <repo> [--selfcheck]
"""
import json
import os
import sys
import time

import numpy as np

ROOT = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else "."
os.chdir(ROOT)
sys.path.insert(0, os.path.abspath("."))
sys.path.insert(0, os.path.abspath("scripts/global"))

import v3_20_corridor as base  # noqa: E402
from tempest.profiles.vp_kriging import vp_blend  # noqa: E402
from tempest.scoring.score import coverage90, crps_ensemble  # noqa: E402
from tempest_arknet import corridor as cor  # noqa: E402

OUT = "data/kit/v3"
TAG = "v3_20c_anchor_spacing"
BINS = [(120, 250), (250, 400), (400, 600)]
PER_BIN, DAYS, PEN = 30, 6, 0.03


def dest(lat, lon, brg, d_km):
    """Great-circle destination point."""
    a, o, t, r = np.radians(lat), np.radians(lon), np.radians(brg), d_km / base.R_KM
    la2 = np.arcsin(np.sin(a) * np.cos(r) + np.cos(a) * np.sin(r) * np.cos(t))
    lo2 = o + np.arctan2(np.sin(t) * np.sin(r) * np.cos(a), np.cos(r) - np.sin(a) * np.sin(la2))
    return float(np.degrees(la2)), float((np.degrees(lo2) + 540) % 360 - 180)


def triples(pts, rng):
    """M = a store point (truth); anchors P, Q at gap/2 either side of M on a random bearing (the generator samples
    anywhere, so the midpoint is exact; the store spacing ~200 km leaves no store triples at small gaps)."""
    out, used = [], set()
    for b0, b1 in BINS:
        k = 0
        while k < PER_BIN:
            m = int(rng.integers(len(pts["lat"])))
            if m in used or abs(pts["lat"][m]) > 80:
                continue
            g, brg = float(rng.uniform(b0, b1)), float(rng.uniform(0, 360))
            P = dest(pts["lat"][m], pts["lon"][m], brg, g / 2)
            Q = dest(pts["lat"][m], pts["lon"][m], brg + 180, g / 2)
            out.append((P, m, Q, g))
            used.add(m)
            k += 1
    return out


def anchor_km(gaps, pens):
    """Through-origin fit pen = b gap -> gap at PEN, clipped to [25, 200]."""
    g, p = np.asarray(gaps, float), np.asarray(pens, float)
    b = float((g * p).sum() / (g * g).sum())
    a = 200.0 if b <= 0 else float(np.clip(PEN / b, 25.0, 200.0))
    return a, b


def selfcheck():
    a, b = anchor_km([185, 325, 500], [0.03 * 185 / 100, 0.03 * 325 / 100, 0.03 * 500 / 100])
    assert np.isclose(a, 100.0) and np.isclose(b, 0.0003)
    assert anchor_km([185, 325, 500], [-0.02, -0.01, -0.01])[0] == 200.0
    la, lo = dest(10.0, 20.0, 90.0, 300.0)
    assert abs(base.gc_km(10.0, 20.0, la, lo) - 300.0) < 1e-6
    la, lo = dest(0.0, 179.0, 90.0, 333.6)
    assert -180 <= lo < 180 and abs(base.gc_km(0.0, 179.0, la, lo) - 333.6) < 1e-6
    assert anchor_km([185, 325, 500], [1.0, 1.0, 1.0])[0] == 25.0
    print("selfcheck ok")


def main():
    if "--selfcheck" in sys.argv:
        selfcheck()
        return
    selfcheck()
    path = os.path.join(OUT, f"{TAG}.log")
    if os.path.exists(path):
        raise SystemExit(f"{path} exists: new tag needed")
    fh = open(path, "w", encoding="utf-8")

    def log(s):
        line = f"{time.strftime('%H:%M:%S')} {s}"
        print(line, flush=True)
        fh.write(line + "\n")
        fh.flush()
    L, kind = cor.CORR_L_KM, cor.CORR_KIND
    log(f"kernel {kind} L {L} km")
    pts = base.gs.points()
    gen = base.Gen()
    rng = np.random.default_rng(7)
    trip = triples(pts, rng)
    idx = sorted({t[1] for t in trip})
    pos = {v: k for k, v in enumerate(idx)}
    x, times = base.load_truth([f"{y}-{m:02d}" for y in (2022, 2023) for m in range(1, 13)], idx)
    la, lo = pts["lat"], pts["lon"]
    arms = ["own", "vp", "nearest"]
    cr = {a: [] for a in arms}
    cv = {a: [] for a in arms}
    gaps = []
    for k, (pp, mi, qq, d) in enumerate(trip):
        P = np.array([pp, [la[mi], lo[mi]], qq])
        D = base.gc_km(P[:, None, 0], P[:, None, 1], P[None, :, 0], P[None, :, 1])
        Lc = np.linalg.cholesky(base.kernel(D, L, kind) + 1e-9 * np.eye(3))
        ac = {a: [] for a in arms}
        av = {a: [] for a in arms}
        for t_i in rng.choice(len(times), DAYS, replace=False):
            z, chi = gen.codes(rng, 3)
            e = np.einsum("ij,jmn->imn", Lc, z).astype(np.float32)
            xs = [gen(P[j, 0], P[j, 1], times[t_i], e[j], chi) for j in range(3)]
            y = x[t_i, pos[mi]].astype(np.float64)
            ens = dict(own=xs[1], vp=vp_blend(np.stack([xs[0], xs[2]]), np.array([0.5, 0.5])), nearest=xs[0])  # M is exactly mid-way
            for a in arms:
                cov = coverage90(ens[a][None], y[None]).astype(float)
                cov[~np.isfinite(y[None])] = np.nan
                ac[a].append(base.scale_terms(crps_ensemble(ens[a][None], y[None]))[0])
                av[a].append(base.scale_terms(cov)[0])
        for a in arms:
            cr[a].append(np.nanmean(ac[a], 0)), cv[a].append(np.nanmean(av[a], 0))
        gaps.append(d)
        if k % 10 == 0:
            log(f"triple {k}/{len(trip)} gap {d:.0f} km  CRPS T own {cr['own'][-1][2]:.3f} vp {cr['vp'][-1][2]:.3f} near {cr['nearest'][-1][2]:.3f}")
    gaps = np.array(gaps)
    cr = {a: np.array(cr[a]) for a in arms}
    cv = {a: np.array(cv[a]) for a in arms}
    res = dict(kernel=dict(kind=kind, L_km=L), triples=len(trip), by_bin={})
    gm, pm, vp_beats_near = [], [], True
    for b0, b1 in BINS:
        s = (gaps >= b0) & (gaps < b1)
        sc = np.nanmean(cr["own"][s], 0)                             # bin-mean own CRPS per variable (4,)
        r = {a: np.nanmean(cr[a][s], 0) / sc for a in arms}         # ratio of bin means: stable vs per-triple ratios
        pen = float(np.nanmean(r["vp"][:3]) - 1)
        ci = base.boot_ci(np.nanmean((cr["vp"][s] - cr["nearest"][s])[:, :3] / sc[:3], 1), rng)
        vp_beats_near &= ci[0] < 0
        res["by_bin"][f"{b0}-{b1}"] = dict(n=int(s.sum()), gap_mean=float(gaps[s].mean()), rel_vp=r["vp"].round(4).tolist(),
                                          rel_nearest=r["nearest"].round(4).tolist(), pen_uvT=round(pen, 4),
                                          vp_minus_nearest_ci=ci,
                                          cov90={a: np.nanmean(cv[a][s], 0).round(3).tolist() for a in arms})
        gm.append(float(gaps[s].mean())), pm.append(pen)
    a, b = anchor_km(gm, pm)
    res.update(slope_per_km=b, anchor_km=a, extrapolated=a < BINS[0][0], vp_beats_nearest=bool(vp_beats_near))
    log("RESULT " + json.dumps(res))
    with open(os.path.join(OUT, f"{TAG}.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, indent=1)
    log(f"DONE anchor_km {a:.0f} (slope {b:.2e} / km, extrapolated {a < BINS[0][0]}); vp beats nearest in every bin: {vp_beats_near}")


if __name__ == "__main__":
    main()
