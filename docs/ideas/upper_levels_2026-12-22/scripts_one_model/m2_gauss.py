"""Is the dependence between layers Gaussian? DEV 2022-23 (look only), residuals of the class regressions fitted 2005-2021.
Reported: excess kurtosis of the residual inside a class (0 = Gaussian); how much the squared residual size of one layer predicts that of the
next (correlation of log energies, 0 when jointly Gaussian with fixed covariance); spread of the 34 km link's error between the calmest and
most disturbed fifth of columns (disturbance = energy of the 20-34 km anomaly). Worth using if kurtosis > 1 or the ratio > 1.3."""
from om import *
tr, te = load(2005, 2021), load(2022, 2023); q = np.load(C + "/anom.npz"); R, Rt = q["R"], q["Rt"]; day = te["day"]
def links(I, O):
    e = np.zeros((len(Rt), len(O))); w = np.zeros(len(Rt))
    for c in range(20):
        a, b = tr["cls"] == c, te["cls"] == c; r = Ridge(R[a][:, I].astype(float), R[a][:, O].astype(float), 1e-3); s = (R[a][:, O] - r(R[a][:, I].astype(float))).std(0)
        e[b] = (Rt[b][:, O] - r(Rt[b][:, I].astype(float))) / s; w[b] = ((Rt[b][:, I] / R[a][:, I].std(0)) ** 2).mean(1)
    return e, w
u, g = np.unique(day, return_inverse=True); W = np.random.default_rng(0).integers(0, len(u), (500, len(u)))
def boot(f):                               # f(rows) with whole days drawn
    by = [np.flatnonzero(g == i) for i in range(len(u))]; v = [f(np.concatenate([by[i] for i in w])) for w in W[:200]]; return f(np.arange(len(g))), *np.percentile(v, [2.5, 97.5])
for nm, I, O in (("link 1: 16-18 -> 20-34", ix(TOP3), ix(MID)), ("link 2: 20-34 -> 36-74", ix(MID), ix(UP))):
    e, w = links(I, O); print(nm); nz = len(O) // 3
    for v in range(3):
        x = e[:, v * nz:(v + 1) * nz]; print("  ", "TUV"[v], "excess kurtosis %5.2f [%5.2f, %5.2f]" % boot(lambda r: np.mean((x[r] ** 4).mean(0) / (x[r] ** 2).mean(0) ** 2 - 3)))
    E = np.log((e ** 2).mean(1)); print("   correlation of log input energy and log error energy %.2f [%.2f, %.2f]" % boot(lambda r: np.corrcoef(np.log(w[r]), E[r])[0, 1]))
    k = np.zeros(len(w), int)
    for c in range(20): b = np.flatnonzero(te["cls"] == c); k[b] = np.argsort(np.argsort(w[b])) * 5 // len(b)
    print("   error sd, most disturbed fifth / calmest fifth %.2f [%.2f, %.2f]" % boot(lambda r: np.sqrt((e[r][k[r] == 4] ** 2).mean() / (e[r][k[r] == 0] ** 2).mean())))
