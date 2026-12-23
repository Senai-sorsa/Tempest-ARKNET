"""A8 diagnosis (read-only, DEV 2022-23): per-station T bias (ensemble mean - IGRA) by band for a bench model; Durban vs the rest."""
import os, sys
import numpy as np, pandas as pd
sys.path[:0] = [os.getcwd(), os.path.join(os.getcwd(), "scripts", "global")]
import earthgram_global as EG
K = "data/kit/rebuild/"; mod = sys.argv[1] if len(sys.argv) > 1 else "gx22h_ssruv"; ST = "SFM00068592"
c = pd.read_csv(K + "dev_cases.csv")
y = np.load(K + "dev_truth.npz"); m = np.load(K + mod + ".npz"); assert list(y["case"]) == list(m["case"]) == c.case.tolist()
keep = c.year.isin([2022, 2023]).to_numpy(); c = c[keep].reset_index(drop=True)   # DEV lock: never 2024
H = EG.heights(); B = {"0-1": (0, 1000), "1-5": (1001, 5000), "5-12": (5001, 12000)}
rng = np.random.default_rng(0)
def boot(x, d):   # day-block mean CI
    u, inv = np.unique(d, return_inverse=True); s = np.bincount(inv, x); n = np.bincount(inv)
    b = rng.integers(0, len(u), (2000, len(u))); bt = s[b].sum(1) / n[b].sum(1); return x.mean(), *np.percentile(bt, [2.5, 97.5])
assert abs(boot(np.ones(10), np.arange(10) % 3)[0] - 1) < 1e-12
for v in ("T", "u", "v"):
    for b, (lo, hi) in B.items():
        k = (H >= lo) & (H <= hi)
        e = np.nanmean(m[v][keep][:, :, k].astype(float).mean(1) - y[v][keep][:, k].astype(float), 1)
        ok = np.isfinite(e); st = c.station.to_numpy()
        per = pd.Series(e[ok]).groupby(st[ok]).mean()
        d = ok & (st == ST); r = boot(e[d], c.time_utc.str[:10].to_numpy()[d])
        print(f"{mod} {v} {b:5s} Durban bias {r[0]:+.2f} [{r[1]:+.2f},{r[2]:+.2f}] n {d.sum():3d} | median station {per.median():+.2f}  Durban rank {int((per < per[ST]).sum()) + 1}/{len(per)}")
print("dz note: Durban grid-minus-station ~296 m (GLOBAL_EARTHGRAM_COMPARISON.md)")
