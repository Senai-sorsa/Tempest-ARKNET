"""Members above 34 km are too smooth in T (a4_shape.log). Replace F1a's hand-set vertical correlation (6 km Gaussian) by the measured one. Usage: a5_learned_shape.py <coldir> <saber|lidar>
Fit: SABER 2016-2021, true columns, standardized residual (y - mean - curve - cell mean) / F1a sd -> covariance K (21 x 21) per |lat| 0-25/25-50/50-90 x winter/other, shrunk 20 % to the pooled one,
eigenvalues floored. Draw = mean + sd * chol(K) eps. The same K is used in both product modes: live (true column) and any-date (51 columns of other years).
Arms: base (F1a sd, L 6 km), sdk (s1.177 sd factor, L 6 km), KG (one pooled K), KC (K per cell). 102 members each.
RULE (before the run): KC or KG passes if, on SABER DEV and on lidar DEV, in both modes: CRPS of the 2 km change of T >= 5 % below sdk with the CI below 0; CRPS of T 36-70 km not worse than sdk by > 0.5 %;
energy score (levels scaled by the observed sd) not worse (CI above 0 = fail); layers steeper than -9.8 K/km at most twice the observed share. ln rho CRPS and 90 % ranges are reported."""
import glob, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts_upper_34_80"))
from common import *
DR, KIND = (sys.argv + ["", ""])[1:3]
cf = np.load(os.path.join(HERE, "..", "scripts_wind_referee", "curve_fit.npz")); CR, SK = cf["curve"], cf["sdk"]
ok = lambda y: np.where((y > 150) & (y < 330), y, np.nan)


def cell(lat, mon):
    win = np.isin((mon + 6 * (lat < 0)) % 12, [10, 11, 0, 1, 2, 3])
    return np.digitize(abs(lat), [25, 50]) * 2 + win


def cov(a):
    a = np.clip(a, -6, 6); g = np.isfinite(a).astype(float); a = np.nan_to_num(a)
    return (a.T @ a) / (g.T @ g)


def chol(K):
    e, V = np.linalg.eigh(K)
    return np.linalg.cholesky((V * np.maximum(e, 1e-3)) @ V.T)


def crps(E, y):
    f = np.sort(E, 1); M = f.shape[1]; w = (2 * np.arange(M) - M + 1)[None, :, None]
    return abs(E - y[:, None]).mean(1) - (f * w).sum(1) / (M * (M - 1))


def dens(T, T0, p0):
    Tk = np.concatenate([T0[..., None], np.maximum(T, 100)], -1); h = np.r_[34000., ZO]
    return p0[..., None] - G0 / RD * np.cumsum(.5 * (1 / Tk[..., 1:] + 1 / Tk[..., :-1]) * np.diff(h), -1) - np.log(RD * Tk[..., 1:])


def energy(E, y, ys):
    g = np.isfinite(y).astype(float); w = g / ys; e = np.nan_to_num(y); b = 0
    a = np.sqrt((((E - e[:, None]) * w[:, None]) ** 2).sum(2)).mean(1)
    for j in (1, 7, 23, 40):
        b = b + np.sqrt((((E - np.roll(E, j, 1)) * w[:, None]) ** 2).sum(2)).mean(1) / 4
    return np.where(g.sum(1) >= 8, a - .5 * b, np.nan)


if __name__ == "__main__":
    s = load("saber", 2016, 2021); _, m, sd = predict(s); y = ok(s["y"]); c = cell(s["lat"], s["month"].astype(int)); r = (y - m[:, 0] - CR) / sd[:, 0]
    for q in range(6):
        r[c == q] -= np.nanmean(r[c == q], 0)
    KG = cov(r); KC = [.8 * cov(r[c == q]) + .2 * KG for q in range(6)]; LG = chol(KG); LC = np.stack([chol(k) for k in KC])
    if KIND == "saber":
        print("sd factor learned, pooled", np.sqrt(np.diag(KG)).round(2)); C = KG / np.sqrt(np.outer(np.diag(KG), np.diag(KG)))
        for a in (2, 7, 12):
            print(f"  correlation from {36+2*a} km at lag 2,4,6,8,12,16 km", [round(C[a, a + l], 2) for l in (1, 2, 3, 4, 6, 8) if a + l < 21])
    R6 = np.exp(-.5 * ((ZO[:, None] - ZO[None]) / 6000.) ** 2) + 1e-9 * np.eye(21); L6 = np.linalg.cholesky(R6)
    D = load(KIND, 2022, 2023); F = [np.load(f) for f in sorted(glob.glob(os.path.join(DR, "c_*.npz")))]
    P = F[0]["P"]; X = np.concatenate([f["X"] for f in F]); ID = np.concatenate([f["id"] for f in F])
    q = np.where(P[:, 0] == dict(saber=0, lidar=1)[KIND])[0]; g = np.isin(ID[:, 0], q); X, ID = X[g], ID[g]
    o = np.lexsort((ID[:, 2], ID[:, 1], ID[:, 0])); X, ID = X[o], ID[o]; assert (ID[::51, 0] == q).all()
    p = P[ID[:, 0]]; MD = np.array([0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334]); mo = (p[:, 4] // 3).astype(int); n = len(q); k = P[q, 1].astype(int)
    _, ma, sa = uf.predict(uf.load(), dict(X=np.nan_to_num(X), lat=p[:, 2], lon=p[:, 3], hour=p[:, 5] * 12., month=mo, doy=(p[:, 4] % 3 * 10 + MD[mo]).astype(int)))
    T34a, p34a = (X[:, v, uf.K34].reshape(n, 51).astype(float) for v in (0, 4)); d = {a: b[k] for a, b in D.items()}; _, mt, st = predict(d)
    y = ok(d["y"]); lr = d["lr"]; cc = cell(d["lat"], d["month"].astype(int)); day = d["day"]; ys = np.nanstd(y, 0)
    eps = np.random.default_rng(1).standard_normal((n, 102, 21))
    for mode in ("live", "any-date"):
        if mode == "live":
            m0, s0 = (np.repeat(v[:, None, 0], 102, 1) for v in (mt, st)); T0, p0 = (np.repeat(d["X"][:, v, uf.K34].astype(float)[:, None], 102, 1) for v in (0, 4))
        else:
            m0, s0 = (np.repeat(v[:, 0].reshape(n, 51, 21), 2, 1) for v in (ma, sa)); T0, p0 = np.repeat(T34a, 2, 1), np.repeat(p34a, 2, 1)
        A = dict(base=eps @ L6.T, sdk=(eps @ L6.T) * SK, KG=eps @ LG.T, KC=np.einsum("nmk,nlk->nml", eps, LC[cc])); res = {}
        for a, e in A.items():
            E = m0 + CR + s0 * e; o = {}; lo, hi = np.quantile(E, [.05, .95], 1); inn = np.where(np.isfinite(y), (y >= lo) & (y <= hi), np.nan)
            cr = crps(E, y); o["T"] = np.nanmean(cr[:, bi(36, 70)], 1); o["T top"] = np.nanmean(cr[:, bi(68, 76)], 1); o["cov"] = [np.nanmean(inn[:, bi(*h)]) for h in BANDS]
            for l in (1, 2, 4):
                dy = y[:, l:] - y[:, :-l]; dE = E[:, :, l:] - E[:, :, :-l]; o[f"d{2*l}"] = np.nanmean(crps(dE, dy)[:, :18 - l], 1)
                g = np.isfinite(dy); o[f"r{2*l}"] = dE.var(1)[g].mean() / ((dy - dE.mean(1)) ** 2)[g].mean()
            o["energy"] = energy(E, y, ys); R = dens(E, T0, p0); o["lnrho"] = np.nanmean(crps(R, lr)[:, bi(36, 70)], 1)
            lo, hi = np.quantile(R, [.05, .95], 1); inn = np.where(np.isfinite(lr), (lr >= lo) & (lr <= hi), np.nan); o["rcov"] = [np.nanmean(inn[:, bi(*h)]) for h in BANDS] if np.isfinite(lr).any() else []
            g = np.isfinite(np.diff(y, axis=1)); o["steep"] = float((np.diff(E, axis=2) / 2 < -9.8).mean(1)[g].mean()); res[a] = o
        dy = np.diff(y, axis=1) / 2; print(f"\n{KIND} DEV {mode} n {n}; observed layers steeper than 9.8 K/km {(dy < -9.8)[np.isfinite(dy)].mean():.4f}; (change vs sdk [95 % CI] %)")
        for a, o in res.items():
            f = lambda v: "-" if not np.isfinite(o[v]).any() else f"{np.nanmean(o[v]):.4g}" + ("" if a == "sdk" else " ({:+.1f} [{:+.1f},{:+.1f}])".format(*boot_ratio(o[v], res["sdk"][v], day)))
            print(f"  {a:4s} T {f('T')} | T 68-76 {f('T top')} | d2 {f('d2')} | d4 {f('d4')} | d8 {f('d8')} | energy {f('energy')} | lnrho {f('lnrho')}")
            print(f"       step var drawn/seen 2,4,8 km {o['r2']:.2f} {o['r4']:.2f} {o['r8']:.2f} | T in 90 % {np.round(o['cov'], 3)} | rho in 90 % {np.round(o['rcov'], 3)} | steep {o['steep']:.4f}", flush=True)
