"""THIRD version: y3 plus one size factor per belt, band and variable, from the FIT years only, because the layer mean is taken out twice (when fitting
the links and when drawing). Judge year 0 = fit on all years, save detail_grad.npz, no judging. Text of y3:
SECOND repair (y2 failed at 30-34 km): height links fitted apart for 1 km and 2 km served layers, and every year judged in turn on a fit
from the other two (argument 2 = judge year), because 2019 had been looked at twice. Otherwise y2_gradient.py:
draw the local GRADIENTS between served heights, with their real distribution, instead of adding a normal wiggle.
Usage: y4_gradient.py <dir with bal_t> <judge year> [seed]. 50 m cells, 18-34 km.
T: s = (dT/dz + g/cp) / its mean between the two served heights = local over mean stability, >= 0, so air is never unstable.
Wind: e = du/dz minus its mean between the served heights (each component).
Each is a normal random line (height links from the balloons' normal scores) mapped through the balloons' own distribution (per belt, band),
then shifted (wind) or scaled (T) per layer so the served heights stay exact. Sheets: wind steps get a common size factor from the T line.
RULE: as y1 (L3 .9-1.1 at 100, 300, 500 m; rare 100 m steps .5-2 times .1 %), pooled per band; this is the one repair. Also reported, no rule:
share of cells with Ri < .25, skew of the 100 m step, largest 100 m step of a balloon."""
import glob
import os
import sys
from math import erf

import numpy as np

P = [dict(np.load(f, allow_pickle=True)) for f in sorted(glob.glob(os.path.join(sys.argv[1], "*.npz")))]
JY, SEED = int(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else 0
X = np.concatenate([p["X"] for p in P]).astype("f8")[:, :, 200::5]
yr = np.concatenate([p["year"] for p in P])
la = np.abs(np.concatenate([p["lat"] for p in P]))
Z = np.arange(18000, 34001, 50)
H = np.r_[np.arange(18000, 30001, 1000), 32000, 34000]
ND, NC, GAM = (H - 18000) // 50, len(Z) - 1, 9.80665 / 1004.
SEG = np.searchsorted(H, Z[:-1], side="right") - 1
NL = len(H) - 1
BANDS = ((18000, 24000), (24000, 30000), (30000, 34000))
BC = np.searchsorted([24000, 30000], Z[:-1], side="right")
BELT, BN = (la >= 25).astype(int) + (la >= 50), ("<25", "25-50", ">50")
DZ = [50, 100, 200, 300, 500, 1000]
full = np.isfinite(X[:, :, ND]).all(1)
okc = (full[:, :-1] & full[:, 1:])[:, SEG]                       # layers with both ends reached
g = np.where(okc[:, None], np.diff(X, axis=2) / 50., np.nan)


def lm(x):
    return np.stack([np.nanmean(x[..., SEG == j], -1) for j in range(NL)], -1)[..., SEG]


gm = lm(g)
s = np.where(gm[:, 2] + GAM > .002, (g[:, 2] + GAM) / (gm[:, 2] + GAM), np.nan)
e = g[:, :2] - gm[:, :2]
rng = np.random.default_rng(100 + SEED)
QP = np.r_[0, .0001, .0003, .001, .003, .01, .02, np.arange(.05, .96, .05), .98, .99, .997, .999, .9997, .9999, 1]
xs = np.linspace(-6, 6, 2401)
ps = np.array([.5 * (1 + erf(x / 2 ** .5)) for x in xs])


def score(x, q):
    return np.where(np.isfinite(x), np.interp(np.interp(np.nan_to_num(x), q + np.arange(len(q)) * 1e-12, QP), ps[1:-1], xs[1:-1]), np.nan)


def links(x):
    return np.array([1.] + [np.nanmean(x[..., k:] * x[..., :-k]) / np.nanmean(x ** 2) for k in range(1, 41)])


fit, jud, T = yr != JY, yr == JY, {}
TH = Z[:-1] >= 30000               # 2 km served layers
for c in range(3):
    m = fit & (BELT == c)
    S, E = np.full((m.sum(), NC), np.nan), np.full((m.sum(), 2, NC), np.nan)
    for b in range(3):
        k = BC == b
        a, w = np.maximum(s[m][:, k], 0), e[m][:, :, k]
        qs, qw = np.nanquantile(a, QP), np.nanquantile(np.r_[w.ravel(), -w.ravel()], QP)
        T["q", c, b] = (qs, qw)
        S[:, k], E[:, :, k] = score(a, qs), score(w, qw)
    T["ac", c] = [[links(q[..., h]) for h in (~TH, TH)] for q in (S, E)]
    y = np.log(E[:, 0] ** 2 + E[:, 1] ** 2 + .02)
    j = np.isfinite(S) & np.isfinite(y)
    T["rho", c] = np.corrcoef(S[j], y[j])[0, 1]
    print(BN[c], "n", m.sum(), "links per 100 m: T", T["ac", c][0][0][2:22:2].round(2), "/", T["ac", c][0][1][2:22:2].round(2), "wind", T["ac", c][1][0][2:22:2].round(2), "/", T["ac", c][1][1][2:22:2].round(2),
          "| stability with shear size %.2f" % T["rho", c], "| balloon cells unstable %.4f" % np.nanmean(s[m] < 0))


def root(ac):
    lag = np.abs(np.subtract.outer(np.arange(NC), np.arange(NC)))
    lo, hi = (np.r_[a, np.zeros(NC)][:NC][lag] for a in ac)
    n2 = TH[:, None].astype(int) + TH
    w, V = np.linalg.eigh(np.where(n2 == 0, lo, np.where(n2 == 2, hi, 0.)))
    L = V * np.sqrt(np.maximum(w, 1e-6))
    return L / np.sqrt((L ** 2).sum(1))[:, None]


def make(belt, gmean, sheets=1.):
    """belt (n,), gmean (n,3,NC) layer means -> gradients (n,3,NC) with the same layer means"""
    out = np.empty_like(gmean)
    for c in range(3):
        t = np.where(belt == c)[0]
        if not len(t):
            continue
        a = rng.standard_normal((len(t), NC)) @ root(T["ac", c][0]).T
        w = rng.standard_normal((len(t), 2, NC)) @ root(T["ac", c][1]).T
        if sheets:                       # stronger shear in the stable sheets, then back to a unit normal line
            w = w * np.exp(sheets * T["rho", c] * a)[:, None]
            p = np.linspace(0, 1, 2001)
            w = np.sign(w) * np.interp(np.interp(np.abs(w), np.quantile(np.abs(w), p), .5 + p / 2 * .99998), ps, xs)
        for b in range(3):
            k = BC == b
            qs, qw = T["q", c, b]
            out[np.ix_(t, [2], k)] = np.interp(np.interp(a[:, k], xs, ps), QP, qs)[:, None]
            out[np.ix_(t, [0, 1], k)] = np.interp(np.interp(w[:, :, k], xs, ps), QP, qw)
    ft = out[:, 2] / lm(out[:, 2])
    wd = out[:, :2] - lm(out[:, :2])
    if "k" in T:
        k = T["k"][belt][:, :, BC]                       # (n, wind/T, cells)
        wd = wd * k[:, :1]
        wd -= lm(wd)
        ft = np.maximum(1 + k[:, 1] * (ft - 1), .02)
        ft /= lm(ft)
    return np.concatenate([gmean[:, :2] + wd, ((gmean[:, 2] + GAM) * ft - GAM)[:, None]], 1)


def spread(gr, gmean):
    a = [gr[:, :2] - gmean[:, :2], (gr[:, 2] + GAM) / np.maximum(gmean[:, 2] + GAM, .002) - 1]
    return np.array([[np.nanstd(q[..., BC == b]) for b in range(3)] for q in a])


K = np.ones((3, 2, 3))
for c in range(3):
    m = np.where(fit & (BELT == c))[0]
    mk = make(BELT[m], gm[m])
    K[c] = spread(g[m], gm[m]) / spread(np.where(np.isfinite(g[m]), mk, np.nan), gm[m])
T["k"] = K
print("size factors, belt x (wind, T) x band:", K.round(3).tolist())


def steps(gr, band):
    a, b = [(q - 18000) // 50 for q in band]
    cs = np.concatenate([np.zeros(gr.shape[:-1] + (1,)), np.cumsum(gr[..., a:b], -1)], -1) * 50
    return np.array([np.nanmean((cs[..., q // 50:] - cs[..., :-(q // 50)]) ** 2) for q in DZ])


if __name__ == "__main__":
    if JY == 0:
        np.savez_compressed(os.path.join(os.path.dirname(os.path.abspath(__file__)), "detail_grad.npz"), QP=QP, k=K, z=Z, served=H,
                            qT=[[T["q", c, b][0] for b in range(3)] for c in range(3)], qW=[[T["q", c, b][1] for b in range(3)] for c in range(3)],
                            acT=[T["ac", c][0] for c in range(3)], acW=[T["ac", c][1] for c in range(3)], rho=[T["rho", c] for c in range(3)])
        sys.exit("saved")
    J = np.where(jud)[0]
    gJ, gmJ = g[J], gm[J]
    Y = np.where(np.isfinite(gJ), make(BELT[J], gmJ), np.nan)
    assert np.nanmax(np.abs(lm(Y) - gmJ)) < 1e-9
    allok = True
    for vn, iv in (("wind", [0, 1]), ("T", [2])):
        for ib, band in enumerate(BANDS):
            for c in (None, 0, 1, 2):
                m = np.ones(len(J), bool) if c is None else BELT[J] == c
                k = (BC[1:] == ib) & (BC[:-1] == ib)
                r = steps(Y[m][:, iv], band) / steps(gJ[m][:, iv], band)
                A, B = (50 * (q[m][:, iv][..., 1:] + q[m][:, iv][..., :-1])[..., k] for q in (gJ, Y))
                ex = np.mean(np.abs(B[np.isfinite(B)]) > np.nanquantile(np.abs(A), .999)) / .001
                good = bool(np.all((r[[1, 3, 4]] > .9) & (r[[1, 3, 4]] < 1.1))) and .5 < ex < 2
                allok &= good or c is not None
                sk = [np.nanmean((q - np.nanmean(q)) ** 3) / np.nanstd(q) ** 3 for q in (A, B)]
                mx = [np.median(np.nan_to_num(np.abs(q)).max(-1)[np.isfinite(q).any(-1)]) for q in (A, B)]
                print(f"{vn:4s} {band[0] // 1000}-{band[1] // 1000} {'all' if c is None else BN[c]:5s} D drawn/seen at {DZ}: " + " ".join(f"{x:.2f}" for x in r)
                      + f" | rare steps x{ex:.2f} | skew {sk[0]:.2f} / {sk[1]:.2f} | largest 100 m step {mx[0]:.2f} / {mx[1]:.2f} {'ok' if good else 'OUT'}")
    f = np.isfinite(gJ[:, 2])
    ri = [np.mean((9.80665 / 220 * (q[:, 2] + GAM) / (q[:, 0] ** 2 + q[:, 1] ** 2 + 1e-9) < .25)[f]) for q in (gJ, Y, gmJ)]
    print("cells with Ri < .25, seen / drawn / straight line: %.3f / %.3f / %.3f; unstable %.4f / %.4f" % (*ri, np.mean((gJ[:, 2] < -GAM)[f]), np.mean((Y[:, 2] < -GAM)[f])))
    print("RULE:", "PASS" if allok else "FAIL")
