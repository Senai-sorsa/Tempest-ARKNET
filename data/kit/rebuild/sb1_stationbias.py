"""SB1 (2026-12-09, 0i9 follow-up, post-processing backup): per-station, per-height mean-bias shift of the S2 + RV1 V3 + CM1c stack.
0i9 failed only on v 0-1 km (-0.7 %, needs -1 pt); the stack's v 0-1 km ensemble mean is only ~1 % better than the clim mean, so the
remaining near-ground lever is a station-specific mean error (terrain / exposure) that persists across years.
Bias b(s, z) = mean over the station's B5 cases (2019-21, <= 2021) of [stack mean - truth], stack mean on B5 = w * V3-shrunk model mean
+ (1 - w) * clim mean (w, k as CM1c). Shift every member by -b * n / (n + n0). n0 = 20 primary (set before, no tuning); 0 and 60 shown.
Caveat: 2019-20 B5 launches can sit in their own clim bank (1 of ~100 members; slightly shrinks b toward 0).
Rule (set before, MASTER_PLAN 0ia): vs the 0i9 full stack, sb_n20 makes v 0-1 km >= 0.3 pt better with CI < 0, no cell worse with CI > 0,
miss5-95 within 0.02; and the 0h2 bench gate is re-checked vs ra78h_tz1k. Read-only, CPU."""
import os, sys
import numpy as np, pandas as pd
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global"), os.path.join(ROOT, "data", "kit", "rebuild")]
import earthgram_global as EG
import rebuild_bench as RB
import rebuild_exp as RE
import rv1_vshrink as R1
import cm1c_profile as CP
from tempest.profiles.to_heights import HEIGHTS
K, MODEL, V = CP.K, "s2_gx19b_i17c", CP.V


def b5_stack_mean(w):
    """-> B5 cases, {v: (n, L)} stack mean on B5 (all years <= 2021), V3 k fit on 2021 as in CP.arm, truth {v: (n, L)}."""
    cb = pd.read_csv(K + "b5_cases.csv"); assert (cb.year <= 2021).all(); f21 = (cb.year == 2021).to_numpy()
    zb, tb, zc = (np.load(K + f) for f in (f"b5_{MODEL}.npz", "b5_truth.npz", "b5_clim.npz"))
    mu, yt = {}, {}
    for v in V:
        X, y, C = zb[v].astype(float), tb[v].astype(float), zc[v].astype(float)
        cm = np.nanmean(C, 1); cm = np.where(np.isfinite(cm), cm, np.nanmean(X, 1))
        if v in "uv":
            kp = np.ones(len(HEIGHTS))
            for b in R1.BANDS:
                cols = R1.band_mask(b); kp[cols] = R1.fit_k(X[f21], cm[f21], y[f21], cols)
            X = R1.shrink(X, cm, kp)
        mu[v] = w[v] * np.nanmean(X, 1) + (1 - w[v]) * cm; yt[v] = y
    return cb, mu, yt


def station_bias(st_b5, mu, yt, st_dev, n0):
    """-> {v: (n_dev, L)} shrunk station bias, 0 where the station has no B5 case."""
    out = {}
    for v in V:
        b = np.zeros((len(st_dev), mu[v].shape[1]))
        for s in np.unique(st_dev):
            r = st_b5 == s
            if not r.any():
                continue
            e = mu[v][r] - yt[v][r]; n = np.isfinite(e).sum(0)
            b[st_dev == s] = np.where(n > 0, np.nan_to_num(np.nanmean(e, 0)) * n / (n + n0), 0.0)
        out[v] = b
    return out


def selfcheck():
    mu = {v: np.array([[1.0, 2.0], [3.0, np.nan], [5.0, 5.0]]) for v in V}; yt = {v: np.zeros((3, 2)) for v in V}
    b = station_bias(np.array(["a", "a", "b"]), mu, yt, np.array(["a", "b", "c"]), 0.0)["u"]
    assert np.allclose(b, [[2.0, 2.0], [5.0, 5.0], [0.0, 0.0]])
    b = station_bias(np.array(["a", "a", "b"]), mu, yt, np.array(["a"]), 2.0)["u"]
    assert np.allclose(b, [[1.0, 2.0 / 3]])
    print("selfcheck ok")


def main():
    selfcheck()
    c, y, _, cl = RB.load()
    dev = c.year.isin([2022, 2023]).to_numpy(); assert not c.year[dev].isin([2024, 2025, 2026]).any()
    st = c.station.to_numpy()
    X, tB, _ = CP.arm(MODEL, c, cl); w = CP.fit_w(tB, True); full = CP.build(X, cl, w)
    cb, mu, yt = b5_stack_mean(w)
    cands = {"full": full}
    for n0 in (0, 20, 60):
        b = station_bias(cb.station.to_numpy(), mu, yt, st, n0)
        cands[f"sb_n{n0}"] = {v: full[v] - b[v][:, None] for v in V}
    print(f"SB1: w {w['u']:.2f}, B5 cases {len(cb)} (<= 2021), DEV stations with B5 cases {np.isin(np.unique(st[dev]), cb.station).sum()}/{len(np.unique(st[dev]))}")
    RE.report("SB1 station mean-bias shift on S2 + V3 + CM1c, DEV 2022-23", cands, y, dev, st, base="full")
    rng = np.random.default_rng(3)
    sc = {k: RE.scores(cands[k], y, dev) for k in ("full", "sb_n20")}
    cov = {k: RE.coverage(cands[k], y, dev) for k in ("full", "sb_n20")}
    win, bad = False, []
    for met in sc["full"]:
        b0 = np.nanmean(sc["full"][met]); m, lo, hi = EG.boot(sc["sb_n20"][met] - sc["full"][met], st[dev], rng)
        win |= met == "crps v 0-1 km" and m / b0 <= -0.003 and hi < 0
        if lo > 0:
            bad.append(f"{met} {m / b0:+.1%}")
    dc = max(abs(cov["sb_n20"][f"miss5-95 {v}"] - cov["full"][f"miss5-95 {v}"]) for v in V)
    print(f"sb_n20 vs full: v0-1 win {win}; worse cells {bad or 'none'}; max |d miss5-95| {dc:.3f}  RULE {'PASS' if win and not bad and dc <= 0.02 else 'FAIL'}")
    base = RB.load_model("ra78h_tz1k", c); sb, s0 = RE.scores(cands["sb_n20"], y, dev), RE.scores(base, y, dev)
    rel = {v: np.nanmean(sb[f"crps {v} 0-1 km"]) / np.nanmean(s0[f"crps {v} 0-1 km"]) - 1 for v in V}
    print("sb_n20 vs ra78h_tz1k 0-1 km: " + " ".join(f"{v} {100 * rel[v]:+.2f} %" for v in V))


if __name__ == "__main__":
    main()
