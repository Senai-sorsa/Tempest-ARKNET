"""Chain versus one model on the SAME rows and inputs. Fit 2005-2021, scored on DEV 2022-23 (look only), day bootstrap.
Mode C (climatology, what production does): the 9-18 km part is drawn from its climatology given place, season, QBO, ENSO; every form gets
the same 9-18 km members (the generator's job), except 'analogue', which brings its own. Mode O: the true 9-18 km column is given.
Forms (anomalies from one climatology; linear Gaussian links inside 20 classes, so the ONLY difference is the wiring):
 prod     16-18 km + QBO -> 20-34 (one correlation matrix for all classes) -> 36-74 with 6 km vertical correlation, T, U, V independent (as served)
 chain    same inputs, each link with its full class covariance (the best a chain of this wiring can be)
 skip     links also see the whole column below (9-18; 9-34). Full rank: this IS the joint Gaussian of the whole column, only drawn in steps
 skip+slow  skip, and every link also sees QBO, ENSO, F10.7
 lowrank  joint Gaussian from 20 whole-column patterns plus independent rest
 topdown  20-34 km first given 9-18, then 36-74 given only the top 28-34 (middle-out wiring)
 analogue real whole columns of the same class: C = random with near QBO, O = residuals of the 50 best analogues added to the skip mean
 copula   prod's values at every height re-ordered with skip's member ranks (keeps the existing pieces' marginals)
PASS RULE (before running): one model is worth building if skip or another joint form beats 'chain' by >= 2 % on CRPS in any band of 20-74 km or
>= 5 % on a joint measure, interval below 0, and nothing worse by > 1 %. The gap prod -> chain is what better noise inside the present wiring gives."""
from om import *
MODE, M = sys.argv[1], 50; NEWC = ("" if len(sys.argv) < 3 else sys.argv[2])
tr, te = load(2005, 2021), load(2022, 2023); q = np.load(C + "/anom.npz"); R, Rt = q["R"], q["Rt"][::2]; te = {k: te[k][::2] for k in ("cls", "day", "slow", "lat")}
n, D = Rt.shape; rng = np.random.default_rng(1); SL = {"qe": [0, 1, 2], "q": [0, 1], "all": [0, 1, 2, 3], "no": []}; EPS = {}
def solve(I, Y, lam=1e-3): r = Ridge(I, Y, lam); return r, Y - r(I)
def chol(S): return np.linalg.cholesky(S + 1e-6 * np.diag(np.diag(S)) + 1e-9 * np.eye(len(S)))
lowM = np.zeros((n, M, 30), "f4"); cl_ = [(np.flatnonzero(tr["cls"] == c), np.flatnonzero(te["cls"] == c)) for c in range(20)]; L_ = ix(LOW)
for a, b in cl_:
    if MODE == "O": lowM[b] = Rt[b][:, None, L_]; continue
    r, e = solve(tr["slow"][a][:, SL["qe"]], R[a][:, L_].astype(float)); lowM[b] = r(te["slow"][b][:, SL["qe"]])[:, None] + rng.normal(size=(len(b), M, 30)) @ chol(np.cov(e.T)).T
def run(links, seed=5):
    """links: (input dims, slow set, output dims, 'full' | 'onecorr' | 'vert6'); returns (n, M, 114)"""
    g = np.random.default_rng(seed); out = np.zeros((n, M, D), "f4"); out[:, :, L_] = lowM
    for I, sl, O, kind in links:
        f = [solve(np.c_[R[a][:, I], tr["slow"][a][:, SL[sl]]].astype(float), R[a][:, O].astype(float)) for a, _ in cl_]
        if kind == "onecorr": W = np.concatenate([e / e.std(0) for _, e in f]); K = chol(np.corrcoef(W.T))
        if kind == "vert6": h, v = Z[O % NZ], O // NZ; K = chol(np.exp(-.5 * ((h[:, None] - h) / 6.0) ** 2) * (v[:, None] == v) + 1e-4 * np.eye(len(O)))
        for (a, b), (r, e) in zip(cl_, f):
            K1 = chol(np.cov(e.T)) if kind == "full" else e.std(0)[:, None] * K
            s = np.repeat(te["slow"][b][:, SL[sl]], M, 0); m = r(np.c_[out[b][:, :, I].reshape(-1, len(I)), s]).reshape(len(b), M, -1)
            out[b[:, None, None], np.arange(M)[None, :, None], O[None, None]] = m + g.normal(size=m.shape) @ K1.T
    return out
T3, L18, MI, UPi, L34 = ix(TOP3), ix(LOW), ix(MID), ix(UP), ix(np.arange(18)); M18 = np.r_[ix([9]), ix(MID)]
def lowrank(k=20):
    out = np.zeros((n, M, D), "f4"); out[:, :, L_] = lowM; g = np.random.default_rng(5); O = np.setdiff1d(np.arange(D), L_)
    for a, b in cl_:
        X = R[a].astype(float); mu, sd = X.mean(0), X.std(0); S = np.corrcoef(X.T); w, V = np.linalg.eigh(S); F = V[:, -k:] * np.sqrt(w[-k:]); S1 = F @ F.T; S1[np.diag_indices(D)] = 1
        G = np.linalg.solve(S1[np.ix_(L_, L_)] + 1e-3 * np.eye(30), S1[np.ix_(L_, O)]).T; K = chol(S1[np.ix_(O, O)] - G @ S1[np.ix_(L_, O)] + 1e-4 * np.eye(len(O)))
        m = ((lowM[b] - mu[L_]) / sd[L_]) @ G.T + g.normal(size=(len(b), M, len(O))) @ K.T; out[b[:, None, None], np.arange(M)[None, :, None], O[None, None]] = mu[O] + sd[O] * m
    return out
def analogue():
    out = np.zeros((n, M, D), "f4"); out[:, :, L_] = lowM; O = np.setdiff1d(np.arange(D), L_); g = np.random.default_rng(5)
    for a, b in cl_:
        if MODE == "C":
            d = ((tr["slow"][a][None, :, :2] - te["slow"][b][:, None, :2]) ** 2).sum(2)
            for i, j in enumerate(b): k = np.argpartition(d[i], len(a) // 5)[:len(a) // 5]; out[j] = R[a[g.choice(k, M, replace=False)]]
        else:
            r, e = solve(R[a][:, L_].astype(float), R[a][:, O].astype(float)); P, p = r(R[a][:, L_].astype(float)), r(Rt[b][:, L_].astype(float)); s = P.std(0) + 1e-6; P, p1 = P / s, p / s
            for i in range(0, len(b), 100):
                d = (p1[i:i + 100] ** 2).sum(1)[:, None] + (P ** 2).sum(1)[None] - 2 * p1[i:i + 100] @ P.T; k = np.argpartition(d, M, 1)[:, :M]
                out[b[i:i + 100][:, None, None], np.arange(M)[None, :, None], O[None, None]] = p[i:i + 100][:, None] + e[k]
    return out
def crps(X, y):                      # X (n, M, k), y (n, k), fair ensemble CRPS
    s = np.sort(X, 1); w = (2 * np.arange(1, M + 1) - M - 1)[None, :, None]; return np.abs(X - y[:, None]).mean(1) - (s * w).sum(1) / (M * (M - 1))
Tb = tr["X"][:, 0].mean(0); dz = np.gradient(Z.astype(float)); sdg = np.concatenate([R[:, NZ * v:NZ * (v + 1)].std(0) for v in range(3)]); col = lambda v, h: NZ * v + int(np.flatnonzero(Z == h)[0])
def func():
    F = {}
    def lin(name, terms):
        w = np.zeros(D); 
        for i, a in terms: w[i] += a
        F[name] = w
    for a, b in ((16, 20), (14, 24), (12, 30), (34, 36), (30, 40), (18, 40), (24, 60)): lin(f"U{b}-U{a}", [(col(1, b), 1), (col(1, a), -1)]); lin(f"T{b}-T{a}", [(col(0, b), 1), (col(0, a), -1)])
    for a, b in ((14, 24), (28, 40), (9, 34), (9, 50), (9, 70)): lin(f"dlnp {a}-{b}", [(k, 100 * 34.16 * dz[k] / Tb[k] ** 2) for k in range(NZ) if a <= Z[k] <= b])     # % change of pressure at the top for a given bottom pressure
    return F
FN = func(); FW = np.stack(list(FN.values()), 1); HB = {"20-26": (20, 26), "28-34": (28, 34), "36-48": (36, 48), "50-60": (50, 60), "62-74": (62, 74)}
def score(X):
    o = {}; c = np.concatenate([crps(X[:, :, i:i + 19], Rt[:, i:i + 19]) for i in range(0, D, 19)], 1)
    for b, (l, h) in HB.items():
        for v in range(3): o[f"{'TUV'[v]} {b}"] = c[:, NZ * v + np.flatnonzero((Z >= l) & (Z <= h))].mean(1)
    f = crps(X @ FW, Rt @ FW); o.update({k: f[:, i] for i, k in enumerate(FN)})
    Y, y = X / sdg, Rt / sdg; e = np.sqrt(((Y - y[:, None]) ** 2).mean(2)).mean(1); s = np.zeros(n)
    for k in range(1, 13): s += np.sqrt(((Y - np.roll(Y, k, 1)) ** 2).mean(2)).mean(1)
    o["energy 9-74"] = e - .5 * s / 12; j = [np.flatnonzero(np.isin(np.arange(D) % NZ, h)) for h in (LOW, MID, UP)]; v = np.zeros(n)
    for a, b in ((0, 1), (0, 2), (1, 2)):
        for p, r in zip(rng_pairs[a, b][0], rng_pairs[a, b][1]): v += (np.sqrt(np.abs(Y[:, :, p] - Y[:, :, r])).mean(1) - np.sqrt(np.abs(y[:, p] - y[:, r]))) ** 2
    o["variogram across links"] = v; return o
g0 = np.random.default_rng(3); gi = [np.flatnonzero(np.isin(np.arange(D) % NZ, h)) for h in (LOW, MID, UP)]; rng_pairs = {(a, b): (g0.choice(gi[a], 60), g0.choice(gi[b], 60)) for a, b in ((0, 1), (0, 2), (1, 2))}
S = {}; pr = run([(T3, "q", MI, "onecorr"), (M18, "no", UPi, "vert6")]); S["prod"] = score(pr)
sk = run([(L18, "q", MI, "full"), (L34, "no", UPi, "full")]); S["skip"] = score(sk)
j = np.argsort(np.argsort(sk, 1), 1); cp = np.take_along_axis(np.sort(pr, 1), j, 1); cp[:, :, L_] = lowM; S["copula"] = score(cp); pr = sk = cp = j = None
for nm, f in (("chain", lambda: run([(T3, "q", MI, "full"), (M18, "no", UPi, "full")])), ("skip+slow", lambda: run([(L18, "all", MI, "full"), (L34, "all", UPi, "full")])),
              ("topdown", lambda: run([(L18, "q", MI, "full"), (ix(np.arange(14, 18)), "no", UPi, "full")])), ("lowrank", lowrank), ("analogue", analogue)): S[nm] = score(f()); print("done", nm, flush=True)
np.savez(C + f"/p2_{MODE}.npz", **{f"{a}|{b}": v for a, d in S.items() for b, v in d.items()}, day=te["day"], lat=te["lat"], cls=te["cls"])
rat = dayboot(te["day"]); g = lambda r: "%+6.1f[%+5.1f,%+5.1f]" % tuple(100 * (x - 1) for x in r); O = ["skip", "skip+slow", "lowrank", "topdown", "analogue", "copula"]
print(f"MODE {MODE}  n {n}, days {len(np.unique(te['day']))}. Score of chain, then % change: prod->chain | others versus chain (negative = better)"); print(" " * 24, "chain      chain vs prod        ", "               ".join(O))
for k in S["chain"]: print(f"{k:24}{S['chain'][k].mean():7.3f}", g(rat(S["chain"][k], S["prod"][k])), "|", *[g(rat(S[m][k], S["chain"][k])) for m in O])
