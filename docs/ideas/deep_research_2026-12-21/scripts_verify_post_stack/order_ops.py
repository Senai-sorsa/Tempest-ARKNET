"""Order of the post steps: B blend with the base aloft, R T re-ordering, M wind mean mix, A convective adjustment. All DEV 2022-23 vs the stack, %.
Also: what each step undoes. RE.scores cells + p18/p1 + joint energy of standardised u, v, T + T-wind member correlation. Usage: order_ops.py a|c"""
from common import *
r_ = sys.argv[1]
cf, yf, xf = load("b5_cases.csv", "b5_truth.npz", f"b5_lr4nf4k_msw3{r_}.npz", 2021); cd, Y, X = load("dev_cases.csv", "dev_truth.npz", f"lr4nf4k_msw3{r_}_lqm70s50_sshigh_uv.npz", 2023)
c0 = pd.read_csv(B + "dev_cases.csv"); kd = (c0.year <= 2023).to_numpy(); base = {v: np.sort(np.load(B + "i5e_base.npz")[v][kd].astype(float), 1) for v in RE.V}
ef = std(xf["T"]); rf = (yf["T"] - xf["T"].mean(1)) / xf["T"].std(1, ddof=1); ch = boots(cd.station.to_numpy())
us = np.unique(np.r_[cf.station, cd.station]); fo = dict(zip(us, np.random.default_rng(0).permutation(len(us)) % 4)); ff, fd = cf.station.map(fo).to_numpy(), cd.station.map(fo).to_numpy()
zf, zd = (np.digitize(c.lat.abs(), [30, 50]) for c in (cf, cd)); MAP = {(z, f): fit(ef, rf, ((zf == z) & (ff != f)).astype(float)) for z in range(3) for f in range(4)}
def R_(x): e = std(x["T"]); d = np.stack([e[i] @ MAP[zd[i], fd[i]] for i in range(len(e))]); return {**x, "T": apply(x["T"], d)}
mu = lambda n, v: np.load(B + n + ".npz")[v][kd].astype(float).mean(1)
sh = {v: np.mean([mu(f"gxs_lr4nf4kb16_s{q}", v) - mu(f"gxs_lr4nf4k_s{q}", v) for q in (100, 200, 300)], 0) / 2 for v in "uv"}
OP = {"B": lambda x: blend(x, base), "R": R_, "M": lambda x: {**x, **{v: x[v] + sh[v][:, None] for v in "uv"}}, "A": lambda x: {**x, "T": adjust(x["T"])}}
def score(x):
    o = {}; x32 = {v: x[v].astype(np.float32) for v in RE.V}
    for s in range(0, len(cd), 128):
        for k, q in RE.scores(x32, Y, np.arange(s, min(len(cd), s + 128))).items(): o.setdefault(k, []).append(q)
    o = {k: np.concatenate(q) for k, q in o.items() if not k.startswith("bwind")}; o["p18/p1"] = cr(lay(x["T"], 1000, 18000), lay(Y["T"], 1000, 18000))
    sc = {v: np.nanstd(Y[v], 0) for v in RE.V}; j = slice(None, None, 3); a = np.concatenate([x[v][..., j] / sc[v][j] for v in RE.V], -1); b = np.concatenate([Y[v][:, j] / sc[v][j] for v in RE.V], -1); ok = np.isfinite(b); b = np.nan_to_num(b)
    e = np.full(len(a), np.nan)
    for i in range(len(a)):
        q = a[i][:, ok[i]]; n2 = (q ** 2).sum(1); e[i] = np.sqrt(((q - b[i][ok[i]]) ** 2).sum(1)).mean() - .5 * np.sqrt(np.clip(n2[:, None] + n2 - 2 * q @ q.T, 0, None)).mean()
    o["energy uvT"] = e; return o
def diag(x):
    t = x["T"]; g = -1000 * np.diff(t, axis=-1) / np.diff(H); i5, i14 = (np.argmin(abs(H - z)) for z in (5000, 14000)); r = []
    r.append("unstable >9.81 %: " + " ".join(f"{100 * (g[..., (H[:-1] >= a) & (H[1:] <= b)] > 9.81).mean():.2f}" for a, b in ((0, 1e3), (1e3, 5e3), (5e3, 12e3), (12e3, 18001))))
    lo, hi = (H >= 5000) & (H <= 10000), (H >= 12500) & (H <= 17000); d = t - t.mean(1, keepdims=True); r.append(f"see-saw {np.corrcoef(d[..., lo].mean(2).ravel(), d[..., hi].mean(2).ravel())[0, 1]:+.2f}")
    p, o = lay(t, 1000, 18000), lay(Y["T"], 1000, 18000); w = np.isfinite(o); r.append(f"p18 rmse/spread {np.sqrt(((p.mean(1) - o)[w] ** 2).mean() / p.var(1, ddof=1)[w].mean()):.2f}"); return "; ".join(r)
b0 = score(X); print(f"{'stack':6s}", diag(X)); res = {}
for nm in ("B", "R", "A", "BR", "RB", "BRA", "RBA", "ABR", "BAR", "MBRA", "BRAM"):
    x = X
    for s in nm: x = OP[s](x)
    res[nm] = score(x); print(f"{nm:6s}", diag(x), flush=True)
cells = [k for k in b0]; print(f"{'':16s}", *(f"{n:>21s}" for n in res))
for k in cells: print(f"{k:16s}", *(f"{ch(res[n][k], b0[k]):>21s}" for n in res), flush=True)
print("paired, first vs second:"); 
for a, b in (("BR", "RB"), ("BRA", "RBA"), ("BRA", "ABR"), ("BRA", "BAR"), ("BRAM", "MBRA")): print(a, "vs", b, "; ".join(f"{k} {ch(res[a][k], res[b][k])}" for k in ("p18/p1", "vario T", "vario u", "vario v", "minT_5_18", "crps T 12-18 km", "crps u 12-18 km", "energy uvT")))
