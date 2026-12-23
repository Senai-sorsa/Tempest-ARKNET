"""PX1 (2026-12-09, premise for GX-CS1 0iq/0ir, set before the GX-CS1 result): do the ss_ inputs carry information the S2 model lacks?
Per DEV 2022-23 case: model width = SD of the S2 members' 0-1 km mean v; station width = ss_v_sd (full 1991-2020 bank, as the bench feeds it);
gap = fair CRPS(S2, v 0-1 km) - fair CRPS(station clim bank). Report Spearman rho(model width, ss_v_sd) and rho(log(ss_v_sd / model width), gap)
with a station-block bootstrap CI. Rule: PASS (inputs informative) if rho(log ratio, gap) >= 0.15 with CI > 0; rho(widths) alone is context.
Read-only, CPU; DEV only, no 2024-26 data."""
import os, sys
import numpy as np
from scipy.stats import spearmanr
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global"), os.path.join(ROOT, "data", "kit", "rebuild")]
import pandas as pd
import rebuild_bench as RB
import add_station_shape_feature as SS
from vs1_station_route import crps_low, LOW, MODEL


def block_rho(a, b, st, rng, n=1000):
    u = np.unique(st); idx = {s: np.flatnonzero(st == s) for s in u}; r = []
    for _ in range(n):
        k = np.concatenate([idx[s] for s in rng.choice(u, len(u))]); r.append(spearmanr(a[k], b[k])[0])
    return spearmanr(a, b)[0], *np.nanpercentile(r, [2.5, 97.5])


def main():
    rng = np.random.default_rng(0)
    a = rng.normal(size=400); s = np.repeat(np.arange(40), 10)
    assert block_rho(a, a + 0.1 * rng.normal(size=400), s, rng, 50)[1] > 0.9   # selfcheck: near-identical series -> rho CI near 1
    c, y, _, cl = RB.load()
    dev = c.year.isin([2022, 2023]).to_numpy(); assert not c.year[dev].isin([2024, 2025, 2026]).any()
    c = c[dev].reset_index(drop=True)
    X = RB.load_model(MODEL, RB.load()[0])["v"][dev].astype(float)
    Y, C = y["v"][dev].astype(float), cl["v"][dev].astype(float)
    wm = np.nanstd(np.nanmean(X[:, :, LOW], 2), 1, ddof=1)
    ss = SS.values(c.station.astype(str).to_numpy(), pd.to_datetime(c.time_utc).to_numpy(), loo=False)[:, SS.NAMES.index("ss_v_sd")]
    gap = crps_low(X, Y) - crps_low(C, Y)
    k = np.isfinite(wm) & np.isfinite(gap) & (ss > 0) & (wm > 0); st = c.station.to_numpy()[k]
    print(f"PX1 {MODEL}, DEV 2022-23, n {k.sum()} of {len(k)}; median model width {np.median(wm[k]):.2f}, ss_v_sd {np.median(ss[k]):.2f} m/s; mean gap {gap[k].mean():+.3f}")
    r = block_rho(wm[k], ss[k], st, rng); print(f"rho(model width, ss_v_sd) {r[0]:+.3f} [{r[1]:+.3f}, {r[2]:+.3f}]")
    r = block_rho(np.log(ss[k] / wm[k]), gap[k], st, rng); print(f"rho(log ss/model width, gap) {r[0]:+.3f} [{r[1]:+.3f}, {r[2]:+.3f}]")
    print("PX1", "PASS" if r[0] >= 0.15 and r[1] > 0 else "FAIL")


if __name__ == "__main__":
    main()
