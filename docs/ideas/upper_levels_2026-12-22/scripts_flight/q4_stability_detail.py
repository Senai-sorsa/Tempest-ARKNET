"""New fine temperature detail 0-18 km (replaces the shear-sheet T' in realism="flight"). Fault (q3): right rms, wrong shape: real profiles have thin sharp
warm steps and capped cooling, the served detail has it backwards. Here the detail is drawn as STABILITY of 50 m layers, s = dT/dz + g/cp:
d = s - (segment mean of s) comes from the real distribution of d given band and segment mean (table), ranked by a normal field a that is linked along
height (lag likeness) and to the drawn wind shear of the same layer (sheets), then centred per segment so every model height keeps its value.
Fit 2017-18 raw sondes, judged once on 2019 with DRAWN wind detail (s1.201 repair), two seeds.
Rules, set before the judge run, bands 0-2 / 2-10 / 10-18 km: (1) rms of T change over 50 / 100 / 250 m within .9-1.1; (2) largest warming and largest cooling
over 50 and 100 m, mean and 95 %, within .85-1.15; (3) share of layers with Ri < .25 (50 m) within .8-1.2; (4) share of layers cooling faster than 12 K/km
not above 1.5 x real. Usage: python q4_stability_detail.py [judge]"""
import glob, sys
import numpy as np
from scipy.special import ndtri, ndtr
sys.path.insert(0, "scripts/global"); sys.path.insert(0, ".")
D = "docs/ideas/upper_levels_2026-12-22/scripts_flight/"
src = open(D + "q1_detail_on_recipe.py", encoding="utf8").read().split('print("PART 1')[0]; exec(src)
src = open(D + "q2_detail_peaks.py", encoding="utf8").read(); exec("SR" + src.split("\nSR")[1].split("\ndef segl")[0])
GAM = 9.8; ZC = np.arange(50., 18000.1, 50.); J5 = np.searchsorted(FINE, ZC); MIDL = .5 * (ZC[1:] + ZC[:-1])
LS = np.searchsorted(H, MIDL, side="right") - 1; LB = sg.BAND_OF_SEG[LS]; NL = len(MIDL)
CNT = np.bincount(LS, minlength=len(H) - 1); CL = CNT[LS]; QP = np.r_[.0005, .002, .005, np.arange(.01, 1, .01), .995, .998, .9995]
CLS = (CL <= 2, (CL > 2) & (CL < 10), CL >= 10); NB = 15


def load(ys):
    A, la, mo = [], [], []
    for f in sorted(glob.glob("data/kit/rebuild/gx21_raw_t/*.npz")):
        z = np.load(f); X = z["X"]; ok = np.isin(z["year"], ys) & np.isfinite(X).all((1, 2)) & (z["dz"] < 12)
        A.append(X[ok]); la.append(z["lat"][ok]); mo.append(z["month"][ok])
    X = np.concatenate(A).astype(float); X[:, 2] += 273.15 if np.median(X[:, 2]) < 150 else 0
    return X, np.concatenate(la), np.concatenate(mo)


def segmean(x):
    return np.stack([x[:, LS == k].mean(1) if CNT[k] else np.zeros(len(x)) for k in range(len(H) - 1)], 1)[:, LS]


def lay(u, v, T):
    """stability s (K/km) and vector wind shear w (m/s per km) of every 50 m layer"""
    s = np.diff(T[:, J5], axis=1) / .05 + GAM
    return s, np.hypot(np.diff(u[:, J5], axis=1), np.diff(v[:, J5], axis=1)) / .05


def score(x):
    return ndtri((np.argsort(np.argsort(x.ravel())).reshape(x.shape) + .5) / x.size)


def wnorm(w):
    """shear of the layer against its segment as a normal score per band"""
    q = np.log(np.maximum(w, .05)) - np.log(np.maximum(segmean(w), .05)); o = np.zeros_like(q)
    for b in range(3):
        k = (LB == b) & (CL > 1); o[:, k] = score(q[:, k])
    return o


def fit(X, seed=1):
    s, w = lay(X[:, 0], X[:, 1], X[:, 2]); sb = segmean(s); d = s - sb; a = np.zeros_like(d); wn = wnorm(w)
    P = dict(edges=[], q=[], rho=[], ac=[])
    for b in range(3):
        k = (LB == b) & (CL > 1); x, m = d[:, k].ravel(), sb[:, k].ravel()
        e = np.quantile(m, np.linspace(0, 1, NB + 1)); i = np.clip(np.searchsorted(e, m) - 1, 0, NB - 1)
        P["edges"].append([np.median(m[i == j]) for j in range(NB)]); P["q"].append([np.quantile(x[i == j], QP) for j in range(NB)])
        r = np.empty_like(x)
        for j in range(NB):
            q = np.where(i == j)[0]; r[q] = score(x[q])
        a[:, k] = r.reshape(len(d), -1); K = np.where(k)[0]; P["rho"].append(np.corrcoef(a[:, k].ravel(), wn[:, k].ravel())[0, 1])
        P["ac"].append([np.mean([(a[:, i] * a[:, i + L]).mean() for i in K[:-L] if i + L in K]) for L in range(1, 9)])
    P = {k: np.array(v) for k, v in P.items()}; P["k"] = np.ones((3, 3))
    print("link to shear per band", P["rho"].round(2), "| likeness 50-400 m", P["ac"].round(2).tolist())
    for _ in range(3):   # size lost by the centring, per band and segment length class
        d2 = lay(X[:, 0], X[:, 1], draw(P, X[:, 0], X[:, 1], sg._node_interp(X[:, 2]), np.random.default_rng(seed)))[0]; d2 = d2 - segmean(d2)
        for b in range(3):
            for c, kc in enumerate(CLS):
                k = kc & (LB == b) & (CL > 1)
                if k.any(): P["k"][b, c] *= d[:, k].std() / d2[:, k].std()
    print("size factors", P["k"].round(2).tolist()); return P


def draw(P, u, v, Tl, rng):
    """Tl (n, len(FINE)) straight-line T; u, v with their fine detail -> T with fine detail, every model height kept"""
    n = len(u); s, w = lay(u, v, Tl); wn = wnorm(w); sb = segmean(s); a = np.zeros((n, NL)); xi = rng.standard_normal((n, NL)); d = np.zeros((n, NL))
    for b in range(3):
        k = np.where(LB == b)[0]; m = len(k); r = P["rho"][b]
        ac = np.r_[1 - r ** 2, P["ac"][b] - r ** 2 * np.array([np.mean(wn[:, k[:-L]] * wn[:, k[L:]]) for L in range(1, 9)]), np.zeros(m)][:m]
        e, V = np.linalg.eigh(ac[abs(np.arange(m)[:, None] - np.arange(m))]); L = V * np.sqrt(np.maximum(e, 1e-6))
        L *= (np.sqrt(ac[0]) / np.sqrt((L ** 2).sum(1)))[:, None]; a[:, k] = r * wn[:, k] + xi[:, k] @ L.T
        p = np.clip(ndtr(a[:, k]), QP[0], QP[-1]); tab = P["q"][b]
        g = np.interp(sb[:, k], P["edges"][b], np.arange(float(NB))); j = np.minimum(g.astype(int), NB - 2); f = g - j
        ip = np.clip(np.interp(p, QP, np.arange(len(QP))), 0, len(QP) - 1.001); q = ip.astype(int); h = ip - q
        t = lambda jj: tab[jj, q] * (1 - h) + tab[jj, q + 1] * h
        d[:, k] = t(j) * (1 - f) + t(j + 1) * f
    d[:, CL < 2] = 0; cl = np.select(CLS, [0, 1, 2]); d = (d - segmean(d)) * P["k"][LB, cl]
    t = np.c_[np.zeros(n), np.cumsum(d * .05, 1)]
    return Tl + np.stack([np.interp(FINE, ZC, r) for r in t])


def tst(u, v, T):
    o = {}; s, w = lay(u, v, T); Ri = 9.8 / T[:, J5[:-1]] * s / 1e3 / np.maximum((w / 1e3) ** 2, 1e-9)
    for bi, (b, (lo, hi)) in enumerate(BAND.items()):
        k = (LB == bi) & (MIDL > 200); o[b, "Ri"] = (Ri[:, k] < .25).mean(); o[b, "steep"] = (s[:, k] < GAM - 12).mean(); o[b, "inv"] = (s[:, k] > GAM + 5).mean()
        for dz in (50, 100, 250):
            m = dz // 10; q = T[:, m:] - T[:, :-m]; x = q[:, (FINE[:-m] >= max(lo, 50)) & (FINE[m:] <= hi)]
            o[b, dz] = (np.sqrt((x ** 2).mean()), x.max(1), -x.min(1))
    return o


def table(nm, a, t):
    r2 = lambda x, y: f"{x.mean() / y.mean():.2f}/{np.quantile(x, .95) / np.quantile(y, .95):.2f}/{np.quantile(x, .99) / np.quantile(y, .99):.2f}"
    ok = True; g = lambda x, lo, hi: lo <= x <= hi
    for b in BAND:
        print(f"  {nm:7s}{b:6s}" + " | ".join(f"{d} m rms {a[b, d][0] / t[b, d][0]:.2f} warm {r2(a[b, d][1], t[b, d][1])} cool {r2(a[b, d][2], t[b, d][2])}" for d in (50, 100, 250))
              + f" | Ri<.25 x{a[b, 'Ri'] / t[b, 'Ri']:.2f} (real {t[b, 'Ri']:.3f}) steeper than 12 K/km {a[b, 'steep']:.4f} real {t[b, 'steep']:.4f} warm layers {a[b, 'inv']:.3f} real {t[b, 'inv']:.3f}", flush=True)
        ok &= all(g(a[b, d][0] / t[b, d][0], .9, 1.1) for d in (50, 100, 250)) and g(a[b, "Ri"] / t[b, "Ri"], .8, 1.2) and a[b, "steep"] <= 1.5 * t[b, "steep"] + 1e-4
        ok &= all(g(f(a[b, d][i]) / f(t[b, d][i]), .85, 1.15) for d in (50, 100) for i in (1, 2) for f in (np.mean, lambda x: np.quantile(x, .95)))
    return bool(ok)


def run(P, X, la, mo, seed):
    t = tst(X[:, 0], X[:, 1], X[:, 2]); Tl = sg._node_interp(X[:, 2])
    u, v = srv((X[:, :2], la, mo, X[:, 2][:, sg.NODE]), [.5, .4, .2], [0, .8, .8], seed)
    table("served", tst(u, v, Tl + sg.tprime(u, v, Tl, np.random.default_rng([seed, 109]))), t)
    return table("new", tst(u, v, draw(P, u, v, Tl, np.random.default_rng([seed, 109]))), t)


if __name__ == "__main__":
    X, la, mo = load([2017, 2018]); print("fit sondes", len(X)); P = fit(X); np.savez(D + "q4_stability.npz", **P)
    print("FIT YEARS"); run(P, X, la, mo, 5)
    if "judge" in sys.argv:
        X, la, mo = load([2019]); print("JUDGE 2019", len(X)); print("PASS" if all([run(P, X, la, mo, s) for s in (6, 7)]) else "FAIL")
