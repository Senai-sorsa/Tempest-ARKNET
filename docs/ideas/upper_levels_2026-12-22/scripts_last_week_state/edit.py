p='lw.py'; s=open(p,encoding='utf-8').read()
i=s.index('def solve('); j=s.index('rng = np.random')
new='''LAM = (.01, .1, .5, 2.)
def fit_many(X, y, arms, bnd=band, free=10):
    """X: all columns; arms: name -> column list (the first `free` columns, bias and tide, are always in and never shrunk). One Gram matrix per block of years, so many arms are cheap.
    -> name -> (mean, sd). Ridge picked per band by leaving out blocks of years inside 2004-2014; sd from those left-out years, by band and two-month season"""
    P = {a: (np.full(n, np.nan, "f4"), np.full(n, np.nan, "f4")) for a in arms}; ok = np.isfinite(y) & np.isfinite(X).all(1)
    for b in np.unique(bnd):
        i = np.flatnonzero((bnd == b) & ok); m = FIT[i]
        if m.sum() < 600: continue
        x, t = X[i].astype("f8"), y[i].astype("f8"); mu, sc = x[m].mean(0), x[m].std(0) + 1e-6; mu[:free] = 0; sc[:free] = 1; x = (x - mu) / sc; fo = (yr[i] - 2004) // 3
        G = [x[m & (fo == f)].T @ x[m & (fo == f)] for f in range(4)]; g = [x[m & (fo == f)].T @ t[m & (fo == f)] for f in range(4)]; N = [(m & (fo == f)).sum() for f in range(4)]; GA, gA = sum(G), sum(g)
        near = [m & np.isin(bim[i], (q, (q + 1) % 6, (q - 1) % 6)) for q in range(6)]
        for a, c in arms.items():
            c = np.r_[np.arange(free), np.asarray(c, int)]; pen = np.diag(np.where(c < free, 1e-6, 1.)); I = np.ix_(c, c); best = None
            for l in LAM if len(c) > free else LAM[:1]:
                r = np.zeros(len(i))
                for f in range(4): h = fo == f; r[h] = t[h] - x[h][:, c] @ np.linalg.solve((GA - G[f])[I] + l * (m.sum() - N[f]) * pen, (gA - g[f])[c])
                e = (r[m] ** 2).mean()
                if best is None or e < best[0]: best = (e, l, r)
            P[a][0][i] = x[:, c] @ np.linalg.solve(GA[I] + best[1] * m.sum() * pen, gA[c])
            for q in range(6):
                h = bim[i] == q; h2 = m & h; P[a][1][i[h]] = best[2][h2 if h2.sum() > 150 else near[q]].std()
    return P
'''
s=s[:i]+new+s[j:]
i=s.index('def run('); j=s.index('own = lambda')
s=s[:i]+'''def run(cols, arms, base=None):
    """cols(k) -> dict of named column blocks at level k; arms: name -> list of block names. Returns CRPS (f2) and hits of the 90 % range (int8, -1 = none)"""
    R, V = {a: np.full((n, 30), np.nan, "f2") for a in arms}, {a: np.full((n, 30), -1, "i1") for a in arms}
    for k in range(30):
        b0 = z_mB[:, k] if base is None else base[:, k]; B = cols(k); X = [C0]; pos = {}; w = 10
        for q, v in B.items(): pos[q] = np.arange(w, w + v.shape[1]); w += v.shape[1]; X.append(v)
        P = fit_many(np.concatenate(X, 1).astype("f4"), Y[:, k] - b0, {a: np.concatenate([pos[q] for q in l]) if l else [] for a, l in arms.items()})
        for a, (p, s) in P.items(): e = Y[:, k] - b0 - p; R[a][:, k] = crps(e, s); V[a][:, k] = np.where(np.isfinite(e), abs(e) < 1.645 * s, -1)
    return R, V
cov = lambda v, m, ks: (lambda x: (x == 1).sum() / (x >= 0).sum())(v[m][:, ks])
z_mB = z["mB"][:, 0]
'''+s[j:].replace('z["mB"][:, 0, k]','z_mB[:, k]')
s=s.replace('a, b = a[m][:, ks], b[m][:, ks];','a, b = a[m][:, ks].astype("f4"), b[m][:, ks].astype("f4");')
open(p,'w',encoding='utf-8').write(s)
p='l3_real_chain.py'; s=open(p,encoding='utf-8').read()
i=s.index('src = lambda'); j=s.index('if __name__')
s=s[:i]+'''src = lambda k: min(k, 16); LS = (5, 10, 20, 40, 365)
def cols(k):
    o = {"own": own(k)}
    for L in LS: f = np.asarray(F(L)[:, :, src(k)], "f4"); o[f"S{L}"] = sea(f[:, [0, 1, 2, 3, 4, 5, 12]]); o[f"D{L}"] = sea(f[:, 6:12]); o[f"1{L}"] = sea(f[:, [6, 7, 9, 11]].sum(1, keepdims=True))
    o["raw5"] = sea(np.asarray(F(5)[:, [0, 1, 2, 3, 4, 5, 12], k], "f4")); return o
A = {"chain": [], "own": ["own"], "raw5": ["own", "raw5"]}
for L in LS: A[f"S{L}"] = ["own", f"S{L}"]; A[f"D{L}"] = ["own", f"D{L}"]; A[f"B{L}"] = ["own", f"S{L}", f"D{L}"]; A[f"1{L}"] = ["own", f"1{L}"]
'''+s[j:]
s=s.replace('run(A); np.savez(W + "/l3.npz", names=list(R), R=np.array([R[a] for a in R]).astype("f2"), V=np.array([V[a] for a in V]).astype("f2"))','run(cols, A)')
s=s.replace("np.nanmean(R['chain'][m][:, ks])","np.nanmean(R['chain'][m][:, ks].astype('f4'))").replace("np.nanmean(R['own'][m][:, ks])","np.nanmean(R['own'][m][:, ks].astype('f4'))").replace("np.nanmean(V['chain'][m][:, ks])","cov(V['chain'], m, ks)").replace("np.nanmean(V[a][m][:, ks])","cov(V[a], m, ks)")
open(p,'w',encoding='utf-8').write(s)
