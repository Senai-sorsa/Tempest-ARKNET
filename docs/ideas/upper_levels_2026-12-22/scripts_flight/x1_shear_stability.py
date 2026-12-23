"""Do strong wind shear and stable layers go together in the members as in balloons?
500 m layers above 1 km, recipe seed a, DEV 2022-23 (look only) and the fair 2019-21 base if given.
Per height band: rank correlation of layer shear with layer stability within belts; shear in the most and least
stable tenth of layers over the mean; shares of bulk Richardson number below .25 and 1. "T swapped" gives each
member the T of another member of the same case, i.e. no link inside a case.
Usage: [2019-21 base npz]"""
import sys
sys.path[:0] = [".", "scripts/global"]
import numpy as np
import pandas as pd
import earthgram_global as EG
import rebuild_bench as RB

R = "data/kit/rebuild/"
H = np.asarray(EG.heights(), float)
lo, dz = H[:-1], np.diff(H)
BELTS = ((0, 23.5), (23.5, 50), (50, 91))
c, y, _, _ = RB.load()
z = dict(np.load(R + "lr4nf4k_msw3a_lqm70s50_sshigh_uv_a16blrocap.npz"))
sets = {"2022-23": (z, y, c, c.year.isin([2022, 2023]).to_numpy())}
if len(sys.argv) > 1:
    cb = pd.read_csv(R + "b5_cases.csv")
    sets["2019-21"] = (dict(np.load(sys.argv[1])), dict(np.load(R + "b5_truth.npz")), cb, np.ones(len(cb), bool))


def layers(u, v, T):
    return (np.hypot(np.diff(u, axis=-1), np.diff(v, axis=-1)) / dz, np.diff(T, axis=-1) / dz + .0098,
            .5 * (T[..., 1:] + T[..., :-1]))


def rank(a):
    return a.argsort().argsort() / len(a)


for name, (z, y, c, s) in sets.items():
    X = [np.asarray(z[v])[s].astype(float) for v in "uvT"]
    Y = [np.asarray(y[v])[s].astype(float) for v in "uvT"]
    ok = np.all([np.isfinite(a).all((1, 2)) for a in X] + [np.isfinite(a).all(1) for a in Y], 0)
    X, Y = [a[ok] for a in X], [a[ok] for a in Y]
    al = c.lat.abs().to_numpy()[s][ok]
    arms = {"members": layers(*X), "T swapped": layers(X[0], X[1], np.roll(X[2], 7, 1)),
            "balloons": tuple(a[:, None] for a in layers(*Y))}
    print("==", name, "cases", len(al))
    for l, h in ((1000, 3000), (3000, 6000), (6000, 10000), (10000, 14000), (14000, 18000)):
        k = np.flatnonzero((lo >= l) & (lo < h))
        print(f" {l}-{h} m")
        for arm, (S, G, T) in arms.items():
            r, tails = [], []
            for a, b in BELTS:
                m = (al >= a) & (al < b)
                e = [(S[m][..., j].ravel(), G[m][..., j].ravel()) for j in k]
                r.append(np.mean([np.corrcoef(rank(p), rank(q))[0, 1] for p, q in e]))
                mean = np.mean([p.mean() for p, _ in e])
                tails.append((np.mean([p[q >= np.quantile(q, .9)].mean() for p, q in e]) / mean,
                              np.mean([p[q <= np.quantile(q, .1)].mean() for p, q in e]) / mean))
            Ri = np.where(G[..., k] <= 0, 0, 9.80665 / T[..., k] * G[..., k] / np.maximum(S[..., k], 1e-6) ** 2)
            print(f"   {arm:10s} rank link by belt", " ".join(f"{v:+.2f}" for v in r),
                  "| shear in most/least stable tenth", " ".join(f"{p:.2f}/{q:.2f}" for p, q in tails),
                  f"| Ri<.25 {1e3 * (Ri < .25).mean():.1f}, <1 {1e3 * (Ri < 1).mean():.1f} per 1000"
                  f" | mean shear {1e3 * S[..., k].mean():.2f}")
