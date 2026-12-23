"""Peaks of the 18-34 km detail (s1.186): its rules look at mean squares and pooled rare steps, not at the largest change per flight. The detail is put on every raw balloon's own
values at the served heights (2017-19, the years of its table) and the largest change per flight is compared: wind |change|, T warming, T cooling; ratio made / real of mean, 95 %, 99 %.
Wanted as in s1.201 / s1.202: mean and 95 % within .85-1.15."""
import sys; sys.path[:0] = [".", "scripts/global"]
import glob, os, numpy as np
import v3_s1186_strat_detail_judge as J; from tempest.output import strat_detail as SD
b = SD.load(J.TAB); H = b["served"].astype(float); iH = ((H - J.Z[0]) // 50).astype(int)
P = [dict(np.load(f, allow_pickle=True)) for f in sorted(glob.glob(os.path.join(J.BAL, "*.npz")))]; X = np.concatenate([p["X"] for p in P]).astype(float)[:, :, 200::5]
sid = np.concatenate([p["sid"] for p in P]).astype(str); yr = np.concatenate([p["year"] for p in P]).astype(int); st = J.stations()
k = np.isfinite(X[:, :, iH]).all((1, 2)) & np.isin(yr, (2017, 2018, 2019)) & np.array([s in st for s in sid]); X, sid, yr = X[k], sid[k], yr[k]; lat = np.array([st[s][0] for s in sid]); X[:, 2] += 273.15 if np.nanmedian(X[:, 2]) < 150 else 0
def peaks(Y, m, dz, lo, hi):
    q = dz // 50; z = J.Z[:-q]; w = (z >= lo) & (z + dz <= hi); d = (Y[:, :, q:] - Y[:, :, :-q])[:, :, w]; g = np.isfinite(m[:, :, q:] + m[:, :, :-q])[:, :, w].all(1); use = g.mean(1) > .9; d = np.where(g[:, None], d, 0)[use]
    return np.hypot(d[:, 0], d[:, 1]).max(1), d[:, 2].max(1), -d[:, 2].min(1), np.hypot(d[:, 0], d[:, 1])[g[use]]
print(len(X), "balloons; wind | warming | cooling: ratio of the largest change per flight, mean / 95 % / 99 %")
for seed in (1, 2):
    _, u, v, T = SD.draw(b, lat, X[:, 0][:, iH], X[:, 1][:, iH], X[:, 2][:, iH], np.random.default_rng(seed)); Y = np.stack([u, v, T], 1); print("seed", seed, "served heights kept", np.abs(Y[:, :, iH] - X[:, :, iH]).max() < 1e-6)
    for lo, hi in J.BANDS:
        for dz in (100, 250, 500):
            r, a = peaks(X, X, dz, lo, hi), peaks(Y, X, dz, lo, hi); f = lambda i: "/".join(f"{h(a[i]) / h(r[i]):.2f}" for h in (np.mean, lambda x: np.quantile(x, .95), lambda x: np.quantile(x, .99)))
            print(f"  {lo // 1000}-{hi // 1000} km {dz} m n {len(r[0])} | wind {f(0)} | warm {f(1)} | cool {f(2)} | wind rms {np.sqrt((a[3] ** 2).mean() / (r[3] ** 2).mean()):.2f}")
