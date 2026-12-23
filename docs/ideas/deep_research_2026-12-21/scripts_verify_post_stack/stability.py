"""T re-ordering: is the p18/p1 gain stable? DEV 2022-23, change vs the stack, %. Fit variants (always 2019-21, scored station left out unless said):
fold seeds, one year only, leave one year out, one 50-member half in fit and score, no zones, neighbour zone's map, one hemisphere -> the other,
all stations within 15 deg latitude left out, smooth |lat| kernel instead of zones. Then hard-edge test near 30 and 50 deg. Usage: stability.py a|b|c"""
from common import *
r_ = sys.argv[1]
cf, yf, xf = load("b5_cases.csv", "b5_truth.npz", f"b5_lr4nf4k_msw3{r_}.npz", 2021); cd, Y, X = load("dev_cases.csv", "dev_truth.npz", f"lr4nf4k_msw3{r_}_lqm70s50_sshigh_uv.npz", 2023)
T, yT = X["T"], Y["T"]; ef = std(xf["T"]); rf = (yf["T"] - xf["T"].mean(1)) / xf["T"].std(1, ddof=1); ch = boots(cd.station.to_numpy())
la, ld = cf.lat.to_numpy(), cd.lat.to_numpy(); sf, sd = cf.station.to_numpy(), cd.station.to_numpy(); yr = cf.year.to_numpy()
zf, zd = np.digitize(abs(la), [30, 50]), np.digitize(abs(ld), [30, 50]); us = np.unique(np.r_[sf, sd])
def run(groups, wt, x=T, e=ef):
    """groups: per DEV case key; wt(key) -> fit weights"""
    d = np.zeros_like(x); E = std(x)
    for g in pd.unique(pd.Series(groups)): m = np.asarray([q == g for q in groups]); d[m] = E[m] @ fit(e, rf, wt(g))
    return apply(x, d)
def folds(seed): fo = dict(zip(us, np.random.default_rng(seed).permutation(len(us)) % 4)); return np.array([fo[s] for s in sf]), np.array([fo[s] for s in sd])
def zoned(seed=0, keep=np.ones(len(sf), bool), zmap=lambda z: z, **k):
    a, b = folds(seed); return run(list(zip(zd, b)), lambda g: ((zf == zmap(g[0])) & (a != g[1]) & keep).astype(float), **k)
los = lambda f: run(list(sd), f)       # leave one station out
lat = dict(zip(sd, ld)); kern = lambda s, h: np.exp(-.5 * ((abs(la) - abs(lat[s])) / h) ** 2) * (sf != s)
V = {"original spec": lambda: zoned()}
for s in (1, 2, 3, 4): V[f"fold seed {s}"] = lambda s=s: zoned(s)
for y in (2019, 2020, 2021): V[f"fit {y} only"] = lambda y=y: zoned(keep=yr == y); V[f"fit without {y}"] = lambda y=y: zoned(keep=yr != y)
V["one map, no zones"] = lambda: los(lambda s: (sf != s).astype(float))
V["zone map of next zone poleward"] = lambda: zoned(zmap=lambda z: (1, 2, 1)[z]); V["zone map of 0-30 everywhere"] = lambda: zoned(zmap=lambda z: 0)
V["zones, other hemisphere only"] = lambda: run(list(zip(zd, ld > 0)), lambda g: ((zf == g[0]) & ((la > 0) != g[1])).astype(float))
V["kernel 10 deg"] = lambda: los(lambda s: kern(s, 10)); V["kernel 10, +-15 deg |lat| left out"] = lambda: los(lambda s: np.exp(-.5 * ((abs(la) - abs(lat[s])) / 20) ** 2) * (abs(abs(la) - abs(lat[s])) > 15))
ex = lambda t: {"p18/p1": cr(lay(t, 1000, 18000), lay(yT, 1000, 18000)), "p18/p0": cr(lay(t, 0, 18000), lay(yT, 0, 18000)), "vario T": RE.vario(t.astype(np.float32), yT.astype(np.float32))}
def show(nm, t, x=T):
    a, b = ex(t), ex(x); z = [ch(np.where(zd == i, a["p18/p1"], np.nan), b["p18/p1"]) for i in range(3)]; q = np.isfinite(lay(yT, 1000, 18000))
    p, o = lay(t, 1000, 18000), lay(yT, 1000, 18000); rs = [np.sqrt(((p.mean(1) - o)[q & (zd == i)] ** 2).mean() / p.var(1, ddof=1)[q & (zd == i)].mean()) for i in range(3)]
    print(f"{r_} {nm:36s}", *(f"{k} {ch(a[k], b[k])}" for k in a), "| lat 0-30/30-50/>50", *z, "rmse/spread", *(f"{v:.2f}" for v in rs), flush=True)
def orig():     # the original code path, for the self-check
    a, b = folds(0); d = np.zeros_like(T); ok = np.isfinite(rf).all(1); E = std(T)
    for z in range(3):
        for f in range(4):
            tr, te = (zf == z) & (a != f), (zd == z) & (b == f); g = (ef[tr] @ G).reshape(-1, 4); S0 = np.cov(g.T); s = np.sqrt(np.diag(S0)); S1 = np.corrcoef((rf[tr & ok] @ G).T) * s * s[:, None]
            h, hi = root(S0, .5), root(S0, -.5); A = hi @ root(h @ S1 @ h, .5) @ hi; d[te] = (E[te] @ G) @ (A - np.eye(4)) @ np.linalg.solve(S0, g.T @ ef[tr].reshape(-1, len(H)) / len(g))
    return apply(T, d)
assert np.allclose(orig(), zoned()); print("self-check: same members as the original spec; fit cases with all 44 levels finite: %.2f of %d, by zone" % (np.isfinite(rf).all(1).mean(), len(rf)), [round(np.isfinite(rf).all(1)[zf == i].mean(), 2) for i in range(3)])
show("stack", T)
for k, f in V.items(): show(k, f())
for h, s in (("first", slice(0, 50)), ("second", slice(50, 100))): x = T[:, s]; show(f"{h} 50 members, fit and score", zoned(x=x, e=std(xf['T'][:, s])), x)
rgn = np.random.default_rng(9); x = T; show("control: random order aloft (>11 km)", np.where(H > 11000, np.take_along_axis(T, rgn.random(T.shape[:2]).argsort(1)[..., None], 1), T))
for edge, (lo, hi) in {30: (0, 1), 50: (1, 2)}.items():
    m = abs(abs(ld) - edge) < 7; e = std(T[m]); D = [e @ fit(ef, rf, (zf == z).astype(float)) for z in (lo, hi)]; P = [lay(apply(T[m], d), 1000, 18000).std(1).mean() for d in D]
    KK = [e @ fit(ef, rf, np.exp(-.5 * ((abs(la) - q) / 10) ** 2)) for q in (edge - .5, edge + .5)]; PK = [lay(apply(T[m], d), 1000, 18000).std(1).mean() for d in KK]
    print(f"edge {edge} deg, {len(set(sd[m]))} stations within 7 deg: p18/p1 spread jump across the edge, zones {100*(P[1]/P[0]-1):+.1f} %, kernel over 1 deg {100*(PK[1]/PK[0]-1):+.1f} %")
