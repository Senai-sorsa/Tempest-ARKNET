"""VS1 (2026-12-09): premise test for a model-side near-surface v input (0i9 open on v 0-1 km). Climate mode has no weather state, so the
v 0-1 km gap is about each station's wind climate. Question: are there stations where the station balloon climatology beats the S2 + RV1 V3
model on v 0-1 km, and is that persistent out of time? Stations are picked on B5 2021 only (clim fair CRPS <= 0.95 x model, >= 3 cases);
on DEV 2022-23, v below 1 km at those stations is replaced by the clim launches (whole-launch clim members, same as CM1c at w = 0).
Rule (set before, MASTER_PLAN 0ih): premise PASS if the routed arm improves DEV v 0-1 km fair CRPS by >= 0.3 pt with station-block CI < 0
vs S2 + V3, and >= 2/3 of the picked stations are also clim-better on DEV. PASS -> queue a station/terrain-direction input (model-side);
FAIL -> the v 0-1 km gap is not a station-climate shape problem. Read-only, CPU."""
import os, sys
import numpy as np, pandas as pd
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global"), os.path.join(ROOT, "data", "kit", "rebuild")]
import earthgram_global as EG
import rebuild_bench as RB
import rv1_vshrink as R1
from tempest.profiles.to_heights import HEIGHTS
from tempest.scoring.score import crps_fair
K = "data/kit/rebuild/"; H = np.asarray(HEIGHTS, float); LOW = H < 1000
MODEL = os.environ.get("CM1_MODEL", "s2_gx19b_i17c")
PICK_YEARS = [int(x) for x in os.environ.get("VS1_YEARS", "2021").split(",")]   # 0ij variant 3: 2019,2020,2021 (default 2021 = 0ih)


def crps_low(E, y):
    """(n, M, L), (n, L) -> per-case mean fair CRPS below 1 km (NaN members / levels ignored by the caller's masks)."""
    s = np.where(np.isfinite(y), crps_fair(np.nan_to_num(E), np.nan_to_num(y)), np.nan)
    return np.nanmean(s[:, LOW], 1)


def pick(st, cm, cc, ratio=0.95, nmin=3):
    """stations with sum clim CRPS <= ratio x sum model CRPS over >= nmin valid cases."""
    out = []
    for s in np.unique(st):
        k = (st == s) & np.isfinite(cm) & np.isfinite(cc)
        if k.sum() >= nmin and cc[k].sum() <= ratio * cm[k].sum():
            out.append(s)
    return out


def selfcheck():
    st = np.array(["a"] * 4 + ["b"] * 4 + ["c"] * 2); cm = np.ones(10); cc = np.r_[np.full(4, .9), np.full(4, 1.0), np.full(2, .5)]
    assert pick(st, cm, cc) == ["a"]                       # b not better enough, c too few cases
    print("selfcheck ok")


def main():
    selfcheck()
    c, y, _, cl = RB.load()
    dev = c.year.isin([2022, 2023]).to_numpy(); assert not c.year[dev].isin([2024, 2025, 2026]).any()
    cb = pd.read_csv(K + "b5_cases.csv"); fr = cb.year.isin(PICK_YEARS).to_numpy(); assert (cb.year[fr] <= 2021).all()
    zb, tb, zc = (np.load(K + f) for f in (f"b5_{MODEL}.npz", "b5_truth.npz", "b5_clim.npz"))
    m = RB.load_model(MODEL, c)
    Xb, yb, Cb = zb["v"][fr].astype(float), tb["v"][fr].astype(float), zc["v"][fr].astype(float)
    Xd = m["v"].astype(float)
    cmb = np.nanmean(Cb, 1); cmb = np.where(np.isfinite(cmb), cmb, np.nanmean(Xb, 1))
    cmd = np.nanmean(cl["v"], 1); cmd = np.where(np.isfinite(cmd), cmd, np.nanmean(Xd, 1))
    kp = np.ones(len(H))
    for b in R1.BANDS:
        cols = R1.band_mask(b); kp[cols] = R1.fit_k(Xb, cmb, yb, cols)
    Xb, Xd = R1.shrink(Xb, cmb, kp), R1.shrink(Xd, cmd, kp)
    stb = cb.station.to_numpy()[fr]
    sel = pick(stb, crps_low(Xb, yb), crps_low(Cb, yb))
    print(f"VS1 {MODEL}: B5 {PICK_YEARS} cases {fr.sum()}, stations picked (clim <= 0.95 x model, v 0-1 km): {len(sel)} {sel}")
    Xd, Cd, yd, std = Xd[dev], cl["v"][dev].astype(float), y["v"][dev].astype(float), c.station.to_numpy()[dev]
    sm, scl = crps_low(Xd, yd), crps_low(Cd, yd)
    R = Xd.copy(); r = np.isin(std, sel)
    ok = np.isfinite(Cd).any(2).sum(1) >= 10
    R[np.ix_(r & ok, np.arange(R.shape[1]), np.flatnonzero(LOW))] = Cd[np.ix_(r & ok, np.arange(R.shape[1]), np.flatnonzero(LOW))]
    sr = crps_low(R, yd)
    d, lo, hi = EG.boot(sr - sm, std, np.random.default_rng(3)); base = np.nanmean(sm)
    same = [s for s in sel if np.nansum(scl[std == s]) < np.nansum(sm[std == s])]
    print(f"DEV cases {dev.sum()}, routed cases {(r & ok).sum()}; v 0-1 km fair CRPS model {base:.3f}, clim {np.nanmean(scl):.3f}")
    print(f"routed vs model: {100 * d / base:+.2f} % [{100 * lo / base:+.2f}, {100 * hi / base:+.2f}]; picked stations clim-better on DEV: {len(same)}/{len(sel)} {same}")
    for s in sel:
        k = std == s; print(f"  {s}: DEV n {k.sum()} model {np.nanmean(sm[k]):.3f} clim {np.nanmean(scl[k]):.3f}")
    okr = len(sel) > 0 and 100 * d / base <= -0.3 and hi < 0 and len(same) >= 2 * len(sel) / 3
    print(f"RULE {'PASS' if okr else 'FAIL'}")


if __name__ == "__main__":
    main()
