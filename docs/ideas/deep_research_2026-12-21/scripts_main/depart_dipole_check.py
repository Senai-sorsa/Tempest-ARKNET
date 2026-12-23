"""Independent check of breakthrough_lit F1/F3: is the tropical T departure (balloon - ERA5) same-signed over the column, and how much is a fixed station offset?
Own code, bank only (no net). Rule set first: F1's reading holds if corr(5-10 km, 12.5-17 km layer mean) of the departure is > +.3 in 0-25 deg, also after leaving out the
largest 1 % of rows; F3 holds if the unbiased between-station share of the column-mean variance is >= .40. CPU. Run from the repo root."""
import numpy as np, sys, os
sys.path.insert(0, os.getcwd())
from tempest.profiles.to_heights import HEIGHTS
z = np.asarray(HEIGHTS, float)
with np.load("data/train/depart_bank.npz") as d:
    print({k: d[k].shape for k in d.files}); x = d["depart"][:, 2].astype(float); lat = d["lat"].astype(float); mon = d["month"]
    names = [str(q) for q in d["vars"]] if "vars" in d.files else None
print("vars", names, "T sd by height 1/5/10/15/18 km", [round(x[:, np.argmin(abs(z - h))].std(), 2) for h in (1000, 5000, 10000, 15000, 18000)])
lo, up = (z >= 5000) & (z < 10000), (z >= 12500) & (z <= 17000)
rng = np.random.default_rng(0)
for nm, a, b in (("0-25", 0, 25), ("25-55", 25, 55), ("55-90", 55, 90.1)):
    m = (abs(lat) >= a) & (abs(lat) < b); X = x[m]; st = np.unique(lat[m], return_inverse=True)[1]; mo = mon[m]
    X = X - np.stack([X[mo == q].mean(0) if (mo == q).any() else np.zeros(len(z)) for q in range(1, 13)])[mo - 1]   # month mean out
    A, B, C = X[:, lo].mean(1), X[:, up].mean(1), X.mean(1); n = st.max() + 1
    c = np.corrcoef(A, B)[0, 1]; k = abs(C) < np.quantile(abs(C), .99); ct = np.corrcoef(A[k], B[k])[0, 1]
    idx = [np.flatnonzero(st == s) for s in range(n)]
    bs = [np.corrcoef(A[j], B[j])[0, 1] for j in (np.concatenate([idx[i] for i in rng.integers(0, n, n)]) for _ in range(300))]
    nn = np.array([len(i) for i in idx]); mu = np.array([C[i].mean() for i in idx]); big = nn >= 5
    within = sum(((C[i] - C[i].mean()) ** 2).sum() for i in idx) / (len(C) - n)
    between = np.average((mu[big] - np.average(mu[big], weights=nn[big])) ** 2, weights=nn[big]) - within * big.sum() / nn[big].sum()
    wc = lambda P: P - (np.bincount(st, P) / nn)[st]
    print(f"{nm}: n {len(C)} stations {n} | corr {c:+.3f} [{np.percentile(bs,2.5):+.3f},{np.percentile(bs,97.5):+.3f}] trimmed {ct:+.3f} within-station {np.corrcoef(wc(A),wc(B))[0,1]:+.3f} | col var {C.var():.3f} within {within:.3f} between(unbiased) {between:.3f} share {between/(between+within):.2f} | top 1% share {np.sort((C-C.mean())**2)[-len(C)//100:].sum()/((C-C.mean())**2).sum():.2f}")
