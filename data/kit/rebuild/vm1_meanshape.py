"""VM1 (2026-12-09): where does the v 0-1 km gap live, mean or shape? VS1 (station route) and VD1 (spread) are closed; the S2 + RV1 V3
v 0-1 km score is close to the station climatology's. Swap arms below 1 km, B5 2021 and DEV 2022-23 alike:
  A "clim mean": model anomalies (members - model mean) + clim mean;  B "clim shape": clim anomalies + model mean;
  Bs: B with clim anomalies rescaled to the model spread (pure shape, same width); W: model anomalies rescaled to the clim width.
Rule (set before, MASTER_PLAN 0in): premise PASS for an arm if it beats S2 + V3 on DEV v 0-1 km by >= 0.3 pt with station-block CI < 0
AND it also beats it on B5 2021 (same sign, >= 0.3 pt). PASS A -> model-side mean input (station-mean wind prior); PASS B/Bs -> model-side
shape (non-Gaussian / skew) head; FAIL all -> neither part holds the gap alone. Read-only, CPU; no 2024-26 data."""
import os, sys
import numpy as np, pandas as pd
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global"), os.path.join(ROOT, "data", "kit", "rebuild")]
import earthgram_global as EG
import rebuild_bench as RB
import rv1_vshrink as R1
from vs1_station_route import crps_low, LOW, H, K, MODEL


def resample(C, M):
    """clim members (n, Mc, L) -> M members by cycling the finite ones per case (keeps NaN where a case has none)."""
    n, Mc, L = C.shape; out = np.full((n, M, L), np.nan)
    for i in range(n):
        ok = np.flatnonzero(np.isfinite(C[i]).any(1))
        if len(ok):
            out[i] = C[i, ok[np.arange(M) % len(ok)]]
    return out


def swap(X, C, arm):
    """v < 1 km only; levels/cases with no clim keep the model."""
    out = X.copy(); Cm = resample(C, X.shape[1])
    mx, mc = np.nanmean(X[:, :, LOW], 1, keepdims=True), np.nanmean(Cm[:, :, LOW], 1, keepdims=True)
    ax, ac = X[:, :, LOW] - mx, Cm[:, :, LOW] - mc
    if arm == "A":
        new = ax + mc
    elif arm == "W":                       # model anomalies rescaled to the clim width: pure width swap
        new = ax * np.nanstd(ac, 1, keepdims=True) / np.maximum(np.nanstd(ax, 1, keepdims=True), 1e-6) + mx
    else:
        if arm == "Bs":
            ac = ac * np.nanstd(ax, 1, keepdims=True) / np.maximum(np.nanstd(ac, 1, keepdims=True), 1e-6)
        new = ac + mx
    out[:, :, LOW] = np.where(np.isfinite(new), new, X[:, :, LOW])
    return out


def selfcheck():
    r = np.random.default_rng(0); X = r.normal(size=(3, 6, len(H))); C = r.normal(5, 3, size=(3, 4, len(H)))
    a = swap(X, C, "A"); assert np.allclose(np.mean(a[:, :, LOW], 1), np.mean(resample(C, 6)[:, :, LOW], 1))
    assert np.allclose(np.std(a[:, :, LOW], 1), np.std(X[:, :, LOW], 1))
    b = swap(X, C, "Bs"); assert np.allclose(np.mean(b[:, :, LOW], 1), np.mean(X[:, :, LOW], 1))
    assert np.allclose(np.std(b[:, :, LOW], 1), np.std(X[:, :, LOW], 1))
    assert np.allclose(a[:, :, ~LOW], X[:, :, ~LOW])
    w = swap(X, C, "W"); assert np.allclose(np.std(w[:, :, LOW], 1), np.std(resample(C, 6)[:, :, LOW], 1))
    print("selfcheck ok")


def main():
    selfcheck()
    c, y, _, cl = RB.load()
    dev = c.year.isin([2022, 2023]).to_numpy(); assert not c.year[dev].isin([2024, 2025, 2026]).any()
    cb = pd.read_csv(K + "b5_cases.csv"); fr = (cb.year == 2021).to_numpy(); assert (cb.year[fr] <= 2021).all()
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
    Xd, yd, Cd, std = Xd[dev], y["v"][dev].astype(float), cl["v"][dev].astype(float), c.station.to_numpy()[dev]
    stb = cb.station.to_numpy()[fr]
    print(f"VM1 {MODEL} + V3, v 0-1 km fair CRPS: B5 2021 model {np.nanmean(crps_low(Xb, yb)):.3f} clim {np.nanmean(crps_low(Cb, yb)):.3f}; "
          f"DEV model {np.nanmean(crps_low(Xd, yd)):.3f} clim {np.nanmean(crps_low(Cd, yd)):.3f}")
    rng = np.random.default_rng(3); res = {}
    for arm in ("A", "B", "Bs", "W"):
        out = []
        for X, Y, C, st in ((Xb, yb, Cb, stb), (Xd, yd, Cd, std)):
            sm, sa = crps_low(X, Y), crps_low(swap(X, C, arm), Y)
            d, lo, hi = EG.boot(sa - sm, st, rng); base = np.nanmean(sm)
            out.append((100 * d / base, 100 * lo / base, 100 * hi / base))
        (pb, _, _), (pd_, lo, hi) = out
        res[arm] = pd_ <= -0.3 and hi < 0 and pb <= -0.3
        print(f"  arm {arm:2s}: B5 2021 {pb:+.2f} %; DEV {pd_:+.2f} % [{lo:+.2f}, {hi:+.2f}]{'  PASS' if res[arm] else ''}")
    print(f"RULE {'PASS ' + ','.join(a for a in res if res[a]) if any(res.values()) else 'FAIL'}")


if __name__ == "__main__":
    main()
