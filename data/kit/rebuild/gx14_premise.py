"""GX14 premise: does ra78h_tz1k's T 0-1 km error depend on solar time (DEV 2022-23 only)?
Rule (set before the run): premise holds if day-minus-night T 0-1 km bias |d| > 0.3 K with 95 % bootstrap CI excluding 0,
OR day/night CRPS ratio outside [0.87, 1.15] with CI excluding 1. Else GX14 (sol inputs) is a dead end: no residual diurnal signal."""
import sys, numpy as np, pandas as pd
sys.path[:0] = [".", "scripts/global"]
import rebuild_bench as RB
from tempest.profiles.to_heights import HEIGHTS

def crps(e, y):   # e (n, M), y (n,) -> (n,) fair-ish energy form
    return np.mean(np.abs(e - y[:, None]), 1) - 0.5 * np.mean(np.abs(e[:, :, None] - e[:, None, :]), (1, 2))

assert abs(crps(np.zeros((1, 4)), np.zeros(1))[0]) < 1e-12
c = pd.read_csv(RB.CASES); z = np.load("data/kit/rebuild/dev_truth.npz"); assert list(z["case"]) == c.case.tolist()
dev = c.year.isin([2022, 2023]).to_numpy(); assert not c.year[dev].isin([2024, 2025, 2026]).any()
lo = np.asarray(HEIGHTS) <= 1000
t = pd.to_datetime(c.time_utc); sh = (t.dt.hour + c.lon / 15) % 24
day = dev & (sh >= 9) & (sh <= 17); night = dev & ((sh >= 21) | (sh <= 5))
yT = z["T"].astype(float)
rng = np.random.default_rng(0)
for arm in sys.argv[1:]:
    m = RB.load_model(arm, c)["T"]
    b = np.nanmean((np.nanmean(m, 1) - yT)[:, lo], 1)
    cr = np.nanmean(np.stack([crps(m[:, :, j], yT[:, j]) for j in np.where(lo)[0]], 1), 1)
    ok = ~np.isnan(b) & ~np.isnan(cr); D, N = np.where(day & ok)[0], np.where(night & ok)[0]
    bs = [(b[rng.choice(D, len(D))].mean() - b[rng.choice(N, len(N))].mean(), cr[rng.choice(D, len(D))].mean() / cr[rng.choice(N, len(N))].mean()) for _ in range(2000)]
    bs = np.array(bs); q = np.percentile(bs, [2.5, 97.5], 0)
    print(f"{arm}: n day {len(D)} night {len(N)}; bias day {b[D].mean():+.2f} night {b[N].mean():+.2f} K, d {b[D].mean()-b[N].mean():+.2f} CI [{q[0,0]:+.2f},{q[1,0]:+.2f}];"
          f" CRPS day {cr[D].mean():.3f} night {cr[N].mean():.3f}, ratio {cr[D].mean()/cr[N].mean():.3f} CI [{q[0,1]:.3f},{q[1,1]:.3f}]")
