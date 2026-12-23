"""Idea from climate signal-to-noise maximising / predictable component analysis: a signal too weak at each height may stand out in ONE combination of all heights and u, v, T together.
Errors r = (truth - member mean) / member sd, 11 layer means x (u, v poleward, T) = 33 numbers. On b5 cases <= 2021: B = mean of r_i r_j over same-station pairs > 45 days apart (lasting station
signal, unbiased by noise), W = total covariance, shrunk 20 % to its diagonal. Directions w maximise w'Bw / w'Ww. Then look at the share E[r_i r_j] / E[r^2] of each direction on DEV 2022-23 (two ways:
b5-DEV pairs of a station, DEV-DEV pairs), and correct DEV means with the station's shrunken b5 signal along the top k directions.
RULE set first: PASS (a real hidden signal) if one of the top 3 directions has a DEV-DEV share >= 8 % with CI above 4 %, AND the k = 3 correction gives mean fair CRPS over the 12 cells <= -1.0 % with CI < 0
and no cell worse by > 0.5 % with CI > 0, on a, b and c. Otherwise the idea is refuted. Controls: same with station names shuffled in the fit (share must be ~0); toy with a planted 10 % direction must come back.
k = 1, 3, 6 are shown, only k = 3 counts. Known places only (station signal). CPU, DEV one look."""
import os, sys
sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", d) for d in ("scripts_innov_math", "scripts_verify_post_stack")]
from headroom import *
from eb_station_scale import fair
ED = np.array([0, 500, 1000, 2000, 3500, 5000, 7000, 9000, 11000, 13000, 15500, 18001]); LB = [(H >= a) & (H < b) for a, b in zip(ED[:-1], ED[1:])]
def feats(c, X, Y):
    sg = {"u": 1., "v": np.sign(c.lat.to_numpy(float))[:, None], "T": 1.}; o = []
    for v in RE.V:
        r = (Y[v] - X[v].mean(1)) / X[v].std(1, ddof=1) * sg[v]
        o += [np.where(np.isfinite(r[:, j]).mean(1) > .5, np.nan_to_num(r[:, j]).sum(1) / np.maximum(np.isfinite(r[:, j]).sum(1), 1), np.nan) for j in LB]
    return np.stack(o, 1)
def pairs(st, d): return (st[:, None] == st[None]) & (np.abs(d[:, None] - d[None]) > 45)
def moment(R, K):
    Z = np.nan_to_num(R); N = np.isfinite(R).astype(float); M = Z.T @ K @ Z / np.maximum(N.T @ K @ N, 1); return (M + M.T) / 2
def direct(R, st, d):
    B, W = moment(R, pairs(st, d).astype(float)), moment(R, np.eye(len(R))); W = .8 * W + .2 * np.diag(np.diag(W))
    e, U = np.linalg.eigh(W); T = U / np.sqrt(e); l, V = np.linalg.eigh(T.T @ B @ T); return (T @ V)[:, ::-1], l[::-1], W
def proj(R, D): return np.nan_to_num(R) @ D
def sh(a, b, K, sa, sb): return share(a[:, None], b[:, None], K, sa, sb)
f3 = lambda q: "%+5.1f [%+5.1f,%+5.1f]" % q[:3]
g = np.random.default_rng(1); st = np.repeat(np.arange(44).astype(str), 60); d = np.tile(np.arange(60) * 50., 44)
w0 = g.normal(size=33); w0 /= np.linalg.norm(w0); R = g.normal(size=(2640, 33)) + np.repeat(g.normal(size=44), 60)[:, None] * np.sqrt(.111) * w0
half = np.tile(np.arange(60) < 30, 44); D, l, _ = direct(R[half], st[half], d[half]); p = proj(R[~half], D); Kt = pairs(st[~half], d[~half])
print("toy planted 10 % in one of 33 directions, second half:", [f3(sh(p[:, k], p[:, k], Kt, st[~half], st[~half])) for k in range(3)], flush=True)
for r_ in "abc":
    cf, yf, xf = load("b5_cases.csv", "b5_truth.npz", f"b5_lr4nf4k_msw3{r_}.npz", 2021)
    cd, Y, X = load("dev_cases.csv", "dev_truth.npz", f"lr4nf4k_msw3{r_}_lqm70s50_sshigh_uv.npz", 2023); sd = cd.station.to_numpy()
    Rf, Rd = feats(cf, xf, yf), feats(cd, X, Y); Rf -= np.nanmean(Rf, 0); mf, md = meta(cf), meta(cd); Kd = pairs(md["st"], md["d"]); Kx = mf["st"][:, None] == md["st"][None]
    for tag, sf in (("shuffled", rng.permutation(mf["st"])), ("real", mf["st"])):
        D, l, W = direct(Rf, sf, mf["d"]); a, b = proj(Rf, D), proj(Rd, D)
        for k in range(3): print(f"{r_} {tag:8s} dir {k+1} fit share {100*l[k]:5.1f} | DEV-DEV {f3(sh(b[:, k], b[:, k], Kd, md['st'], md['st']))} | b5-DEV {f3(sh(a[:, k], b[:, k], Kx, mf['st'], md['st']))}", flush=True)
    P = W @ D; print(r_, "largest loadings dir 1:", ["%s %d-%d m %+.2f" % (list(RE.V)[i // 11], ED[i % 11], ED[i % 11 + 1], P[i, 0]) for i in np.argsort(-np.abs(P[:, 0]))[:6]])
    C0 = {v: fair(X[v], Y[v]) for v in RE.V}; sg = np.sign(cd.lat.to_numpy(float))[:, None]; zc = np.array([H[j].mean() for j in LB])
    bt = lambda x: np.array(EG.boot(x, sd, np.random.default_rng(3)))
    for K in (1, 3, 6):
        m = np.zeros((len(cd), 33))
        for s in np.unique(md["st"]):
            q = mf["st"] == s; n = q.sum()
            if n: lam = np.clip(l[:K], 0, .9); m[md["st"] == s] = P[:, :K] @ (a[q][:, :K].mean(0) * n * lam / (1 - lam + n * lam))
        dif, bad, line = 0, [], []
        for iv, v in enumerate(RE.V):
            s_ = np.stack([np.interp(H, zc, q) for q in m[:, iv * 11:iv * 11 + 11]]) * (sg if v == "v" else 1); C1 = fair(X[v] + (s_ * X[v].std(1, ddof=1))[:, None], Y[v])
            for bn, j in BD.items():
                c1, c0 = np.nanmean(C1[:, j], 1), np.nanmean(C0[v][:, j], 1); mu = np.nanmean(c0); e = bt(c1 - c0) * 100 / mu; dif = dif + (c1 - c0) / mu / 12
                line.append("%s %s %+.2f" % (v, bn, e[0])); bad += [line[-1]] if e[0] > .5 and e[1] > 0 else []
        print(r_, "k", K, "mean CRPS %+.2f [%+.2f,%+.2f] %%" % tuple(100 * bt(dif)), "worse:", bad, "|", ", ".join(line), flush=True)
