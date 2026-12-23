"""TR1 + TR2 (2026-12-12, final investigation): does the profile stack (generator G + RV1 V3 + CM1c) transfer across regions?
Read-only, CPU, DEV 2022-23 scores only; every fit uses B5 2021 only (no holdout stations, no 2024+).
Regions (station latitude): trop |lat| <= 23.5, Nmid 23.5..60 N, Smid 23.5..60 S, polar |lat| > 60.
TR1: per region, full vs base (ra78h_tz1k) and leave-one-out (-CM1c, -V3, -S2) on the same metrics as stack_cm1c.py (0i9), station-block bootstrap.
     Also the pooled change re-weighted by Earth-area share of each region (the bench has 14/44 polar stations).
TR2: leave-one-region-out (LORO): V3 k and CM1c w refit on B5 2021 WITHOUT region R's stations, applied to R's DEV cases, vs the pooled fit.
Rules (set before the run):
  TR1 transfer: in every region, full vs base has no metric worse with CI > 0, and the u/v/T 0-1 km mean change is <= 0 in every region.
      A layer is 'local-only' in region R if removing it IMPROVES R by >= 0.2 pt of base with CI < 0 (the layer hurts there).
  TR2 transfer: in every region, LORO-fit full vs pooled-fit full: no metric worse by > 0.3 pt of base with CI > 0.
    python -E data/kit/rebuild/fi/tr1_region.py [G]     (run from the repo root; G default gx22k_tfade3_s100)"""
import os, sys
import numpy as np, pandas as pd
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global"), os.path.join(ROOT, "data", "kit", "rebuild")]
import earthgram_global as EG
import rebuild_bench as RB
import rebuild_exp as RE
import cm1c_profile as CP
from cm1c_profile import R1, C1, HEIGHTS
V = CP.V; K = CP.K
AREA = {"trop": np.sin(np.radians(23.5)), "Nmid": (np.sin(np.radians(60)) - np.sin(np.radians(23.5))) / 2,
        "Smid": (np.sin(np.radians(60)) - np.sin(np.radians(23.5))) / 2, "polar": 1 - np.sin(np.radians(60))}   # Earth-area shares, sum 1


def region(lat):
    a = np.abs(lat)
    return np.select([a <= 23.5, (a <= 60) & (lat > 0), (a <= 60) & (lat < 0)], ["trop", "Nmid", "Smid"], "polar")


def arm(model, c, cl, v3=True, drop=None, keep=None):
    """cm1c_profile.arm with an optional region `drop`: its stations are left out of the B5 2021 fit (k and the mixture terms).
    keep (TR5, opt-in): fit on region `keep`'s stations only."""
    cb = pd.read_csv(K + "b5_cases.csv"); fr = (cb.year == 2021).to_numpy().copy()
    if drop is not None:
        fr &= region(cb.lat.to_numpy()) != drop
    if keep is not None:
        fr &= region(cb.lat.to_numpy()) == keep
    assert fr.any() and (cb.year[fr] <= 2021).all()
    zb, tb, zc = (np.load(K + f) for f in (f"b5_{model}.npz", "b5_truth.npz", "b5_clim.npz"))
    assert list(zb["case"]) == cb.case.tolist() == list(tb["case"]) == list(zc["case"])
    m = RB.load_model(model, c); X, tB = {}, {}
    for v in V:
        Xb, yb, Cb = zb[v][fr].astype(float), tb[v][fr].astype(float), zc[v][fr].astype(float)
        Xd = m[v].astype(float)
        if v3 and v in "uv":
            cmb = np.nanmean(Cb, 1); cmb = np.where(np.isfinite(cmb), cmb, np.nanmean(Xb, 1))
            cmd = np.nanmean(cl[v], 1); cmd = np.where(np.isfinite(cmd), cmd, np.nanmean(Xd, 1))
            kp = np.ones(len(HEIGHTS))
            for b in R1.BANDS:
                cols = R1.band_mask(b); kp[cols] = R1.fit_k(Xb, cmb, yb, cols)
            Xb, Xd = R1.shrink(Xb, cmb, kp), R1.shrink(Xd, cmd, kp)
        X[v], tB[v] = Xd, C1.terms(Xb, Cb, yb)
    return X, tB


def full(model, c, cl, v3=True, drop=None, keep=None):
    X, tB = arm(model, c, cl, v3, drop, keep); w = CP.fit_w(tB, True)
    return CP.build(X, cl, w), w["u"]


def selfcheck(c, cl):
    """arm(drop=None) must equal cm1c_profile.arm exactly (same fit rows)."""
    a, b = arm("ra78h_tz1k", c, cl), CP.arm("ra78h_tz1k", c, cl)
    assert all(np.array_equal(a[0][v], b[0][v], equal_nan=True) for v in V)
    assert set(region(np.array([0., 30., -30., 70., -80.]))) == {"trop", "Nmid", "Smid", "polar"} and abs(sum(AREA.values()) - 1) < 1e-12
    print("selfcheck ok")


def main():
    G = sys.argv[1] if len(sys.argv) > 1 else "gx22k_tfade3_s100"
    c, y, _, cl = RB.load()
    dev = c.year.isin([2022, 2023]).to_numpy(); assert not c.year[dev].isin([2024, 2025, 2026]).any()
    st = c.station.to_numpy(); rg = region(c.lat.to_numpy())
    selfcheck(c, cl)
    cands = {"base": RB.load_model("ra78h_tz1k", c), "full": full(G, c, cl)[0], "-CM1c": arm(G, c, cl)[0],
             "-V3": full(G, c, cl, v3=False)[0], "-S2": full("ra78h_tz1k", c, cl)[0]}
    for R in AREA:                                       # TR2 arms: refit without region R (only R's cases are scored from it)
        cands[f"loro_{R}"], w = full(G, c, cl, drop=R); print(f"  LORO {R}: CM1c joint w {w:.2f}")
    sc = {k: RE.scores(e, y, dev) for k, e in cands.items()}
    s_dev, r_dev = st[dev], rg[dev]
    mets = list(sc["base"]); rng = np.random.default_rng(3)
    tr1_ok, tr2_ok, local, rows = True, True, [], []
    print(f"\n### TR1 / TR2  G = {G}, DEV 2022-23, n = {dev.sum()}  (% of base; [95 % station-bootstrap CI])")
    for R in AREA:
        k = r_dev == R; n_st = len(np.unique(s_dev[k]))
        print(f"\n== region {R}: {k.sum()} cases, {n_st} stations, Earth-area share {AREA[R]:.2f}")
        for met in mets:
            b0 = np.nanmean(sc["base"][met][k])
            m, lo, hi = EG.boot(sc["full"][met][k] - sc["base"][met][k], s_dev[k], rng)
            loo = {}
            for L in ("-CM1c", "-V3", "-S2"):
                m2, lo2, hi2 = EG.boot(sc[L][met][k] - sc["full"][met][k], s_dev[k], rng); loo[L] = (m2 / b0, lo2 / b0, hi2 / b0)
                if m2 / b0 <= -0.002 and hi2 < 0:
                    local.append(f"{R} {L[1:]} hurts {met} ({m2 / b0:+.2%})")
            m3, lo3, hi3 = EG.boot(sc[f"loro_{R}"][met][k] - sc["full"][met][k], s_dev[k], rng)
            bad1 = lo > 0 or (met in ("crps u 0-1 km", "crps v 0-1 km", "crps T 0-1 km") and m > 0)
            bad2 = m3 / b0 > 0.003 and lo3 > 0
            tr1_ok &= not bad1; tr2_ok &= not bad2
            rows.append((R, met, m / b0))
            print(f"  {met:22s} full {m / b0:+.2%} [{lo / b0:+.2%},{hi / b0:+.2%}]{' !' if bad1 else ''} | LOO " +
                  " ".join(f"{L} {a:+.2%}" for L, (a, _, _) in loo.items()) + f" | LORO-pooled {m3 / b0:+.2%} [{lo3 / b0:+.2%},{hi3 / b0:+.2%}]{' !' if bad2 else ''}")
    df = pd.DataFrame(rows, columns=["region", "met", "rel"]).pivot(index="met", columns="region", values="rel")
    pooled = {met: np.nanmean(sc["full"][met] - sc["base"][met]) / np.nanmean(sc["base"][met]) for met in mets}
    area = (df * pd.Series(AREA)).sum(1)
    print("\n== pooled (bench station mix) vs Earth-area-weighted change, full vs base")
    for met in mets:
        print(f"  {met:22s} pooled {pooled[met]:+.2%}  area-weighted {area[met]:+.2%}  spread over regions {df.loc[met].min():+.2%} .. {df.loc[met].max():+.2%}")
    print(f"\nlocal-only layers: {local or 'none'}")
    print(f"TR1 RULE {'PASS' if tr1_ok else 'FAIL'} (full vs base transfers to every region); TR2 RULE {'PASS' if tr2_ok else 'FAIL'} (LORO fit within 0.3 pt)")


if __name__ == "__main__":
    main()
