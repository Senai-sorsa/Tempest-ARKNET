"""Does the trained arm show the state-blind-departure signature? b5 set only (2019-21, no DEV or locked years)."""
import numpy as np, pandas as pd, os
R = "data/kit/rebuild/"
c = pd.read_csv(R + "b5_cases.csv"); y = pd.to_datetime(c.time_utc).dt.year
assert y.between(2019, 2021).all(), "b5 holds other years"
H = np.r_[10, 50, 100, 150, 200, 300, 500, 750, 1000, 1250, 1500, 2000, np.arange(2500, 18001, 500)]
K = [int(np.where(H == h)[0][0]) for h in (100, 1000, 5000, 12000, 14000, 15000, 15500, 16000, 16500, 17000, 17500, 18000)]
t = np.load(R + "b5_truth.npz"); z = np.load(R + "b5_gxs_lr4nf4k_s100.npz")
print("truth case order ok:", list(t["case"]) == c.case.tolist() == list(z["case"]), "cases", len(c))
la = np.abs(c.lat.to_numpy())
for v in ("u", "v", "T"):
    X, Y = z[v][..., K], t[v][..., K].astype(float)
    for n, m in (("trop", la < 23.5), ("mid", (la >= 23.5) & (la < 60)), ("polar", la >= 60)):
        x, q = X[m], Y[m]; mu = np.nanmean(x, 1); e = q - mu
        M = x.shape[1]
        print(f"\n{v} {n} n={m.sum()} stations={c.station[m].nunique()}")
        print(" h     ", *[f"{H[k]:6d}" for k in K])
        print(" bias  ", *[f"{b:6.2f}" for b in np.nanmean(-e, 0)])
        r = np.sqrt(np.nanmean(x.var(1, ddof=1), 0) * (1 + 1 / M) / np.nanmean((e - np.nanmean(e, 0)) ** 2, 0))
        print(" spr/err", *[f"{b:6.2f}" for b in r])
        mad = np.nanmean(np.abs(x - q[:, None]), 1); s = np.sort(x, 1)
        w = (2 * np.arange(1, M + 1) - M - 1)[None, :, None]; g = (s * w).sum(1) / (M * (M - 1))
        crps = np.nanmean(mad - g, 0)
        print(" crps  ", *[f"{b:6.2f}" for b in crps])
