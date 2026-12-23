"""Interim repair of the DEFAULT 0-18 km members (bundle_v3 = dev_model), no refit: only WHICH member holds which value changes, so every single-height score stays exactly as it is.
Templates = b5 balloons 2019-21, the M nearest by standardised mean state, never from the case's own station.
  full  : rank order of u, v, T copied from the templates at all heights (v3_simschaake.shuffle)
  blend : order score = member's own normal score smoothed over height + the template's normal score minus its smooth part, so the network keeps its large-scale links and only the short waves come from balloons
Bank state = member mean of the recipe network on b5 (no b5 run of the old bundle exists): a stand-in, mean states are close.
Rule (set before the run, DEV 2022-23 look only): balloons above the runs' 95 % level <= .08 on all five shears; every shear score better than the default, range below 0; landing energy score not worse than the default by over .5 % from any height; load index and top wind not worse.
Writes <out>/dm_full.npz, dm_blend.npz (2022-23 rows only, others NaN). Score with f1_landing.py / f3_peaks.py."""
import sys; sys.path[:0] = [".", "scripts/global"]
import numpy as np, pandas as pd, rebuild_bench as RB, earthgram_global as EG, v3_simschaake as SS
from scipy.ndimage import gaussian_filter1d
from scipy.stats import norm
out = sys.argv[1]; K = "data/kit/rebuild/"; V = ("u", "v", "T"); H = EG.heights()
cb = pd.read_csv("data/kit/rebuild/b5_cases.csv"); assert cb.year.max() <= 2021
yb = dict(np.load(K + "b5_truth.npz")); zb = dict(np.load(K + "b5_gxs_lr4nf4k_s100.npz")); assert list(yb["case"]) == list(zb["case"]) == cb.case.tolist()
raw = np.all([np.isfinite(yb[v]).all(1) for v in V], 0); T = {v: yb[v].astype(float) for v in V}; mb = np.concatenate([zb[v].mean(1) for v in V], 1); raw &= np.isfinite(mb).all(1)
mu, sd = mb[raw].mean(0), mb[raw].std(0) + 1e-6; bank = np.flatnonzero(raw); bs = cb.station.to_numpy()[bank]
c = pd.read_csv(RB.CASES); z = dict(np.load(K + "dev_model.npz")); assert list(z["case"]) == c.case.tolist()
dev = np.flatnonzero(c.year.isin([2022, 2023]).to_numpy()); M = z["u"].shape[1]; st = c.station.to_numpy(); lev = np.arange(len(H))
print("cases", len(dev), "members", M, "bank", len(bank), "same-station templates left out:", np.isin(bs, st[dev]).sum())
zg = np.linspace(0, 1, 121); g = zg * np.log1p(H[-1] / 500.); hx = np.log1p(H / 500.)          # even grid in log height: smoothing width grows with height
def smooth(s, w=5.):
    f = np.stack([np.interp(g, hx, r) for r in s]); f = gaussian_filter1d(f, w, axis=1, mode="nearest"); return np.stack([np.interp(hx, g, r) for r in f])
ns = lambda r: norm.ppf((r + .5) / M)
R = {a: {v: np.full(z[v].shape, np.nan, np.float32) for v in V} for a in ("full", "blend")}
fb = (mb[bank] - mu) / sd
for i in dev:
    x = {v: z[v][i].astype(float) for v in V}
    if not all(np.isfinite(x[v]).all() for v in V): continue
    q = (np.concatenate([x[v].mean(0) for v in V]) - mu) / sd; d = ((fb - q) ** 2).sum(1); d[bs == st[i]] = np.inf; nb = bank[np.argsort(d)[:M]]
    for v in V:
        t = T[v][nb]; R["full"][v][i] = SS.shuffle(x[v], t, lev); a = ns(SS.ranks(x[v], 0)); b = ns(SS.ranks(t, 0)); s = smooth(a) + b - smooth(b)
        R["blend"][v][i] = np.take_along_axis(np.sort(x[v], 0), SS.ranks(s, 0), 0)
for a, r in R.items():
    k = dev[np.isfinite(r["u"][dev]).all((1, 2))]
    for v in V: assert np.allclose(np.sort(r[v][k], 1), np.sort(z[v][k], 1), atol=1e-3)
    np.savez(f"{out}/dm_{a}.npz", case=z["case"], **r)
    lap = lambda q: (np.diff(q[..., ::1], axis=-1) / np.diff(H) * 1e3)
    print(a, "cases", len(k), "T step size over height, members / default (median over heights): %.2f" % np.median(lap(r["T"][k]).std((0, 1)) / lap(z["T"][k]).std((0, 1))))
