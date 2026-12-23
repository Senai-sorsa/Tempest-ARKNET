"""S2. Which vertical scales still carry skill at each lead, and does the net already use that (Wiener filter; Backus-Gilbert resolution)?
36 even heights .5-18 km, departures from a climatology fitted on 2021 truth (place mean shrunk to zone + zone yearly wave), orthogonal cosine transform (wavelength 36 km / k).
Per lead and k, on 2021: truth coefficient = a_k + b_k raw forecast + c_k net shift. Test on 2022 against ERA5.
Arms (CRPS, same sd up to one factor per height x lead from 2021): 0 served; G dull shift + scale per height x lead; F Wiener map per scale; L the full 36 x 36 ridge map of the served departure.
Kill rule (before the run): alive only if F vs G <= -1 % with interval below 0 in at least 4 of the 9 u, v, T bands (1-5, 5-12, 12-18 km) for two or more lead groups.
Also printed: share of truth variance explained by served mean / raw forecast per scale, and layer resolution: thinnest layer D whose shear (mean of the layer above minus the layer below) still has explained share >= .5 / .25 over climatology."""
from bal import *
from scipy.fft import dct, idct
E = np.flatnonzero((H >= 500) & (H % 500 == 0)); assert len(E) == 36
GR = {"36+": [0, 1], "18-12": [2, 3], "9-6": [4, 5, 6], "5-3.6": [7, 8, 9, 10], "3.3-2": list(range(11, 19)), "<2": list(range(19, 36))}
for var in ("T", "u", "v", "RH"):
    A, B = loadv(2021, var), loadv(2022, var); la = A["lat"]; Z = np.digitize(np.abs(la), [23.5, 60]) + 3 * (la < 0)
    ok = np.isfinite(A["sd"]).all((0, 1, 3)); ok &= np.isfinite(A["obs"]).all((0, 2)) & np.isfinite(B["obs"]).all((0, 2)) & np.isfinite(A["r"]).all((0, 1, 3)) & np.isfinite(B["r"]).all((0, 1, 3)); Z = Z[ok]
    for S in (A, B):
        for k in ("r", "sd", "obs"): S[k] = S[k][..., ok, :][..., E]
        S["mu"] = []
    for S, y in ((A, 2021), (B, 2022)):
        for m in range(1, 13):
            with np.load(f"{os.environ['FC']}/cube_{y}{m:02d}.npz") as z: S["mu"].append(z["mu"][..., VAR[var]].reshape(len(z["valid"]), 10, 400, 44)[:, :, ok][..., E].astype(np.float32))
        S["mu"] = np.concatenate(S["mu"])
    def X(S):
        d = (S["valid"] - S["valid"].astype("datetime64[Y]")) / np.timedelta64(1, "D") * 2 * np.pi / 365.25; return np.c_[np.ones(len(d)), np.cos(d), np.sin(d)]
    XA, XB = X(A), X(B); cl = [np.zeros_like(A["obs"]), np.zeros_like(B["obs"])]
    for q in np.unique(Z):
        m = Z == q; w = np.linalg.lstsq(XA, A["obs"][:, m].mean(1), rcond=None)[0]; r = A["obs"][:, m] - (XA @ w)[:, None]; pm = r.mean(0) * .85
        cl[0][:, m] = (XA @ w)[:, None] + pm; cl[1][:, m] = (XB @ w)[:, None] + pm
    oA, oB = A["obs"] - cl[0], B["obs"] - cl[1]; hA, hB = dct(oA, axis=-1, norm="ortho"), dct(oB, axis=-1, norm="ortho")
    print(f"== {var} places {ok.sum()}"); cr = {k: [] for k in "0GFL"}; ex = []; res = []
    for l in range(10):
        s = [(S["r"][:, l] + S["obs"] - c) for S, c in ((A, cl[0]), (B, cl[1]))]; f = [x - S["mu"][:, l] for x, S in zip(s, (A, B))]
        cs, cf = [dct(x, axis=-1, norm="ortho") for x in s], [dct(x, axis=-1, norm="ortho") for x in f]
        P = np.zeros_like(cs[1]); PA = np.zeros_like(cs[0]); sl = []
        for k in range(36):
            x = np.c_[np.ones(hA[..., k].size), cf[0][..., k].ravel(), (cs[0] - cf[0])[..., k].ravel()]; w = np.linalg.lstsq(x, hA[..., k].ravel(), rcond=None)[0]
            P[..., k] = w[0] + w[1] * cf[1][..., k] + w[2] * (cs[1] - cf[1])[..., k]; PA[..., k] = (x @ w).reshape(PA.shape[:2]); sl.append(np.polyfit(cs[0][..., k].ravel(), hA[..., k].ravel(), 1)[0])
        v = lambda e, j: 1 - (e[..., j] ** 2).sum() / (hB[..., j] ** 2).sum()
        ex.append([[v(cs[1] - hB, j), v(cf[1] - hB, j), np.mean(np.array(sl)[j]), (cs[1][..., j] ** 2).sum() / (hB[..., j] ** 2).sum()] for j in GR.values()])
        G = [np.zeros_like(x) for x in s]
        for h in range(36):
            w = np.polyfit(s[0][..., h].ravel(), oA[..., h].ravel(), 1); G[0][..., h], G[1][..., h] = np.polyval(w, s[0][..., h]), np.polyval(w, s[1][..., h])
        a = s[0].reshape(-1, 36).astype(float); m0, n0 = a.mean(0), oA.reshape(-1, 36).mean(0); a = a - m0; sc = a.std(0); a /= sc
        W = np.linalg.solve(a.T @ a + 300 * np.eye(36), a.T @ (oA.reshape(-1, 36) - n0)); L = [(((x - m0) / sc) @ W + n0).astype(np.float32) for x in s]
        F = [idct(PA, axis=-1, norm="ortho"), idct(P, axis=-1, norm="ortho")]; sA, sB = A["sd"][:, l], B["sd"][:, l]; cr["0"].append(crps(s[1] - oB, sB))
        for k, p in (("G", G), ("F", F), ("L", L)):
            q = np.sqrt((((p[0] - oA) / sA) ** 2).mean((0, 1))); cr[k].append(crps(p[1] - oB, sB * q))
        R = []
        for D in (1, 2, 3, 4, 6, 8, 12):
            c = lambda x: (lambda C: (C[..., 2 * D:] - 2 * C[..., D:-D] + C[..., :-2 * D]) / D)(np.concatenate([0 * x[..., :1], np.cumsum(x, -1, dtype=float)], -1)); R.append(1 - (c(s[1] - oB) ** 2).sum() / (c(oB) ** 2).sum())
        res.append(R)
    ex = np.array(ex); print("wavelength km:   " + "".join(f"{k:>24s}" for k in GR) + "   (explained served / raw, slope truth on served, variance served / truth)")
    for l in range(10): print(f"day {l+1:2d}  " + "  ".join(f"{a:5.2f} {b:5.2f} {c:4.2f} {d:4.2f} " for a, b, c, d in ex[l]))
    print("explained share of layer shear, layer thickness km .5 1 1.5 2 3 4 6"); [print(f"day {l+1:2d}  " + " ".join(f"{x:5.2f}" for x in res[l])) for l in range(10)]
    cr = {k: np.stack(v, 1).astype(np.float32) for k, v in cr.items()}; HE = H[E]
    for ln, ls in LEADS.items():
        print(f"{ln:5s} " + " | ".join(f"{b} " + " ".join(f"{k} {g(boot(cr[k][:, ls][..., j], cr[d][:, ls][..., j]))}" for k, d in (("G", "0"), ("F", "G"), ("L", "G"))) for b, (lo, hi) in BANDS.items() if b != "0-1" for j in [(HE >= lo) & (HE <= hi)]))
