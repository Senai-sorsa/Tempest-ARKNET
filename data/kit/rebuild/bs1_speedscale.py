"""BS1 (2026-12-09, 0i9 follow-up 2): BR10d-style near-surface speed scale on the bench stack (S2 + RV1 V3 + CM1c joint).
BR10d (Mode F) found members too fast at 10-100 m; this checks the same on the bench and scales u, v members per height by
s(z) = median balloon speed / median member speed, fit on the B5 2021 stack (<= 2021), applied only below a top height.
Variants: top 150 m (primary, as BR10d s150), top 500 m, top 1 km; scale squared is not tried (BR10d: overshoot).
Rule (set before, MASTER_PLAN 0ib): vs the 0i9 full stack, bs_150 makes v 0-1 km >= 0.3 pt better with CI < 0, no cell worse with CI > 0,
miss5-95 within 0.02; 0h2 gate 0-1 km numbers vs ra78h_tz1k reported. Read-only, CPU."""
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


def b5_stack(w):
    """B5 2021 stack ensemble (V3 k fit on 2021, CM1c build with w) and truth."""
    cb = pd.read_csv(K + "b5_cases.csv"); f = (cb.year == 2021).to_numpy(); assert (cb.year[f] <= 2021).all()
    zb, tb, zc = (np.load(K + n) for n in (f"b5_{MODEL}.npz", "b5_truth.npz", "b5_clim.npz"))
    X, C, y = ({v: z[v][f].astype(float) for v in V} for z in (zb, zc, tb))
    for v in "uv":
        cm = np.nanmean(C[v], 1); cm = np.where(np.isfinite(cm), cm, np.nanmean(X[v], 1)); kp = np.ones(len(HEIGHTS))
        for b in R1.BANDS:
            cols = R1.band_mask(b); kp[cols] = R1.fit_k(X[v], cm, y[v], cols)
        X[v] = R1.shrink(X[v], cm, kp)
    return CP.build(X, C, w), y


def scale(E, y, top, h=HEIGHTS):
    """-> (L,) speed scale, 1 above top; median obs speed / median member speed per height."""
    se, so = np.hypot(E["u"], E["v"]), np.hypot(y["u"], y["v"])
    s = np.nanmedian(so, 0) / np.nanmedian(se.reshape(-1, se.shape[2]), 0)
    return np.where(h <= top, s, 1.0)


def selfcheck():
    r = np.random.default_rng(5); E = {v: 2 * r.normal(size=(400, 30, 3)) for v in "uv"}; y = {v: r.normal(size=(400, 3)) for v in "uv"}
    s = scale(E, y, 50, np.array([10.0, 50.0, 100.0]))
    assert np.all(np.abs(s[:2] - 0.5) < 0.05) and np.all(s[2:] == 1.0)
    print("selfcheck ok")


def main():
    selfcheck()
    c, y, _, cl = RB.load()
    dev = c.year.isin([2022, 2023]).to_numpy(); assert not c.year[dev].isin([2024, 2025, 2026]).any()
    st = c.station.to_numpy()
    X, tB, _ = CP.arm(MODEL, c, cl); w = CP.fit_w(tB, True); full = CP.build(X, cl, w)
    Eb, yb = b5_stack(w)
    cands = {"full": full}
    for top in (150, 500, 1000):
        s = scale(Eb, yb, top); print(f"bs_{top} scale (<= {top} m): " + " ".join(f"{h:.0f}:{x:.3f}" for h, x in zip(HEIGHTS, s) if h <= top))
        cands[f"bs_{top}"] = {"u": full["u"] * s, "v": full["v"] * s, "T": full["T"]}
    RE.report("BS1 near-surface speed scale on S2 + V3 + CM1c, DEV 2022-23", cands, y, dev, st, base="full")
    rng = np.random.default_rng(3)
    sc = {k: RE.scores(cands[k], y, dev) for k in ("full", "bs_150")}
    cov = {k: RE.coverage(cands[k], y, dev) for k in ("full", "bs_150")}
    win, bad = False, []
    for met in sc["full"]:
        b0 = np.nanmean(sc["full"][met]); m, lo, hi = EG.boot(sc["bs_150"][met] - sc["full"][met], st[dev], rng)
        win |= met == "crps v 0-1 km" and m / b0 <= -0.003 and hi < 0
        if lo > 0:
            bad.append(f"{met} {m / b0:+.1%}")
    dc = max(abs(cov["bs_150"][f"miss5-95 {v}"] - cov["full"][f"miss5-95 {v}"]) for v in V)
    print(f"bs_150 vs full: v0-1 win {win}; worse cells {bad or 'none'}; max |d miss5-95| {dc:.3f}  RULE {'PASS' if win and not bad and dc <= 0.02 else 'FAIL'}")
    s0 = RE.scores(RB.load_model("ra78h_tz1k", c), y, dev)
    for k in ("bs_150", "bs_500", "bs_1000"):
        sk = RE.scores(cands[k], y, dev)
        print(f"{k} vs ra78h_tz1k 0-1 km: " + " ".join(f"{v} {100 * (np.nanmean(sk[f'crps {v} 0-1 km']) / np.nanmean(s0[f'crps {v} 0-1 km']) - 1):+.2f} %" for v in V))


if __name__ == "__main__":
    main()
