"""Why the near-ground links of s1.207 miss rule R5 on 2022-23 (look only; nothing fitted on 2022-23).
Whole-column pairing only (before the lapse limit). Mode b5: 2019-21, x10's crossed station halves, error per half and pooled.
Mode dev: 2022-23 recipe seed a with the x11 weights. Both: standard error of each balloon link (bootstrap over stations), and the mean
|link error| a perfect model would still show from balloon sampling alone.   python r48_ground_link_noise.py b5 FILE | dev"""
import sys, os
sys.path[:0] = [".", "scripts/global"]
import numpy as np, pandas as pd
import earthgram_global as EG
from scipy.optimize import linear_sum_assignment as lsa
from tempest.output import turb_pair as TP
H = np.asarray(EG.heights(), float); R = "data/kit/rebuild/"; b5 = sys.argv[1] == "b5"
if b5:
    c = pd.read_csv(R + "b5_cases.csv"); z = dict(np.load(sys.argv[2])); t = dict(np.load(R + "b5_truth.npz")) if os.path.exists(R + "b5_truth.npz") else None
else:
    from v3_s1206_lim_judge import SRC
    c = pd.read_csv(R + "dev_cases.csv"); z = dict(np.load(R + SRC.format(r="a") + ".npz")); t = dict(np.load(R + "dev_truth.npz"))
assert t is not None, "no b5 truth"; ID = lambda a: np.asarray(a).astype(str).tolist()
assert ID(z["case"]) == ID(c.case) == ID(t["case"])
s = c.year.isin([2019, 2020, 2021] if b5 else [2022, 2023]).to_numpy()
X = np.stack([z[v][s] for v in "uvT"], 2).astype(float); Y = np.stack([t[v][s] for v in "uvT"], 1).astype(float); c = c[s].reset_index(drop=True)
ok = np.isfinite(X).all((1, 2, 3)) & np.isfinite(Y).all((1, 2)); X, Y, c = X[ok], Y[ok], c[ok].reset_index(drop=True)
print("years", sorted(c.year.unique()), "cases", len(X), "stations", c.station.nunique(), "members", X.shape[1])
bel = TP.belt(c.lat); st = c.station.to_numpy(); half = pd.factorize(st)[0] % 2
gw, gt = TP.ground_feats(X, H); yw, yt = TP.ground_feats(Y, H); RW, RT = TP.ranks(gw, gw), TP.ranks(gt, gt)
TG = (TP.ranks(yw[:, None], gw) * TP.ranks(yt[:, None], gt))[:, 0]; L0 = (RW * RT).mean(1)
C0 = [TP.cost(X[i], H, np.zeros(5)) for i in range(len(X))]
def lk(i, w): r, k = lsa(C0[i] - np.einsum("p,mp,np->mn", w, RW[i], RT[i])); return (RW[i][r] * RT[i][k]).mean(0)
def err(L, m): return np.array([[abs(L[m & (bel == b), p].mean() - TG[m & (bel == b), p].mean()) for b in range(3)] for p in range(5)])
al = np.ones(len(X), bool); L1 = np.stack([lk(i, TP.WEIGHTS[bel[i]]) for i in range(len(X))])
print("x11 weights: mean error before %.3f after %.3f, largest rise %+.3f" % (err(L0, al).mean(), err(L1, al).mean(), (err(L1, al) - err(L0, al)).max()))
if b5:
    W = np.zeros((2, 3, 5))
    for h in (0, 1):
        for b in range(3):
            I = np.flatnonzero((half != h) & (bel == b)); tg = TG[I].mean(0)
            for it in range(30): W[h, b] += .0012 / (1 + it / 8) * (tg - np.mean([lk(i, W[h, b]) for i in I], 0))
    L2 = np.stack([lk(i, W[half[i], bel[i]]) for i in range(len(X))])
    print("crossed halves, pooled (x10's number): %.3f -> %.3f" % (err(L0, al).mean(), err(L2, al).mean()))
    for h in (0, 1): m = half == h; print("  half %d alone: %.3f -> %.3f, largest rise %+.3f" % (h, err(L0, m).mean(), err(L2, m).mean(), (err(L2, m) - err(L0, m)).max()))
rng = np.random.default_rng(0); se = np.zeros((5, 3)); floor = []; us = [np.unique(st[bel == b]) for b in range(3)]; dv = np.zeros((2000, 5, 3))
for b in range(3):
    n = np.array([(st == u).sum() for u in us[b]]); G = np.array([TG[st == u].sum(0) for u in us[b]]); q = rng.integers(0, len(n), (2000, len(n)))
    v = G[q].sum(1) / n[q].sum(1)[:, None]; se[:, b] = v.std(0); dv[:, :, b] = v - v.mean(0)
    print("belt", b, "cases", n.sum(), "stations", len(n), "SE of balloon links", np.round(se[:, b], 3))
f = abs(dv).mean((1, 2)); print("noise only: mean |error| %.3f, 90 %% range %.3f to %.3f; target of the rule (half of before) %.3f; share of draws a perfect model passes %.2f" % (f.mean(), *np.quantile(f, [.05, .95]), err(L0, al).mean() / 2, (f <= err(L0, al).mean() / 2).mean()))
for p in range(5): print(f"  {TP.GROUND_PAIRS[p]:32s}", " | ".join(f"{L0[bel == b, p].mean():+.2f} > {L1[bel == b, p].mean():+.2f} real {TG[bel == b, p].mean():+.2f} ({se[p, b]:.2f})" for b in range(3)))
