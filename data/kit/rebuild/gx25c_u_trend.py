"""GX25c: is the DEV u-aloft bias (+0.85 m/s at 5-18 km, shared by the 1991-2020 climate bank) a trend the model
could learn, or year-to-year noise? Uses IGRA store data <= 2021 ONLY at the DEV stations (no 2022+ rows read).
Per station: monthly-climatology anomaly of u (5-18 km mean), annual means, pooled over stations.
Rule (before run): a trend term is worth a model experiment only if the <= 2021 linear trend extrapolated to
2022.5 predicts >= +0.4 m/s (half the DEV shift) with a 95 % CI (station-block bootstrap) excluding 0."""
import os, sys
import numpy as np
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import rebuild_bench as RB
c, _, _, _ = RB.load()
sts = sorted(set(c.station[c.year.isin([2022, 2023])]))
rng = np.random.default_rng(0); rows = {}
for s in sts:
    z = np.load(f"data/igra_heights/{s}.npz"); h = z["heights"]; k = (h > 5000) & (h <= 18000)
    t = z["time"]; yr = t.astype("datetime64[Y]").astype(int) + 1970
    keep = (yr >= 1991) & (yr <= 2021)                      # lock: fit/inspect <= 2021 only
    u = np.where(z["u"][keep][:, k] == -32768, np.nan, z["u"][keep][:, k] / 10.0)
    um = np.nanmean(u, 1); yr = yr[keep]; mo = t[keep].astype("datetime64[M]").astype(int) % 12
    clim = np.array([np.nanmean(um[(mo == j) & (yr <= 2020)]) for j in range(12)])
    an = um - clim[mo]
    rows[s] = {y: np.nanmean(an[yr == y]) for y in range(1991, 2022) if np.isfinite(an[yr == y]).sum() > 50}
years = np.arange(1991, 2022)


def fit(sel):
    A = np.array([[rows[s].get(y, np.nan) for y in years] for s in sel]); m = np.nanmean(A, 0); ok = np.isfinite(m)
    b = np.polyfit(years[ok], m[ok], 1); return np.polyval(b, 2022.5), b[0] * 10, m
p, dec, m = fit(sts)
bs = [fit(rng.choice(sts, len(sts)))[0] for _ in range(500)]
print(f"stations {len(sts)}; trend {dec:+.3f} m/s per decade; extrapolated 2022.5 anomaly {p:+.3f} CI {np.percentile(bs, [2.5, 97.5]).round(3)}")
print("annual pooled anomaly 2008-2021:", " ".join(f"{y}:{v:+.2f}" for y, v in zip(years, m) if y >= 2008))
print(f"sd of annual pooled anomaly 1991-2021 {np.nanstd(m):.3f}; DEV shift +0.85 is {0.85/np.nanstd(m):.1f} sd")
print("rule:", "PASS -> trend experiment" if p >= 0.4 and np.percentile(bs, 2.5) > 0 else "FAIL -> not a learnable trend")
