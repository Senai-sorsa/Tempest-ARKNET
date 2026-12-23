"""CM1c (2026-12-09): whole-profile model / station-climatology mixture on the sonde bench (CM1b follow-up: per-band weights would
splice model and clim profiles; here a member is either a whole model profile or a whole clim launch, u/v/T from the same launch).
Model arm = S2 (CM1_MODEL, default s2_gx19b_i17c) + RV1 V3 (u+v per-band mean shrink, k fit on B5 2021). Clim arm = station's own
1991-2020 balloons (same month, hour +-2 h). Weight w on the model, grid 0..1 step 0.05, fit on B5 2021 cases ONLY (2019-20 cases can
sit in their own 1991-2020 bank) by the exact fair mixture CRPS over 0-18 km, each var normalised by its w = 1 score.
Variants: cm1c_joint (one w for u, v, T; whole launches) and cm1c_var (one w per var; first k_v of the same launches).
Ensemble: round((1-w) M) clim members (valid launches first) replace the last model members; cases with < 10 valid launches keep the model.
Judged on DEV 2022-23 with rebuild_exp.report (CRPS bands, vario, derived minT / jetmax / shear, ballistic winds, coverage).
Rule (set before running, MASTER_PLAN 0i8): PASS if crps u 0-1 km or crps T 0-1 km is >= 0.5 pt better with CI < 0, no reported cell is
> 0.3 pt worse with CI > 0, and miss5-95 u/v/T moves by <= 0.02. Read-only, CPU."""
import os, sys
import numpy as np, pandas as pd
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global"), os.path.join(ROOT, "data", "kit", "rebuild")]
import earthgram_global as EG
import rebuild_bench as RB
import rebuild_exp as RE
import rv1_vshrink as R1
import cm1_climmix as C1
from tempest.profiles.to_heights import HEIGHTS
K = "data/kit/rebuild/"
MODEL = os.environ.get("CM1_MODEL", "s2_gx19b_i17c")
V = ("u", "v", "T")


def build(X, C, w):
    """X, C {v: (n, M, L)}; w {v: weight on the model} -> mixed {v: (n, M, L)} with whole clim launches (same launch for all vars)."""
    M = X["u"].shape[1]; out = {v: X[v].copy() for v in V}
    ok = np.isfinite(C["u"]).any(2) & np.isfinite(C["T"]).any(2)          # (n, Mc) valid launch
    order = np.argsort(~ok, 1, kind="stable")                             # valid launches first, original order kept
    nv = ok.sum(1)
    for v in V:
        k = int(round((1 - w[v]) * M))
        if k == 0:
            continue
        for i in np.flatnonzero(nv >= 10):
            kk = min(k, nv[i])
            out[v][i, M - kk:] = C[v][i, order[i, :kk]]
    return out


def fit_w(tB, joint):
    """tB {v: terms} -> {v: w}; fair mixture CRPS over all heights, each var normalised by its w = 1 score."""
    sc = {v: np.array([np.nanmean(C1.mix(tB[v], w)) for w in C1.WG]) / np.nanmean(C1.mix(tB[v], 1.0)) for v in V}
    if joint:
        w = C1.WG[int(np.nanargmin(sum(sc.values())))]; return {v: w for v in V}
    return {v: C1.WG[int(np.nanargmin(sc[v]))] for v in V}


def selfcheck():
    r = np.random.default_rng(4)
    X = {v: r.normal(size=(3, 20, 5)) for v in V}; C = {v: r.normal(size=(3, 20, 5)) for v in V}
    C["u"][1, 5:] = np.nan; C["T"][1, 5:] = np.nan                        # case 1: only 5 valid launches -> stays model
    assert all(np.array_equal(build(X, C, {v: 1.0 for v in V})[v], X[v]) for v in V)
    b = build(X, C, {v: 0.0 for v in V})
    assert all(np.array_equal(b[v][[0, 2]], C[v][[0, 2]]) and np.array_equal(b[v][1], X[v][1]) for v in V)
    h = build(X, C, {v: 0.5 for v in V})
    assert all(np.array_equal(h[v][0, :10], X[v][0, :10]) and np.array_equal(h[v][0, 10:], C[v][0, :10]) for v in V)
    print("selfcheck ok")


def judge(cands, y, sel, st):
    """rule cells, same scores / bootstrap as rebuild_exp.report (seeded separately)."""
    rng = np.random.default_rng(3)
    sc = {k: RE.scores(e, y, sel) for k, e in cands.items()}
    cov = {k: RE.coverage(e, y, sel) for k, e in cands.items()}
    out = {}
    for k in cands:
        if k == "model":
            continue
        win, bad, worst = False, [], ""
        for met in sc["model"]:
            base = np.nanmean(sc["model"][met])
            m, lo, hi = EG.boot(sc[k][met] - sc["model"][met], st[sel], rng)
            if met in ("crps u 0-1 km", "crps T 0-1 km") and m / base <= -0.005 and hi < 0:
                win = True
            if m / base > 0.003 and lo > 0:
                bad.append(f"{met} {m / base:+.1%}")
        dc = max(abs(cov[k][f"miss5-95 {v}"] - cov["model"][f"miss5-95 {v}"]) for v in V)
        out[k] = (win and not bad and dc <= 0.02, win, bad, dc)
    return out


def arm(model, c, cl, v3=True):
    """-> DEV-bench ensemble {v: (n, M, L)} of `model` (+ RV1 V3 shrink, k fit on B5 2021) and its B5 2021 mixture terms {v: terms}."""
    cb = pd.read_csv(K + "b5_cases.csv"); fr = (cb.year == 2021).to_numpy(); assert fr.any() and (cb.year[fr] <= 2021).all()
    zb, tb, zc = (np.load(K + f) for f in (f"b5_{model}.npz", "b5_truth.npz", "b5_clim.npz"))
    assert list(zb["case"]) == cb.case.tolist() == list(tb["case"]) == list(zc["case"])
    m = RB.load_model(model, c)
    X, tB = {}, {}
    for v in V:
        Xb, yb, Cb = zb[v][fr].astype(float), tb[v][fr].astype(float), zc[v][fr].astype(float)
        Xd = m[v].astype(float)
        if v3 and v in "uv":   # RV1 V3, k per band fit on B5 2021
            cmb = np.nanmean(Cb, 1); cmb = np.where(np.isfinite(cmb), cmb, np.nanmean(Xb, 1))
            cmd = np.nanmean(cl[v], 1); cmd = np.where(np.isfinite(cmd), cmd, np.nanmean(Xd, 1))
            kp = np.ones(len(HEIGHTS))
            for b in R1.BANDS:
                cols = R1.band_mask(b); kp[cols] = R1.fit_k(Xb, cmb, yb, cols)
            Xb, Xd = R1.shrink(Xb, cmb, kp), R1.shrink(Xd, cmd, kp)
        X[v], tB[v] = Xd, C1.terms(Xb, Cb, yb)
    return X, tB, int(fr.sum())


def main():
    selfcheck()
    c, y, _, cl = RB.load()
    dev = c.year.isin([2022, 2023]).to_numpy(); assert not c.year[dev].isin([2024, 2025, 2026]).any()
    st = c.station.to_numpy()
    X, tB, nfit = arm(MODEL, c, cl)
    print(f"CM1c {MODEL}: fit B5 2021 cases {nfit}, DEV cases {dev.sum()}, stations {len(np.unique(st[dev]))}")
    cands = {"model": X}
    for name, joint in (("cm1c_joint", True), ("cm1c_var", False)):
        w = fit_w(tB, joint); print(f"{name} weights on model: " + " ".join(f"{v}{w[v]:.2f}" for v in V))
        cands[name] = build(X, cl, w)
    RE.report("CM1c whole-profile clim mixture, fit B5 2021 - DEV 2022-23", cands, y, dev, st)
    for k, (ok, win, bad, dc) in judge(cands, y, dev, st).items():
        print(f"{k}: u/T 0-1 km win {win}; cells > 0.3 pt worse with CI > 0: {bad or 'none'}; max |d miss5-95| {dc:.3f}  RULE {'PASS' if ok else 'FAIL'}")


if __name__ == "__main__":
    main()
