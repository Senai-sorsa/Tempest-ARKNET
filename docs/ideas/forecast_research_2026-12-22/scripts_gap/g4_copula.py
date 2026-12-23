"""B5: does the served copula (tables.npz C, per lead bin) match the correlation of the real standardised residuals?
Linear functionals of the column are Gaussian under the bundle, so their spread and CRPS are exact: value a'x has sd = sqrt(a'D C D a).
Copulas: C = served; I = none; C21 = correlation of z in 2021 (sample, 5 % shrink to C); C21z = the same per zone (tropics, mid N, mid S, polar N, polar S), shrunk 20 % to C21.
Compared in 2022: layer means, shears, lapse, T lower v upper layers, precipitable water proxy; and the mean Gaussian copula log score.
Kill rule (before the run): a new copula matters where the CRPS of a functional falls >= 1 % with a 95 % interval below 0.
Then the thermal wind tie of the errors between nearby places (forecast mode draws places independently)."""
import numpy as np
from gap import *
A, B = load(2021), load(2022); Cs = np.load("models/global/modeF_v2_full/tables.npz")["C"].astype(float); lat, lon = A["lat"], A["lon"]
Zn = {"trop": abs(lat) < 23.5, "midN": (lat >= 23.5) & (lat <= 60), "midS": (lat <= -23.5) & (lat >= -60), "polN": lat > 60, "polS": lat < -60}
H = list(HEIGHTS); e = lambda v, h: np.eye(176)["u v T RH".split().index(v) * 44 + H.index(h)]
def lay(v, lo, hi):
    a = np.zeros(176); s = "u v T RH".split().index(v) * 44; k = [i for i, h in enumerate(H) if lo <= h <= hi]; a[[s + i for i in k]] = 1 / len(k); return a
FN = {"u mean 1-5": lay("u", 1000, 5000), "u mean 0-18": lay("u", 0, 18000), "v mean 5-12": lay("v", 5000, 12000), "u shear 0-1 km": e("u", 1000) - e("u", 10), "u shear 1-5 km": e("u", 5000) - e("u", 1000),
      "u shear 500 m aloft": e("u", 9500) - e("u", 9000), "u shear 12-16": e("u", 16000) - e("u", 12000), "u jet v below": lay("u", 9000, 12000) - lay("u", 1000, 5000), "T mean 1-5": lay("T", 1000, 5000), "T mean 5-12": lay("T", 5000, 12000), "T mean 12-18": lay("T", 12000, 18000),
      "T 1-5 minus 12-18": lay("T", 1000, 5000) - lay("T", 12000, 18000), "T mean 0-18": lay("T", 0, 18000), "lapse 0-1 km": e("T", 1000) - e("T", 10), "lapse 1-5": e("T", 5000) - e("T", 1000), "lapse 500 m 14.5": e("T", 14500) - e("T", 14000), "RH mean 0-5": lay("RH", 0, 5000)}
def corr(a, b, C): return a @ C @ b / np.sqrt((a @ C @ a) * (b @ C @ b))
def ccor(x): c = x.T @ x / len(x); s = np.sqrt(np.diag(c)); return c / s / s[:, None]
TIES = {"T1-5 ~ T12-18": (lay("T", 1000, 5000), lay("T", 12000, 18000)), "T1-5 ~ T5-12": (lay("T", 1000, 5000), lay("T", 5000, 12000)), "T5-12 ~ T12-18": (lay("T", 5000, 12000), lay("T", 12000, 18000)), "ujet ~ T1-5": (lay("u", 9000, 12000), lay("T", 1000, 5000)),
        "ushear5-12 ~ T5-12": (e("u", 12000) - e("u", 5000), lay("T", 5000, 12000)), "vshear1-9 ~ T1-9": (e("v", 9000) - e("v", 1000), lay("T", 1000, 9000)), "v1-5 ~ T1-5": (lay("v", 1000, 5000), lay("T", 1000, 5000)), "v1-5 ~ RH1-5": (lay("v", 1000, 5000), lay("RH", 1000, 5000)),
        "T0-1 ~ RH0-1": (lay("T", 0, 1000), lay("RH", 0, 1000)), "T5-12 ~ RH5-12": (lay("T", 5000, 12000), lay("RH", 5000, 12000)), "u ~ v 5-12": (lay("u", 5000, 12000), lay("v", 5000, 12000))}
for bn, ls, b in (("d1-3", [0, 1, 2], 1), ("d4-6", [3, 4, 5], 2), ("d7-10", [6, 7, 8, 9], 3)):
    C = Cs[b]
    def flat(S, mask=None):
        r = S["err"][:, ls] + S["mu"][:, ls]; s = S["sd"][:, ls]; ok = np.isfinite(r).all(-1)
        t, _, p = np.nonzero(ok); return r[ok].astype(np.float64), s[ok].astype(np.float64), t, p
    ra, sa, ta, pa = flat(A); za = ra / sa; za = np.clip(za - za.mean(0), -6, 6)
    C21 = .95 * ccor(za) + .05 * C; Cz = {n: .8 * (.95 * ccor(za[m[pa]]) + .05 * C) + .2 * C21 for n, m in Zn.items()}
    rb, sb, tb, pb = flat(B); zb = rb / sb; T = len(B["valid"])
    print(f"\n== {bn}: ties, corr of z: served C | 2021 | 2022 | 2022 by zone " + " ".join(Zn))
    zc = zb - zb.mean(0)
    for n, (a, c) in TIES.items():
        x, y = zc @ a, zc @ c
        print(f"{n:20s} {corr(a, c, C):+.2f} | {np.corrcoef(za @ a, za @ c)[0,1]:+.2f} | {np.corrcoef(x, y)[0,1]:+.2f} | " + " ".join(f"{np.corrcoef(x[m[pb]], y[m[pb]])[0,1]:+.2f}" for m in Zn.values()))
    print("functional: spread/error served, then CRPS change % against served C: I | C21 | C21z")
    by = lambda x: np.bincount(tb, x, T)
    for n, a in FN.items():
        d = sb * a; r = rb @ a; q = lambda M, i=slice(None): np.sqrt(np.einsum("ij,ij->i", d[i] @ M, d[i])); s0 = q(C); c0 = crps(r, s0)
        sz = np.zeros(len(r))
        for zn, m in Zn.items(): i = m[pb]; sz[i] = q(Cz[zn], i)
        o = [g(boot(by(crps(r, s))[:, None], by(c0)[:, None])) for s in (np.sqrt((d ** 2).sum(1)), q(C21), sz)]
        print(f"{n:20s} {np.sqrt((s0**2).mean()/(r**2).mean()):.2f} C21z {np.sqrt((sz**2).mean()/(r**2).mean()):.2f} | {o[0]} | {o[1]} | {o[2]}")
    def nll(M, x): return .5 * (np.linalg.slogdet(M)[1] + np.einsum("ij,ij->i", x @ np.linalg.inv(M), x) - (x ** 2).sum(1))
    lz = np.zeros(len(zb))
    for zn, m in Zn.items(): lz[m[pb]] = nll(Cz[zn], zb[m[pb]])
    print("copula log score (nats per column, lower is better): served", round(nll(C, zb).mean(), 2), "C21", round(nll(C21, zb).mean(), 2), "C21z", round(lz.mean(), 2))
# thermal wind between nearby places
la, lo = np.radians(lat), np.radians(lon); R = 6371e3; pr = []
for i in range(400):
    for k in range(i + 1, 400):
        dx, dy = R * np.cos((la[i] + la[k]) / 2) * ((lo[k] - lo[i] + np.pi) % (2 * np.pi) - np.pi), R * (la[k] - la[i]); s = np.hypot(dx, dy)
        if 1e5 < s < 6e5 and abs(lat[i] + lat[k]) / 2 > 30: pr.append((i, k, dx / s, dy / s, s))
pr = np.array(pr); i, k = pr[:, 0].astype(int), pr[:, 1].astype(int); fc = 2 * 7.292e-5 * np.sin((la[i] + la[k]) / 2)
print("\nthermal wind tie of the residual errors, pairs 100-600 km, |lat| > 30:", len(pr))
for bn, ls in (("d1-3", [0, 1, 2]), ("d4-6", [3, 4, 5]), ("d7-10", [6, 7, 8, 9])):
    for lo_, hi_ in ((1000, 5000), (5000, 9000), (12000, 16000)):
        r = np.nan_to_num(np.concatenate([(S["err"] + S["mu"])[:, ls] for S in (A, B)])); q = lambda a, j: r[:, :, j] @ a.astype(np.float32)
        dT = (q(lay("T", lo_, hi_), k) - q(lay("T", lo_, hi_), i)) / pr[:, 4]
        su, sv = (.5 * (q(e(c, hi_) - e(c, lo_), i) + q(e(c, hi_) - e(c, lo_), k)) for c in "uv")
        vn = sv * pr[:, 2] - su * pr[:, 3]                 # shear component to the left of the pair direction
        tw = 9.81 / fc / 255 * dT * (hi_ - lo_)
        print(f"{bn} {lo_//1000}-{hi_//1000} km corr {np.corrcoef(vn.ravel(), tw.ravel())[0,1]:+.2f} (independent places: 0) slope {(vn*tw).mean()/(tw**2).mean():.2f}")
