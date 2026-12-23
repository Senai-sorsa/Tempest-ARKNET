"""I18: wind along a launch azimuth, c = u sin(az) + v cos(az) (az clockwise from north), scored per height band, DEV 2022-23.
Ratios only (model / Earth-GRAM 2026 CRPS); no absolute GRAM numbers.
Rule (set before the run): the premise "eastward launches face u, where we win; northward face v, where we tie" holds if,
in 5-12 km, ratio(az 90) < ratio(az 0) by >= 2 pts with a station-block bootstrap 95 % CI of the difference excluding 0.
usage: i18_azimuth.py [model=ra78h_tz1k] [gram=dev_gram26m]"""
import sys, numpy as np, pandas as pd
sys.path[:0] = [".", "scripts/global"]
import rebuild_bench as RB
from tempest.profiles.to_heights import HEIGHTS

def crps(e, y):   # e (n, M, L), y (n, L) -> (n, L), NaN where y is NaN
    a = np.mean(np.abs(e - y[:, None]), 1); es = np.sort(e, 1); M = e.shape[1]
    w = (2 * np.arange(1, M + 1) - M - 1)[None, :, None]
    return a - np.sum(w * es, 1) / M ** 2   # E|X-Y|/2 via sorted members

_e = np.random.default_rng(0).standard_normal((2, 7, 3)); _y = np.zeros((2, 3))
_ref = np.mean(np.abs(_e), 1) - 0.5 * np.mean(np.abs(_e[:, :, None] - _e[:, None]), (1, 2))
assert np.allclose(crps(_e, _y), _ref)
arm = sys.argv[1] if len(sys.argv) > 1 else "ra78h_tz1k"; gr = sys.argv[2] if len(sys.argv) > 2 else "dev_gram26m"
c, y, _, _ = RB.load(); dev = c.year.isin([2022, 2023]).to_numpy(); assert not c.year[dev].isin([2024, 2025, 2026]).any()
mo, g = RB.load_model(arm, c), RB.load_model(gr, c); Hh = np.asarray(HEIGHTS)
bands = {"0-1": Hh <= 1000, "1-5": (Hh > 1000) & (Hh <= 5000), "5-12": (Hh > 5000) & (Hh <= 12000), "12-18": Hh > 12000}
st = c.station.to_numpy()[dev]; S = np.unique(st); rng = np.random.default_rng(18)
boot = [rng.choice(len(S), len(S)) for _ in range(1000)]
res = {}
for az in range(0, 180, 15):
    s, k = np.sin(np.radians(az)), np.cos(np.radians(az))
    yc = (y["u"] * s + y["v"] * k)[dev]
    cm = crps((mo["u"] * s + mo["v"] * k)[dev], yc); cg = crps((g["u"] * s + g["v"] * k)[dev], yc)
    row = []
    for b, m in bands.items():
        a1, a2 = np.nanmean(cm[:, m], 1), np.nanmean(cg[:, m], 1); ok = np.isfinite(a1) & np.isfinite(a2)
        ps = np.array([[a1[ok & (st == x)].sum(), a2[ok & (st == x)].sum()] for x in S])   # per-station sums
        res[(az, b)] = (ps, ps[:, 0].sum() / ps[:, 1].sum()); row.append(f"{b} {res[(az, b)][1]:.3f}")
    print(f"az {az:3d}: " + "  ".join(row), flush=True)
p90, p0 = res[(90, "5-12")][0], res[(0, "5-12")][0]
d = np.array([p90[i, 0].sum() / p90[i, 1].sum() - p0[i, 0].sum() / p0[i, 1].sum() for i in boot])
dd = res[(90, "5-12")][1] - res[(0, "5-12")][1]; lo, hi = np.percentile(d, [2.5, 97.5])
print(f"{arm} vs {gr}, 5-12 km: ratio(90) - ratio(0) = {dd:+.3f}, CI [{lo:+.3f}, {hi:+.3f}] -> "
      f"{'PASS' if dd <= -0.02 and hi < 0 else 'FAIL'}; n stations {len(S)}, n cases {dev.sum()}")
