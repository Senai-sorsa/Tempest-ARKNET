"""1) the s1.201 repair with each sonde's REAL temperature; 2) peaks of the added fine temperature detail (0-10 km): largest temperature change over
50 / 100 / 250 m (warming and cooling with height apart), 2019 sondes, served and repaired wind. Constants from q2 (2017-18), nothing fitted here.
Fault line set before: a ratio outside .9-1.1 for the mean or 95 % peak."""
import glob, sys
import numpy as np
sys.path.insert(0, "scripts/global"); sys.path.insert(0, ".")
D = "docs/ideas/upper_levels_2026-12-22/scripts_flight/"; src = open(D + "q1_detail_on_recipe.py", encoding="utf8").read().split('print("PART 1')[0]; exec(src)
src = open(D + "q2_detail_peaks.py", encoding="utf8").read(); exec("SR" + src.split("\nSR")[1].split("\ndef segl")[0])
A, la, mo = [], [], []
for f in sorted(glob.glob("data/kit/rebuild/gx21_raw_t/*.npz")):
    z = np.load(f); X = z["X"]; ok = (z["year"] == 2019) & np.isfinite(X).all((1, 2)) & (z["dz"] < 12); A.append(X[ok]); la.append(z["lat"][ok]); mo.append(z["month"][ok])
X, la, mo = np.concatenate(A).astype(float), np.concatenate(la), np.concatenate(mo); T = X[:, 2]; T = T + 273.15 if np.median(T) < 150 else T; print("sondes with T", len(X), "T at 10 m / 10 km", T[:, 0].mean().round(1), T[:, 999].mean().round(1))
Dd = (X[:, :2], la, mo, T[:, sg.NODE]); R0 = stats(X[:, 0], X[:, 1]); arms = dict(served=(SR, [0, 0, 0]), repair=([.5, .4, .2], [0, .8, .8])); Tl = sg._node_interp(T)
def tst(T):
    o = {}
    for d in (50, 100, 250):
        k = d // 10; q = T[:, k:] - T[:, :-k]
        for b in ("0-2", "2-10"): lo, hi = BAND[b]; w = q[:, (FINE[:-k] >= lo) & (FINE[k:] <= hi)]; o[d, b] = (np.sqrt((w ** 2).mean()), w.max(1), -w.min(1))
    return o
t0 = tst(T); fT = lambda a, b: f"{a.mean() / b.mean():.2f}/{np.quantile(a, .95) / np.quantile(b, .95):.2f}/{np.quantile(a, .99) / np.quantile(b, .99):.2f}"
for nm, (s, r) in arms.items():
    for seed in (2, 3):
        u, v = srv(Dd, s, r, seed); print(nm, "seed", seed); show("wind", stats(u, v), R0); t = tst(Tl + sg.tprime(u, v, Tl, np.random.default_rng([seed, 109])))
        for d in (50, 100, 250): print(f"  T {d} m  " + " | ".join(f"{b}: rms {t[d, b][0] / t0[d, b][0]:.2f} warming peak mean/95/99 {fT(t[d, b][1], t0[d, b][1])} cooling {fT(t[d, b][2], t0[d, b][2])}" for b in ("0-2", "2-10")), flush=True)
t = tst(Tl); print("no T detail")
for d in (50, 100, 250): print(f"  T {d} m  " + " | ".join(f"{b}: rms {t[d, b][0] / t0[d, b][0]:.2f} warming {fT(t[d, b][1], t0[d, b][1])} cooling {fT(t[d, b][2], t0[d, b][2])}" for b in ("0-2", "2-10")))
