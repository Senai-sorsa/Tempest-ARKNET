"""VD1b (2026-12-09): VD1 variant 2 (0il). VD1 found pooled v 0-1 km dispersion calibrated (spread-skill 1.02 / 1.00); errors may cancel
across conditions. Strata: local solar day (06-18 h) / night x warm / cold half-year (hemisphere-aware: warm = Apr-Sep north, Oct-Mar
south). Per stratum: spread-skill on B5 2021 and DEV 2022-23, and a spread scale k fit on B5 2021 (VD1 grid) applied to DEV.
Rule (set before, MASTER_PLAN 0il): premise PASS if the stratified-k arm improves DEV v 0-1 km fair CRPS by >= 0.3 pt with station-block
CI < 0 AND >= 2 strata show persistent dispersion error (same side of 1 by >= 5 % on both B5 2021 and DEV). Read-only, CPU."""
import os, sys
import numpy as np, pandas as pd
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global"), os.path.join(ROOT, "data", "kit", "rebuild")]
import earthgram_global as EG
import rebuild_bench as RB
import rv1_vshrink as R1
from vs1_station_route import crps_low, H, K, MODEL
from vd1_vspread import stretch, ssr, GRID


def strata(df):
    """0..3 = (night/day) * 2 + (cold/warm)."""
    t = pd.to_datetime(df.time_utc)
    hr = (t.dt.hour + df.lon.to_numpy() / 15.0) % 24
    day = ((hr >= 6) & (hr < 18)).to_numpy()
    mo = t.dt.month.to_numpy(); nwarm = (mo >= 4) & (mo <= 9)
    warm = np.where(df.lat.to_numpy() >= 0, nwarm, ~nwarm)
    return day.astype(int) * 2 + warm.astype(int)


def selfcheck():
    df = pd.DataFrame({"time_utc": ["2021-07-01 12:00", "2021-07-01 00:00", "2021-01-01 12:00", "2021-07-01 12:00"],
                       "lon": [0.0, 0.0, 0.0, 180.0], "lat": [45.0, 45.0, 45.0, -45.0]})
    assert strata(df).tolist() == [3, 1, 2, 0], strata(df)   # noon summer N; midnight summer N; noon winter N; midnight winter S
    assert tercile(np.array([0., 1.5, 5.]), np.array([1., 2.])).tolist() == [0, 1, 2]
    print("selfcheck ok")


NAMES = ["night-cold", "night-warm", "day-cold", "day-warm"]
MODE = os.environ.get("VD1_STRATA", "diurnal")   # 0im variant 3: "speed" = terciles of model ens-mean wind speed < 1 km (B5 2021 cuts)
LOW = H < 1000


def speed(u, v):
    """(n, M, L) u, v -> per-case ens-mean wind speed below 1 km."""
    return np.nanmean(np.hypot(np.nanmean(u[:, :, LOW], 1), np.nanmean(v[:, :, LOW], 1)), 1)


def tercile(sp, cuts):
    return np.searchsorted(cuts, sp)          # 0, 1, 2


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
    Xd, yd, std = Xd[dev], y["v"][dev].astype(float), c.station.to_numpy()[dev]
    gb, gd = strata(cb[fr]), strata(c[dev])
    if MODE == "speed":
        spb, spd = speed(zb["u"][fr].astype(float), zb["v"][fr].astype(float)), speed(m["u"].astype(float), m["v"].astype(float))[dev]
        cuts = np.nanquantile(spb, [1 / 3, 2 / 3]); gb, gd = tercile(spb, cuts), tercile(spd, cuts)
        NAMES[:3] = ["calm", "mid", "windy"]; print(f"speed tercile cuts (B5 2021) {cuts.round(2)} m/s")
    ng = 3 if MODE == "speed" else 4
    R = Xd.copy(); npers = 0
    print(f"VD1b {MODEL} + V3: stratum  nB5  nDEV  ssr_B5  ssr_DEV  k_fit")
    for g in range(ng):
        kb, kd = gb == g, gd == g
        if kb.sum() < 20 or kd.sum() < 20:
            print(f"  {NAMES[g]}: too few cases ({kb.sum()}, {kd.sum()}), k = 1"); continue
        sc = [np.nanmean(crps_low(stretch(Xb[kb], k), yb[kb])) for k in GRID]; kf = GRID[int(np.argmin(sc))]
        rb, rd = ssr(Xb[kb], yb[kb]), ssr(Xd[kd], yd[kd])
        pers = (rb - 1) * (rd - 1) > 0 and abs(rb - 1) >= 0.05 and abs(rd - 1) >= 0.05; npers += pers
        R[kd] = stretch(Xd[kd], kf)
        print(f"  {NAMES[g]:10s} {kb.sum():4d} {kd.sum():5d}  {rb:.3f}   {rd:.3f}   {kf}{'  persistent' if pers else ''}")
    sm, sr = crps_low(Xd, yd), crps_low(R, yd)
    d, lo, hi = EG.boot(sr - sm, std, np.random.default_rng(3)); base = np.nanmean(sm)
    print(f"DEV v 0-1 km fair CRPS {base:.3f}; stratified-k vs model {100 * d / base:+.2f} % [{100 * lo / base:+.2f}, {100 * hi / base:+.2f}]")
    okr = 100 * d / base <= -0.3 and hi < 0 and npers >= 2
    print(f"persistent strata {npers}; RULE {'PASS' if okr else 'FAIL'}")


if __name__ == "__main__":
    main()
