"""V3-20e (0pe): corridor blend frame (MSL vs above-ground) and a local-mean variant. Diagnostic, DEV 2022-23.

The corridor (tempest_arknet.corridor) VP-blends its anchor columns on MSL heights; V3-20c measured the blend on each
anchor's own heights above its grid ground (AGL). Over terrain the two differ. Triples as V3-20c: M is an ERA5 store
point (truth, on M's AGL heights), anchors P and Q at +-gap/2 on a random bearing, codes correlated by the fitted kernel.
Arms at M:
  own        M's own column (ceiling)
  vp_agl     VP blend of P and Q on their AGL heights (V3-20c)
  vp_msl     P and Q moved to MSL (their grid ground + HEIGHTS), read at M's ground + HEIGHTS (below an anchor's
             ground: its lowest level, above its top: its top level, as the corridor), then VP-blended
  *_lm       the blended members' anomalies around the member mean of an independent own-site draw at M
CRPS vs truth (u, v, T, RH), NaN-aware; bin-mean ratios to own.

Decision rules (set before the run, V3_WORKPLAN V3-20e):
(1) frame: vp_agl beats vp_msl on u v T (paired per-triple relative difference, CI upper < 0) in the 150-250 km bin ->
    terrain-following blend; else MSL stays.
(2) local mean: a _lm arm beats its base by >= 1 % (u v T) with CI upper < 0 in both bins -> own-mean column per track
    point; else the idea is dropped.

Run: PYTHONPATH=. python -I scripts/global/v3_20e_blend_frame.py <repo> [--selfcheck] [--tag T]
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
from v3_20c_anchor_spacing import dest  # noqa: E402
from tempest.profiles.to_heights import HEIGHTS  # noqa: E402
from tempest.profiles.vp_kriging import vp_blend  # noqa: E402
from tempest.scoring.score import coverage90, crps_ensemble  # noqa: E402
from tempest_arknet import corridor as cor  # noqa: E402

OUT = "data/kit/v3"
TAG = sys.argv[sys.argv.index("--tag") + 1] if "--tag" in sys.argv else "v3_20e_blend_frame"
BINS = [(150, 250), (250, 400)]
PER_BIN, DAYS, LM_GAIN = 30, 6, 0.01
NH = len(HEIGHTS)
ARMS = ["own", "vp_agl", "vp_msl", "vp_agl_lm", "vp_msl_lm"]


def reframe(x, g_from, g_to):
    """(M, 4 NH) on heights g_from + HEIGHTS -> on g_to + HEIGHTS: linear in height, clamped at the ends."""
    z = np.clip(g_to + HEIGHTS, g_from + HEIGHTS[0], g_from + HEIGHTS[-1]) - g_from
    i = np.clip(np.searchsorted(HEIGHTS, z, side="right") - 1, 0, NH - 2)
    f = (z - HEIGHTS[i]) / (HEIGHTS[i + 1] - HEIGHTS[i])
    out = np.empty_like(x)
    for b in range(x.shape[1] // NH):
        blk = x[:, b * NH:(b + 1) * NH]
        out[:, b * NH:(b + 1) * NH] = blk[:, i] * (1 - f) + blk[:, i + 1] * f
    return out


def local_mean(ens, own_mean):
    return ens - ens.mean(0, keepdims=True) + own_mean[None]


def selfcheck():
    rng = np.random.default_rng(0)
    x = rng.standard_normal((5, 4 * NH))
    assert np.allclose(reframe(x, 300.0, 300.0), x)
    lin = np.tile(np.concatenate([HEIGHTS] * 4), (2, 1)).astype(float)      # value = height above g_from
    y = reframe(lin, 100.0, 350.0)                                          # read at 250 m higher
    want = np.clip(HEIGHTS + 250.0, HEIGHTS[0], HEIGHTS[-1])
    assert np.allclose(y[:, :NH], want) and np.allclose(y[:, 3 * NH:], want)
    y = reframe(lin, 1000.0, 0.0)                                           # target below the anchor ground
    assert np.allclose(y[:, :NH], np.clip(HEIGHTS - 1000.0, HEIGHTS[0], None))
    m = rng.standard_normal(4 * NH)
    e = local_mean(x, m)
    assert np.allclose(e.mean(0), m) and np.allclose(e - e.mean(0), x - x.mean(0))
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
    log(f"kernel {kind} L {L} km, bins {BINS}, {PER_BIN} per bin, {DAYS} days")
    pts = base.gs.points()
    gen = base.Gen()
    g = gen.g

    def draw(lat, lon, t, e, chi):
        x, info = g.sample(float(lat), float(lon), str(t), gen.m, 0, noise=(e, chi))
        return x[:, :4 * NH].astype(np.float64), float(info["ground_m"])
    rng = np.random.default_rng(11)
    trip = []
    used = set()
    for b0, b1 in BINS:
        k = 0
        while k < PER_BIN:
            m = int(rng.integers(len(pts["lat"])))
            if m in used or abs(pts["lat"][m]) > 80:
                continue
            gap, brg = float(rng.uniform(b0, b1)), float(rng.uniform(0, 360))
            trip.append((dest(pts["lat"][m], pts["lon"][m], brg, gap / 2), m,
                         dest(pts["lat"][m], pts["lon"][m], brg + 180, gap / 2), gap))
            used.add(m)
            k += 1
    idx = sorted({t[1] for t in trip})
    pos = {v: k for k, v in enumerate(idx)}
    x, times = base.load_truth([f"{y}-{m:02d}" for y in (2022, 2023) for m in range(1, 13)], idx)
    la, lo = pts["lat"], pts["lon"]
    cr = {a: [] for a in ARMS}
    cv = {a: [] for a in ARMS}
    gaps, gspread = [], []
    for k, (pp, mi, qq, d) in enumerate(trip):
        P = np.array([pp, [la[mi], lo[mi]], qq])
        D = base.gc_km(P[:, None, 0], P[:, None, 1], P[None, :, 0], P[None, :, 1])
        Lc = np.linalg.cholesky(base.kernel(D, L, kind) + 1e-9 * np.eye(3))
        ac = {a: [] for a in ARMS}
        av = {a: [] for a in ARMS}
        for t_i in rng.choice(len(times), DAYS, replace=False):
            z, chi = gen.codes(rng, 4)
            e = np.einsum("ij,jmn->imn", Lc, z[:3]).astype(np.float32)
            (xp, gp), (xm, gm), (xq, gq) = (draw(P[j, 0], P[j, 1], times[t_i], e[j], chi) for j in range(3))
            om = draw(P[1, 0], P[1, 1], times[t_i], z[3], chi)[0].mean(0)        # independent own-site draw: its mean only
            w = np.array([0.5, 0.5])
            agl = vp_blend(np.stack([xp, xq]), w)
            msl = vp_blend(np.stack([reframe(xp, gp, gm), reframe(xq, gq, gm)]), w)
            ens = dict(own=xm, vp_agl=agl, vp_msl=msl, vp_agl_lm=local_mean(agl, om), vp_msl_lm=local_mean(msl, om))
            for blk in (3,):                                                    # RH stays in 0..100 after shifts
                for a in ens:
                    ens[a][:, blk * NH:(blk + 1) * NH] = np.clip(ens[a][:, blk * NH:(blk + 1) * NH], 0.0, 100.0)
            y = x[t_i, pos[mi]].astype(np.float64)
            for a in ARMS:
                c = coverage90(ens[a][None], y[None]).astype(float)
                c[~np.isfinite(y[None])] = np.nan
                ac[a].append(base.scale_terms(crps_ensemble(ens[a][None], y[None]))[0])
                av[a].append(base.scale_terms(c)[0])
        for a in ARMS:
            cr[a].append(np.nanmean(ac[a], 0)), cv[a].append(np.nanmean(av[a], 0))
        gaps.append(d), gspread.append(abs(gp - gq))
        if k % 10 == 0:
            log(f"triple {k}/{len(trip)} gap {d:.0f} km |gP-gQ| {abs(gp - gq):.0f} m  CRPS T own {cr['own'][-1][2]:.3f} "
                f"agl {cr['vp_agl'][-1][2]:.3f} msl {cr['vp_msl'][-1][2]:.3f} msl_lm {cr['vp_msl_lm'][-1][2]:.3f}")
    gaps, gspread = np.array(gaps), np.array(gspread)
    cr = {a: np.array(cr[a]) for a in ARMS}
    cv = {a: np.array(cv[a]) for a in ARMS}
    res = dict(kernel=dict(kind=kind, L_km=L), triples=len(trip), by_bin={})

    def rel_diff(a, b, s, sc):
        return base.boot_ci(np.nanmean((cr[a][s] - cr[b][s])[:, :3] / sc[:3], 1), rng)
    lm_ok = {"vp_agl_lm": True, "vp_msl_lm": True}
    frame_terrain = False
    for b0, b1 in BINS:
        s = (gaps >= b0) & (gaps < b1)
        sc = np.nanmean(cr["own"][s], 0)
        r = {a: (np.nanmean(cr[a][s], 0) / sc).round(4).tolist() for a in ARMS}
        hilly = s & (gspread > 300)
        agl_vs_msl = rel_diff("vp_agl", "vp_msl", s, sc)
        bb = dict(n=int(s.sum()), gap_mean=float(gaps[s].mean()), ground_spread_median_m=float(np.median(gspread[s])),
                  rel_own=r, agl_minus_msl_ci=agl_vs_msl,
                  agl_minus_msl_hilly_ci=rel_diff("vp_agl", "vp_msl", hilly, sc) if hilly.sum() >= 5 else None, n_hilly=int(hilly.sum()),
                  cov90={a: np.nanmean(cv[a][s], 0).round(3).tolist() for a in ARMS})
        for lm, b in (("vp_agl_lm", "vp_agl"), ("vp_msl_lm", "vp_msl")):
            ci = rel_diff(lm, b, s, sc)
            bb[f"{lm}_minus_base_ci"] = ci
            lm_ok[lm] &= ci[0] <= -LM_GAIN and ci[2] < 0
        if b0 == BINS[0][0]:
            frame_terrain = agl_vs_msl[2] < 0
        res["by_bin"][f"{b0}-{b1}"] = bb
    res.update(frame_terrain_following=bool(frame_terrain), local_mean_pass={k: bool(v) for k, v in lm_ok.items()})
    log("RESULT " + json.dumps(res))
    with open(os.path.join(OUT, f"{TAG}.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, indent=1)
    log(f"DONE frame terrain-following: {frame_terrain}; local mean pass: {lm_ok}")


if __name__ == "__main__":
    main()
