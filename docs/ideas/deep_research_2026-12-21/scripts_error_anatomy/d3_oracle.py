"""Rough oracle bounds. Each map is fitted per variable and level on b5 (<= 2021) and scored on DEV 2022-23 (diagnostic); 'dev*' = same map fitted on
DEV itself, i.e. an optimistic in-sample ceiling, never a candidate. Members 0-49 only, seeds 100/200/300 averaged, 200 station-block draws."""
from common import *
nm = np.nanmean
b5, dv = load("b5"), load("dev")
def stat(D, v):
    c, y, cl, X = D; Y, C = y[v], nm(cl[v], 1); n = len(X); A = nm([x[v].mean(1) for x in X], 0) - C; yy = Y - C
    e = [Y - x[v].mean(1) for x in X]; s2 = [x[v].var(1, ddof=1) for x in X]
    bias = nm(nm(e, 0), 0); slope = np.nansum(yy * A, 0) / np.nansum(np.where(np.isfinite(yy), A * A, np.nan), 0)
    r = np.sqrt(nm(nm(np.square(e), 0), 0) / nm(nm(s2, 0), 0) / 1.01)
    q = np.linspace(.01, .99, 50); z = np.concatenate([a / np.sqrt(s) for a, s in zip(e, s2)]); m = np.concatenate([((x[v] - x[v].mean(1, keepdims=True)) / x[v].std(1, ddof=1, keepdims=True))[:, ::5].reshape(-1, 44) for x in X])
    return dict(bias=bias, slope=np.clip(slope, 0, 1.2), r=r, qz=np.nanquantile(z, q, 0), qm=np.quantile(m, q, 0))
def apply(x, v, C, S, kind):
    mu, C1 = x.mean(1, keepdims=True), C[:, None]; d = x - mu
    if kind == "bias": return x + S["bias"]
    if kind == "slope": return np.where(np.isfinite(C1), C1 + S["slope"] * (mu - C1), mu) + d
    if kind == "spread_level": return mu + d * S["r"]
    if kind == "spread_band":
        f = np.ones(44)
        for j in BAND.values(): f[j] = np.sqrt((S["r"][j] ** 2).mean())
        return mu + d * f
    if kind == "shape":
        sd = d.std(1, ddof=1, keepdims=True); z = d / sd
        return mu + sd * np.stack([np.interp(z[..., j], S["qm"][:, j], S["qz"][:, j]) + np.where(z[..., j] > S["qm"][-1, j], z[..., j] - S["qm"][-1, j], 0) + np.where(z[..., j] < S["qm"][0, j], z[..., j] - S["qm"][0, j], 0) for j in range(44)], -1)
    raise KeyError(kind)
F = {"b5": {v: stat(b5, v) for v in V}, "dev*": {v: stat(dv, v) for v in V}}
for v in V: print(v, "level spread factor b5", np.round(F["b5"][v]["r"][24:], 2).tolist(), "\n   dev", np.round(F["dev*"][v]["r"][24:], 2).tolist())
c, y, cl, X = dv; st = c.station.to_numpy(); W = boot_idx(st); CM = {v: nm(cl[v], 1) for v in V}; sel = np.arange(len(c))
def sc(x): return {**RE.scores(x, y, sel), **RE.tails(x, y, sel, st)}
half = lambda x: {v: x[v][:, :50] for v in V}
B = [sc(half(x)) for x in X]; rows = {}
def cmp(name, S):
    for k in B[0]:
        a, b = nm([s[k] for s in S], 0), nm([s[k] for s in B], 0); ok = np.isfinite(a + b); d = lambda w: 100 * ((w[..., ok] @ a[ok]) / (w[..., ok] @ b[ok]) - 1)
        p, lo, hi = d(np.ones(len(a))), *np.percentile(d(W), [2.5, 97.5]); rows[(k, name)] = f"{p:+.1f}{'*' if lo > 0 or hi < 0 else ' '}"
for kind in ("bias", "slope", "spread_band", "spread_level", "shape"):
    for t in ("b5", "dev*"):
        cmp(f"{kind}|{t}", [sc({v: apply(half(x)[v], v, CM[v], F[t][v], kind).astype(np.float32) for v in V}) for x in X])
cmp("100 members", [sc(x) for x in X])
cmp("pool 3 seeds (99)", [sc({v: np.concatenate([x[v][:, 33 * i:33 * i + 33] for i, x in enumerate(X)], 1) for v in V})])
print("\n% change on DEV vs the same 50 raw members (* = 95% CI excludes 0); compare with seed noise 0.2-0.9 % crps, up to 2.4 % T tails")
print(pd.Series(rows).unstack().reindex(columns=list(dict.fromkeys(k[1] for k in rows)), index=list(B[0])).to_string())
