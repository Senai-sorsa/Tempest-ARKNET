"""What makes the column-mean part of the T departure (balloon - ERA5 bank): between-station offsets, or day-to-day differences at one station?
Raw bank (years as built for training), no factor 1.4 applied, nothing fitted for use. Station = unique bank latitude (approximation: two
stations with the same latitude merge).
READING RULE set before the run: if removing each station's own mean removes at least half of the tropical column-mean variance, the term is mostly
a station offset (bias of radiosonde type, elevation or grid point) and should not be drawn as weather; otherwise it is a day-to-day difference."""
import numpy as np
from tempest.profiles.to_heights import HEIGHTS
from tempest.generator.train import PROFILE
H = np.asarray(HEIGHTS, float); d = np.load("data/train/depart_bank.npz"); T = d["depart"][:, list(PROFILE).index("T")].astype(np.float64); lat, mon = d["lat"], d["month"]
lo, hi = (H >= 5000) & (H <= 10000), (H >= 12500) & (H <= 17000)
f = np.stack([T[:, lo].mean(1), T[:, hi].mean(1), T.mean(1)], 1)
def dm(x, g):
    u, g = np.unique(g, return_inverse=True); n = np.bincount(g); return x - np.stack([np.bincount(g, x[:, k]) for k in range(x.shape[1])], 1)[g] / n[g, None]
for z, a, b in (("0-25", 0, 25), ("25-55", 25, 55), ("55-90", 55, 91)):
    q = (abs(lat) >= a) & (abs(lat) < b); x, l, m = f[q], lat[q], mon[q]
    print(z, "rows", q.sum(), "stations", len(np.unique(l)))
    for tag, y in (("total", x - x.mean(0)), ("within station", dm(x, l)), ("within station x month", dm(x, l * 1e3 + m))):
        k = np.abs(y[:, 2]); p = np.sort(k ** 2)[::-1]
        print(f"  {tag:24s} var lo {y[:,0].var():.3f} hi {y[:,1].var():.3f} col {y[:,2].var():.3f} corr(lo,hi) {np.corrcoef(y[:,0], y[:,1])[0,1]:+.2f} | share of col var in the largest 1 % of rows {p[:len(p)//100].sum()/p.sum():.2f}, col sd by quantiles (q84-q16)/2 {np.diff(np.quantile(y[:,2],[.16,.84]))[0]/2:.2f} K")
