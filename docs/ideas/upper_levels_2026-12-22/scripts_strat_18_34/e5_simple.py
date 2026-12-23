"""Other kinds of model on the same split as nets.py (folds 0-5: years AND stations unseen; 6: 2021). Usage: e5_simple.py knn|eof|gbm <fold>
knn: 100 nearest past columns among 70,000 training rows, inputs scaled by how much a ridge fit uses them; mean and spread of their change from 18 km.
eof: change from 18 km in 12 EOFs, ridge on the inputs times season, latitude shape and a turning QBO phase (angle of qbo30, qbo50; first two harmonics); spread from a second ridge on log |error|.
gbm: quantile boosting (9 quantiles, 60 depth-4 trees each, 64 bins, 50,000 rows) for u and T at 22, 27, 32 km; compared by pinball loss.
RULE: pass alone = CRPS (pinball for gbm) better than base with CI clear of 0; pass in the stack = stack of net + model better than net alone by > 1 % (scores.py)."""
from nets import *
var, f = sys.argv[1], int(sys.argv[2]); t0 = time.time(); R = np.random.default_rng(f); out = os.path.join(os.environ["S34"], f"p_{var}_{f}.npz"); tr, te = split(f)
def lines(c): print(var, f, "crps", " ".join(f"{v}{b} {np.nanmean(c[:, cols(v, b)]):.3f}" for v in VARS for b in BAND), f"{time.time()-t0:.0f}s", flush=True)
def full(i): X, Y = xy(i); ok = np.isfinite(Y[:, list(range(12)) + [2 * E + k for k in range(12)]]).all(1); return i[ok], X[ok], Y[ok]
def ridge(B, Y, a): return np.linalg.solve(B.T @ B + a * np.eye(B.shape[1]), B.T @ Y)
if var in ("knn", "eof"):
    X2, Y2 = xy(te); i, X, Y = full(np.sort(R.permutation(tr)[:200000])); ym = np.nanmean(Y, 0); ys = np.nanstd(Y, 0); Yn = np.nan_to_num((Y - ym) / ys); xm, xs = X.mean(0), X.std(0) + 1e-3
if var == "knn":
    from scipy.spatial import cKDTree
    A = (X - xm) / xs; co = ridge(A, Yn, 50.0); w = np.sqrt((co ** 2).mean(1)); w = w / w.max() + .15; j = R.permutation(len(A))[:70000]; tree = cKDTree(A[j] * w); _, nb = tree.query((X2 - xm) / xs * w, k=100, workers=2)
    mu, sd = np.empty_like(Y2), np.empty_like(Y2); Yj = Y[j]
    for a in range(0, len(nb), 4000):
        q = Yj[nb[a:a + 4000]]; n = np.isfinite(q).sum(1); m = np.nanmean(q, 1); s = np.nanstd(q, 1)
        mu[a:a + 4000] = np.where(n > 10, m, ym); sd[a:a + 4000] = np.where(n > 10, np.maximum(s, .2), ys)
elif var == "eof":
    def B(X):
        A = (X - xm) / xs; s = X[:, 0:1]; ph = np.arctan2(X[:, 20] + 5, X[:, 19] + 5); am = np.hypot(X[:, 20] + 5, X[:, 19] + 5) / 15
        q = np.stack([am * np.cos(ph), am * np.sin(ph), np.cos(2 * ph), np.sin(2 * ph)], 1)
        se = np.c_[np.ones(len(X)), X[:, 3:5], X[:, 3:4] * X[:, 4:5], X[:, 4:5] ** 2]
        lat = np.c_[np.ones(len(X)), s, s**2, s**3, s**4, np.exp(-(np.degrees(np.arcsin(np.clip(s, -1, 1))) / 12) ** 2)]
        pr = lambda a, b: (a[:, :, None] * b[:, None]).reshape(len(a), -1); L = pr(se, lat)
        return np.c_[pr(L, A[:, 10:19]), L, pr(L[:, :18], q), A[:, 1:3], A[:, 7:10]].astype("f8")
    j = R.permutation(len(X))[:60000]; Bj = B(X[j]); U, S, V = np.linalg.svd(Yn[j][:20000], full_matrices=False); V = V[:12]
    co = ridge(Bj, Yn[j] @ V.T, 30.0) @ V; e = np.log(np.abs(Yn[j] - Bj @ co) + .02); em = e.mean(0); cs = ridge(Bj, e - em, 300.0)
    s0 = np.sqrt(np.mean(((Yn[j] - Bj @ co) / np.exp(Bj @ cs)) ** 2, 0)); mu, sd = np.empty_like(Y2), np.empty_like(Y2)
    for a in range(0, len(X2), 20000):
        p = B(X2[a:a + 20000]); mu[a:a + 20000] = p @ co * ys + ym; sd[a:a + 20000] = np.clip(np.exp(p @ cs) * s0, .1, 4) * ys
if var in ("knn", "eof"): np.savez(out, i=te, mu=mu.astype("f4"), sd=sd.astype("f4")); lines(crps_g(Y2, mu, sd)); sys.exit()
Q = np.arange(1, 10) / 10; T = [(v, h) for v in (0, 2) for h in (22000, 27000, 32000)]; d = np.load(os.path.join(os.environ["S34"], f"p_base_{f}.npz"))
te2 = np.sort(R.permutation(len(te))[:15000]); X2, Y2 = xy(te[te2]); X, Y = xy(np.sort(R.permutation(tr)[:110000]))
edges = [np.unique(np.quantile(X[:, c], np.linspace(0, 1, 65)[1:-1])) for c in range(X.shape[1])]
bi = lambda A: np.stack([np.searchsorted(edges[c], A[:, c], side="right") for c in range(A.shape[1])], 1).astype(np.int64); G, G2 = bi(X), bi(X2); F = G.shape[1]
def tree(G, g, r, q, dep=4, ml=100):
    node = np.zeros(len(G), np.int64); sp = []
    for l in range(dep):
        nn = 2 ** l; best = np.full(nn, 0.0); bf = np.zeros(nn, int); bb = np.full(nn, 99)
        for c in range(F):
            k = node * 64 + G[:, c]; s = np.bincount(k, g, nn * 64).reshape(nn, 64).cumsum(1); n = np.bincount(k, minlength=nn * 64).reshape(nn, 64).cumsum(1); S, N = s[:, -1:], n[:, -1:]
            ga = np.where((n >= ml) & (N - n >= ml), s**2 / np.maximum(n, 1) + (S - s) ** 2 / np.maximum(N - n, 1) - S**2 / np.maximum(N, 1), -1)
            b = ga.argmax(1); v = ga[np.arange(nn), b]; m = v > best; best[m], bf[m], bb[m] = v[m], c, b[m]
        sp.append((bf, bb)); node = 2 * node + (G[np.arange(len(G)), bf[node]] > bb[node])
    o = np.argsort(node, kind="stable"); u, st = np.unique(node[o], return_index=True); leaf = np.zeros(2 ** dep)
    for a, b in zip(u, np.split(r[o], st[1:])): leaf[a] = np.quantile(b, q)
    return sp, leaf
def run(t, G):
    sp, leaf = t; node = np.zeros(len(G), np.int64)
    for bf, bb in sp: node = 2 * node + (G[np.arange(len(G)), bf[node]] > bb[node])
    return leaf[node]
for v, h in T:
    c = v * E + int(np.flatnonzero(EXT_M == h)[0]); ok = np.flatnonzero(np.isfinite(Y[:, c]))[:50000]; y, g = Y[ok, c], G[ok]; P = []
    for q in Q:
        a = np.full(len(y), np.quantile(y, q)); p = np.full(len(G2), a[0])
        for _ in range(60): r = y - a; t = tree(g, np.where(r > 0, q, q - 1), r, q); a += .2 * run(t, g); p += .2 * run(t, G2)
        P.append(p)
    P = np.sort(np.stack(P, 1), 1); y2 = Y2[:, c:c + 1]; pb = lambda p: ((y2 - p) * (Q - (y2 < p))).mean(1); m, s = d["mu"][te2][:, c:c + 1], d["sd"][te2][:, c:c + 1]; N = m + s * norm.ppf(Q); a, b = pb(P), pb(N)
    q3 = boot(a - b, M["st"][te[te2]].astype(int) * 100 + M["mo"][te[te2]], b)
    print("gbm", f, VARS[v], h, f"pinball vs base net {q3[0]:+.2f} % [{q3[1]:+.2f},{q3[2]:+.2f}]; half-half stack {100*(np.nanmean(pb(.5*P+.5*N))/np.nanmean(b)-1):+.2f} %", f"{time.time()-t0:.0f}s", flush=True)
