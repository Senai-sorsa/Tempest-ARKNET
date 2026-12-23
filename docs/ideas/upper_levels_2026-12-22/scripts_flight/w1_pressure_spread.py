"""Where does the too-wide pressure range at 10-18 km come from? Spread check rms z (1 = honest, below 1 = too wide) and mean miss of the thickness ln p(10 m) - ln p(z), and of T at single heights, by belt, on 2019-21 (b5) and DEV 2022-23 (look only).
Layer thickness = integral of g/(R T). Also the correlation of layer-mean T between layers, members against misses: is it the links or the single-height spread?"""
import sys; sys.path[:0] = [".", "scripts/global"]
import numpy as np, pandas as pd, earthgram_global as EG
R = "data/kit/rebuild/"; H = np.asarray(EG.heights(), float)
def load(which):
    if which == "b5": c = pd.read_csv(R + "b5_cases.csv"); y = dict(np.load(R + "b5_truth.npz")); z = dict(np.load(R + "b5_lr4nf4k_msw3a.npz")); s = np.ones(len(c), bool)
    else:
        import rebuild_bench as RB
        c, y, _, _ = RB.load(); z = dict(np.load(R + "lr4nf4k_msw3a_lqm70s50_sshigh_uv_a16blrocap.npz")); s = c.year.isin([2022, 2023]).to_numpy()
    X, Y = z["T"][s].astype(float), y["T"][s].astype(float); c = c[s].reset_index(drop=True); ok = np.isfinite(X).all((1, 2)) & np.isfinite(Y).all(1); return X[ok], Y[ok], c[ok].reset_index(drop=True)
W = np.diff(H); cum = lambda T: 34.163 * np.concatenate([np.zeros(T.shape[:-1] + (1,)), np.cumsum(W * .5e-3 * (1 / T[..., 1:] + 1 / T[..., :-1]), -1)], -1)
if __name__ == "__main__":
    ix = [int(np.argmin(abs(H - h))) for h in (2000, 5000, 8000, 10000, 12000, 14000, 16000, 18000)]
    for w in ("b5", "dev"):
        X, Y, c = load(w); al = c.lat.abs().to_numpy(); M = X.shape[1]; print("==", w, len(c), "members", M)
        for nm, k in (("all", al >= 0), ("0-23", al < 23.5), ("23-50", (al >= 23.5) & (al < 50)), ("50-90", al >= 50)):
            for lab, f in (("ln p", cum), ("T", lambda a: a)):
                x, t = f(X[k]), f(Y[k]); m, s = x.mean(1), x.std(1, ddof=1); e = (t - m)[:, ix]; q = s[:, ix]; print(f" {nm:6s}{lab:5s} rms z", np.round(np.sqrt((e ** 2).mean(0) / ((q ** 2).mean(0) * (1 + 1 / M))), 2).tolist(), "bias/spread", np.round(e.mean(0) / np.sqrt((q ** 2).mean(0)), 2).tolist())
            B = [(10, 2000), (2000, 6000), (6000, 10000), (10000, 14000), (14000, 18000)]; lm = lambda a: np.stack([a[..., (H >= a0) & (H <= b0)].mean(-1) for a0, b0 in B], -1); x, t = lm(X[k]), lm(Y[k]); D = (x - x.mean(1, keepdims=True)).reshape(-1, 5); E = t - x.mean(1); E = E - E.mean(0)
            a, b = np.corrcoef(D.T), np.corrcoef(E.T); print("        layer links 1-2,2-3,3-4,4-5,1-4,2-4,2-5,3-5: members", *[f"{a[i, j]:+.2f}" for i, j in ((0, 1), (1, 2), (2, 3), (3, 4), (0, 3), (1, 3), (1, 4), (2, 4))], "| misses", *[f"{b[i, j]:+.2f}" for i, j in ((0, 1), (1, 2), (2, 3), (3, 4), (0, 3), (1, 3), (1, 4), (2, 4))])
