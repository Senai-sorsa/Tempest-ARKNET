"""Q3 + Q4: T bias (member mean - balloon) by year at 5-12 km; out-of-time value of a year-based mean correction; residual vs slow indices; oracle ceiling of own-wind conditioning.
Indices are read only for the case months (<= 2023)."""
from common import *
from tempest.ingest import indices as ix
z = np.load(SC + "/st_T.npz"); X, TT, S, N = z["x"][:, J].astype(float), pd.DatetimeIndex(z["t"]), z["s"], z["names"].tolist()
def get(tag, b): c = frame(tag); x, y = load(tag, b).astype(float), load(tag, "b5_truth" if tag == "b5" else "dev_truth").astype(float); return dict(c=c, x=x, y=y, st=c.station.to_numpy(), F=fair(x, y), e=y - x.mean(1), zn=zone(c.lat.to_numpy()), yr=c.year.to_numpy())
def bs(e, st, nb=2000):
    k = np.isfinite(e); u, g = np.unique(st[k], return_inverse=True); A, C = np.bincount(g, e[k], len(u)), np.bincount(g, minlength=len(u)); r = np.random.default_rng(0).integers(0, len(u), (nb, len(u))); q = A[r].sum(1) / C[r].sum(1)
    return "%+.2f [%+.2f,%+.2f]" % (A.sum() / C.sum(), *np.percentile(q, [2.5, 97.5]))
print("== bias (member mean - balloon, K, 5-12 km mean) by year, station bootstrap")
M = {}
for tag, bench in (("b5", "b5_lr4nf4k_msw3a"), ("b5", "b5_t59p_b5f"), ("b5", "b5_t46c_le2018"), ("dev", "i5e_base"), ("dev", "lr4nf4k_msw3a_lqm70s50_sshigh_uv")):
    r = M[bench] = get(tag, bench)
    for y in np.unique(r["yr"]): k = r["yr"] == y; print(f"  {bench:36s}{y} n {k.sum():4d}", bs(-cm(r["e"][k]), r["st"][k]), "| tropics/mid/polar", *("%+.2f" % -np.nanmean(r["e"][k & (r["zn"] == i)]) for i in range(3)), "| 5-8 / 8-12 km", *("%+.2f" % -np.nanmean(r["e"][k][:, j]) for j in (H[J] < 8000, H[J] >= 8000)))
print("== observed trend and year-to-year scatter of the 44-station mean anomaly, 5-12 km (<= 2021 soundings)")
key = S * 12 + TT.month.to_numpy() - 1; y = TT.year.to_numpy(); am = pd.DataFrame(np.c_[key, y, S, np.nanmean(X, 1)], columns=["k", "y", "s", "T"]).dropna(); base = am[(am.y >= 1991) & (am.y <= 2018)].groupby("k")["T"].mean(); am["a"] = am["T"] - am.k.map(base)
g = am.dropna().groupby(["y", "s"]).a.mean().groupby("y").mean(); f = g[(g.index >= 1991) & (g.index <= 2018)]; p = np.polyfit(f.index, f, 1); print(f"  slope 1991-2018 {10 * p[0]:+.3f} K/decade; scatter about it {np.std(f - np.polyval(p, f.index)):.2f} K; 2019-21 observed minus extrapolated:", *(f"{t} {g[t] - np.polyval(p, t):+.2f}" for t in (2019, 2020, 2021)))
print("== mean shifts (fair CRPS change %, station bootstrap)")
a = M["b5_t59p_b5f"]; s2 = np.nanmean(a["x"].var(1, ddof=1))
print(f"  first-order size: a bias d costs d^2/(2 sigma^2): 0.15 K -> {100 * .15 ** 2 / 2 / s2:.2f} %, 0.3 K -> {100 * .3 ** 2 / 2 / s2:.2f} %, 0.5 K -> {100 * .5 ** 2 / 2 / s2:.2f} % (sigma^2 {s2:.1f})")
for d in (-.45, -.3, -.15, .15, .3, .45): print(f"  <=2018 model, every member {d:+.2f} K, 2019-21:", ch(cm(fair(a["x"] + d, a["y"])), cm(a["F"]), a["st"]))
for lab, tr, te in (("<=2018 model: bias of 2019 -> 2020-21", 2019, a),):
    k = te["yr"] == tr; h = ~k
    for by in ("all", "zone"):
        d = np.full(te["e"].shape, np.nanmean(te["e"][k])) if by == "all" else np.stack([np.nanmean(te["e"][k & (te["zn"] == i)], 0) for i in range(3)])[te["zn"]]
        print(f"  {lab}, by {by}:", ch(cm(fair(te["x"][h] + d[h][:, None], te["y"][h])), cm(te["F"][h]), te["st"][h]))
d = M["lr4nf4k_msw3a_lqm70s50_sshigh_uv"]; b = M["b5_lr4nf4k_msw3a"]
print("  recipe: 2019-21 mean error -> DEV:", ch(cm(fair(d["x"] + np.nanmean(b["e"]), d["y"])), cm(d["F"]), d["st"]), "| oracle DEV mean:", ch(cm(fair(d["x"] + np.nanmean(d["e"]), d["y"])), cm(d["F"]), d["st"]))
o = d["x"] + np.stack([[np.nanmean(d["e"][(d["yr"] == y) & (d["zn"] == i)], 0) for i in range(3)] for y in (2022, 2023)])[d["yr"] - 2022, d["zn"]][:, None]
print("  recipe, oracle: DEV's own mean error by year x zone x level removed (in-sample, not reachable):", ch(cm(fair(o, d["y"])), cm(d["F"]), d["st"]))
print("== Q4: residual of the mean on slow indices x zone x half-year, ridge; fitted on b5 residuals, judged on DEV; and leave-year-out inside b5")
T = ix.load(); T = T[T.index < "2024-01-01"]
def feat(r):
    v = ix.at(T, pd.to_datetime(r["c"].time_utc)).astype(float); mu, sd = np.nanmean(FZ, 0), np.nanstd(FZ, 0); v = np.nan_to_num((v - mu) / sd); v = np.c_[np.ones(len(v)), v, (r["yr"] - 2020) / 1.]
    w = np.zeros((len(v), 6)); w[np.arange(len(v)), r["zn"] * 2 + r["c"].mon.isin([5, 6, 7, 8, 9, 10]).to_numpy()] = 1; return v, np.einsum("ni,nj->nij", v, w).reshape(len(v), -1)
FZ = ix.at(T, pd.to_datetime(b["c"].time_utc)).astype(float)
def fit(A, e, lam): e0 = np.nan_to_num(e); return np.linalg.solve(A.T @ A + lam * np.eye(A.shape[1]), A.T @ e0)
for bench in ("b5_t59p_b5f", "b5_lr4nf4k_msw3a"):
    r = M[bench]; v, A = feat(r)
    for nm, dr in (("indices", [5]), ("indices + year", [])):
        q = np.ones(A.shape[1], bool); [q.__setitem__(slice(i * 6, i * 6 + 6), False) for i in dr]
        for lam in (30, 300):
            out = np.zeros_like(r["e"])
            for y in (2019, 2020, 2021): k = r["yr"] != y; out[~k] = A[~k][:, q] @ fit(A[k][:, q], r["e"][k], lam)
            print(f"  {bench:18s}{nm:15s} ridge {lam:3d}: leave-year-out", ch(cm(fair(r["x"] + out[:, None], r["y"])), cm(r["F"]), r["st"]), end="")
            if bench == "b5_lr4nf4k_msw3a": Ad = feat(d)[1]; print(" | b5 -> DEV", ch(cm(fair(d["x"] + (Ad[:, q] @ fit(A[:, q], r["e"], lam))[:, None], d["y"])), cm(d["F"]), d["st"]), end="")
            print()
print("== own wind: re-pairing members changes no single-height T marginal (check: shuffle members, CRPS difference)")
rg = np.random.default_rng(0); print("  max |difference|", float(np.nanmax(np.abs(fair(d["x"][:, rg.permutation(100)], d["y"]) - d["F"]))))
u, v, uy, vy = (load("dev", n, w).astype(float) for n, w in (("lr4nf4k_msw3a_lqm70s50_sshigh_uv", "u"), ("lr4nf4k_msw3a_lqm70s50_sshigh_uv", "v"), ("dev_truth", "u"), ("dev_truth", "v")))
e = d["x"] - d["x"].mean(1, keepdims=True); U = np.stack([u - u.mean(1, keepdims=True), v - v.mean(1, keepdims=True)], -1); G = np.einsum("nmli,nmlj->nlij", U, U) + 1e-6 * np.eye(2); be = np.linalg.solve(G, np.einsum("nmli,nml->nli", U, e)[..., None])[..., 0]
dy = np.stack([uy - u.mean(1), vy - v.mean(1)], -1); sh = 98 / 100; pr = sh * np.einsum("nli,nli->nl", be, np.nan_to_num(dy)); res = d["x"] - np.einsum("nli,nmli->nml", be, U); ok = np.isfinite(dy).all(-1) & np.isfinite(d["y"])
print("  if the TRUE wind were known (not available when sampling), member T regression on u, v:", ch(np.nanmean(np.where(ok, fair(res + pr[:, None], d["y"]), np.nan), 1), np.nanmean(np.where(ok, d["F"], np.nan), 1), d["st"]))
