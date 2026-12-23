"""Can the re-pairing of x3 serve a corridor or launch window? There member i must stay the same weather, so ONE pairing has to serve all points. Idea: choose it on the cost averaged over the points of the track.
Stand-in track (2019-21, recipe base): point 1 = a real case; each next point keeps a share r of every member's departure and takes the rest from other members of the same case (AR(1) chain, own shuffled member per step; u, v, T together). So r is the link between neighbouring points; 4 h or about 150 km is near .9, 12 h near .7, 24 h or 700 km near .4.
Compared: no pairing / own pairing per point (upper limit, breaks identity) / one pairing from point 1 / one pairing from the averaged cost.
Rule set before the first run: the averaged pairing is usable if, with 5 points and r = .9, it removes at least 70 % of what the own pairing removes in the share of layers with Ri < .25 (1-18 km), and at least 50 % at r = .7.
Usage: <work.npz>"""
import sys, numpy as np
sys.path[:0] = [".", "scripts/global"]
import earthgram_global as EG
from scipy.optimize import linear_sum_assignment as LSA
H = np.asarray(EG.heights(), float); dz = np.diff(H); hi = H[:-1] >= 1000; z = dict(np.load(sys.argv[1])); X = np.stack([z[v] for v in "uvT"], 2).astype(float); X = X[np.isfinite(X).all((1, 2, 3))]; rng = np.random.default_rng(6); X = X[rng.permutation(len(X))[:300]]; M = X.shape[1]; ii = np.arange(M)
def ri(Q):
    S2 = ((np.diff(Q[:, 0], axis=-1) ** 2 + np.diff(Q[:, 1], axis=-1) ** 2) / dz ** 2)[:, hi].clip(1e-10); N2 = (9.80665 / Q[:, 2, 1:] * (np.diff(Q[:, 2], axis=-1) / dz + .0098))[:, hi]; return N2[None] / S2[:, None]
for r in (.95, .9, .7, .4):
    R = []
    for x in X:
        m = x.mean(0); d = [x - m]
        for _ in range(4): d.append(r * d[-1] + np.sqrt(1 - r * r) * d[0][rng.permutation(M)])
        q = [ri(m + a) for a in d]; C = [(1 / (1 + (np.maximum(a, 0) / .5) ** 2)).mean(-1) for a in q]; f = lambda a, w, t: (a[w, t] < .25).mean()
        own = [LSA(c) for c in C]; one = own[0]; av = LSA(np.mean(C, 0))
        R.append([[f(a, ii, ii) for a in q], [f(a, *o) for a, o in zip(q, own)], [f(a, *one) for a in q], [f(a, *av) for a in q]])
    R = 1000 * np.mean(R, 0); g = lambda k: 100 * (R[0] - R[k]).mean() / (R[0] - R[1]).mean()
    print(f"r {r}: Ri < .25 per 1000, five points: none {R[0].round(1).tolist()} own {R[1].round(1).tolist()} from point 1 {R[2].round(1).tolist()} averaged {R[3].round(1).tolist()} | share of the own pairing's gain: from point 1 {g(2):.0f} %, averaged {g(3):.0f} %", flush=True)
