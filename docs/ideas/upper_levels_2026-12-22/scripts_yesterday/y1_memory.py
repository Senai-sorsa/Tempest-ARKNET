"""How long does the error of F1a (true column, s1.177 curve) stay alike at one place? Lidar, consecutive nights. If yesterday's measurement tells today's error, live mode can use satellite passes of the last days.
Fit 2000-2021, look 2022-23. RULE before the run: worth a satellite download if the last night (1-2 days old), scaled by a factor fitted on 2021 or earlier per band and season, lowers the rms of the error at 50-70 km by at least 5 % on 2022-23 nights, CI below 0."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts_upper_34_80"))
from common import *
CR = np.load(os.path.join(HERE, "..", "scripts_wind_referee", "curve_fit.npz"))["curve"]


def get(a, b):
    d = load("lidar", a, b); _, m, sd = predict(d); y = np.where((d["y"] > 150) & (d["y"] < 330), d["y"], np.nan); r = y - m[:, 0] - CR
    g = np.isfinite(d["lat"]) & np.isfinite(d["lon"]); return r[g], d["day"][g].astype(int), d["lat"][g], d["lon"][g], d["month"][g].astype(int)


def pairs(q, lags):
    r, day, la, lo, mo = q; s = np.round(la, 1) * 1000 + np.round(lo, 1); I, J = [], []
    for u in np.unique(s):
        i = np.where(s == u)[0]; D = day[i][:, None] - day[i][None]; a, b = np.where(np.isin(D, lags)); I += list(i[a]); J += list(i[b])
    return np.array(I, int), np.array(J, int)


F, D = get(2000, 2021), get(2022, 2023); print("nights fit", len(F[0]), "look", len(D[0]), "sites", len(np.unique(np.round(F[2], 1))), len(np.unique(np.round(D[2], 1))))
nm = [f"{a}-{b}" for a, b in BANDS]; band = lambda r: np.stack([np.nanmean(np.where(np.isfinite(r[:, bi(*h)]), r[:, bi(*h)], np.nan), 1) for h in BANDS], 1)
import warnings; warnings.simplefilter("ignore")
base = np.stack([np.nanmean(F[0][np.round(F[2]) == s], 0) for s in np.unique(np.round(F[2]))]); us = np.unique(np.round(F[2]))
for q in (F, D):                                      # fixed error of the site removed, so only the changing part counts
    for k, s in enumerate(us):
        q[0][np.round(q[2]) == s] -= base[k]
for t, q in (("fit years", F), ("2022-23", D)):
    print("\ncorrelation of the band-mean error with the same site N days earlier,", t, "| bands", nm)
    b = band(q[0]); win = np.isin((q[4] + 6 * (q[2] < 0)) % 12, [10, 11, 0, 1, 2, 3])
    for l in ([1], [2], [3], [4, 5], [6, 7, 8], [9, 10, 11, 12], [18, 19, 20, 21, 22], [28, 29, 30, 31, 32]):
        i, j = pairs(q, l); o = f"  {l[0]:2d}-{l[-1]:2d} d n {len(i):5d}"
        for w in (True, False):
            o += " | winter " if w else " | other "
            for h in range(4):
                k = np.isfinite(b[i, h] + b[j, h]) & (win[i] == w); o += f" {np.corrcoef(b[i, h][k], b[j, h][k])[0, 1]:+.2f}" if k.sum() > 40 else "    - "
        print(o)
i, j = pairs(F, [1, 2]); K = np.full((2, 21), np.nan); wf = lambda q, i: np.isin((q[4][i] + 6 * (q[2][i] < 0)) % 12, [10, 11, 0, 1, 2, 3]).astype(int)
sm = lambda r: np.stack([np.nanmean(r[:, max(0, k - 2):k + 3], 1) for k in range(21)], 1)      # 10 km mean of the old error: short waves do not last
for w in (0, 1):
    for z in range(21):
        a, c = sm(F[0])[j, z], F[0][i, z]; k = np.isfinite(a + c) & (wf(F, i) == w); K[w, z] = (a[k] * c[k]).sum() / (a[k] ** 2).sum()
i, j = pairs(D, [1, 2]); o = np.lexsort((-D[1][j], i)); i, j = i[o], j[o]; f = np.r_[True, i[1:] != i[:-1]]; i, j = i[f], j[f]; new = D[0][i] - K[wf(D, i)] * np.nan_to_num(sm(D[0])[j]); old = D[0][i]; print("\nfactor, 36-76 km step 8: other", K[0, ::4].round(2), "winter", K[1, ::4].round(2))
rng = np.random.default_rng(0); u, c = np.unique(D[1][i] // 10, return_inverse=True)
for w, t in ((None, "all"), (1, "winter"), (0, "other")):
    s = f"  rms change with last night, 2022-23, {t}:"
    for h in BANDS + [(50, 70)]:
        k = np.ones(len(i), bool) if w is None else wf(D, i) == w; A, B = (np.where(k, np.nansum(x[:, bi(*h)] ** 2 * np.isfinite(new[:, bi(*h)]), 1), 0) for x in (new, old)); a, b = np.bincount(c, A), np.bincount(c, B); g = rng.integers(0, len(u), (1000, len(u))); v = (np.sqrt(a[g].sum(1) / b[g].sum(1)) - 1) * 100
        s += f" | {h[0]}-{h[1]} {(np.sqrt(a.sum() / b.sum()) - 1) * 100:+.1f} [{np.quantile(v, .025):+.1f},{np.quantile(v, .975):+.1f}]"
    print(s, "n", int(k.sum()))
