"""State-dependent copula for strat_v2_fit2021 (follows copula34.py and rough_why.py). One correlation matrix per class of the model's own spread; means and sds of every single height stay as shipped.
Class = quantile of a = mean over u, v, T and 24-32 km of log(model sd): known at run time from the 16-18 km top. sd3 / sd5 / sd8 = 3, 5, 8 classes; latB = three |lat| bands (copula34).
RULE SET BEFORE THE RUN, on part A only (2021, unseen stations): pass = step CRPS better with the whole CI below 0 for u, v and T in both 24-30 and 30-34 km, those step sd ratios within 0.90-1.10, and every per-height CRPS change within +-0.3 %. Take the smallest class count that passes. b5 and DEV are looks. Usage: copula_state.py <seed>"""
import sys; sys.stdout.reconfigure(encoding="utf-8")
SEED = int(sys.argv[1])
from ua import *
from scipy.stats import rankdata
z = np.load(os.path.join(CACHE, "rows_2021.npz")); d = {k: z[k] for k in z.files}; rng = np.random.default_rng(0); E = len(EXT_M)
def zscore(i):
    X = SE.features(d["lat"][i], d["lon"][i], d["time"][i], d["elev"][i], {v: d[v][i, :3] for v in VARS}, SE.qbo_at(TAB, d["time"][i]))
    mu, sd = EXT.predict(X); return (np.concatenate([d[v][i, 3:] - d[v][i, 2:3] for v in VARS], 1) - mu) / sd, amp(sd)
def pd_chol(C):
    w, V = np.linalg.eigh(C); C = (V * np.maximum(w, 1e-4)) @ V.T; q = np.sqrt(np.diag(C)); return np.linalg.cholesky(C / np.outer(q, q))
def corr(Z, how):
    k = Z.shape[1]; C = np.eye(k); Z = np.clip(Z, -3, 3) if how == "clip" else Z
    for i in range(k):
        for j in range(i):
            m = np.isfinite(Z[:, i]) & np.isfinite(Z[:, j]); a, b = Z[m, i], Z[m, j]
            if how == "rank": a, b = rankdata(a), rankdata(b)
            r = np.corrcoef(a, b)[0, 1]; C[i, j] = C[j, i] = 2 * np.sin(np.pi / 6 * r) if how == "rank" else r
    return pd_chol(C)
lb = lambda la: np.digitize(np.abs(la), [25, 50]); KL = (EXT_M >= 24000) & (EXT_M <= 32000)
amp = lambda sd: np.log(sd.reshape(len(sd), 3, E)[:, :, KL]).mean((1, 2))
def fitset(i):
    if len(i) > 60000: i = rng.permutation(i)[:60000]
    Z, am = zscore(i); g = lb(d["lat"][i]); o = {"ship": ("one", None, [EXT.L]), "latB": ("lat", None, [corr(Z[g == b], "raw") for b in range(3)])}
    for k in (3, 5, 8): e = np.quantile(am, np.arange(1, k) / k); c = np.digitize(am, e); o[f"sd{k}"] = ("sd", e, [corr(Z[c == b], "raw") for b in range(k)])
    return o
def draw(lat, lon, t, elev, top, C, seed):
    n, M = top["T"].shape[:2]; r = lambda x: np.repeat(np.asarray(x), M); tp = {v: top[v].reshape(n * M, 3) for v in VARS}; kind, e, L = C
    mu, sd = EXT.predict(SE.features(r(lat), r(lon), r(t), r(elev), tp, SE.qbo_at(TAB, r(t)))); w = np.random.default_rng(seed).standard_normal(mu.shape)
    g = np.zeros(n * M, int) if kind == "one" else r(lb(lat)) if kind == "lat" else np.digitize(amp(sd), e); y = np.empty_like(mu)
    for b in range(len(L)): y[g == b] = w[g == b] @ L[b].T
    y = mu + sd * y; return {v: (tp[v][:, -1:] + y[:, i * E:(i + 1) * E]).reshape(n, M, E) for i, v in enumerate(VARS)}
ik = lambda q: int(np.flatnonzero(EXT_M == q * 1000)[0]); GR = {"19-24": [(19, 21), (20, 22), (22, 24)], "24-30": [(24, 26), (26, 28), (28, 30)], "30-34": [(30, 32), (32, 34)]}
def measure(x, y):
    o, sr = {}, {}
    for v in VARS:
        o[f"{v} levels"] = np.nanmean(cr(x[v], y[v]), 1)
        for g, ps in GR.items():
            a = np.stack([x[v][:, :, ik(q)] - x[v][:, :, ik(p)] for p, q in ps], 2); b = np.stack([y[v][:, ik(q)] - y[v][:, ik(p)] for p, q in ps], 1); o[f"{v} step {g}"] = np.nanmean(cr(a, b), 1)
            m = np.isfinite(b); am = a.transpose(0, 2, 1)[m]; b = b[m]; wd = lambda s: np.subtract(*np.percentile(s, [95, 5])); sr[f"{v} {g}"] = (am.std() / b.std(), wd(am) / wd(b), len(b))
    k = EXT_M <= 30000; o["T mean 19-30"] = cr(x["T"][:, :, k].mean(2), y["T"][:, k].mean(1)); f = lambda q: np.sqrt(q["u"] ** 2 + q["v"] ** 2)
    o["peak speed 19-30"] = cr(f(x)[:, :, k].max(2), f(y)[:, k].max(1)); return o, sr
def report(name, st, S):
    ch = PS.boots(st); print(f"\n{name}: step sd ratio members/balloons (90 % range ratio)")
    for q in S["ship"][1]: print(f"  {q:8s} n {S['ship'][1][q][2]:6d}  " + "  ".join(f"{k} {S[k][1][q][0]:.2f} ({S[k][1][q][1]:.2f})" for k in S))
    print(f"{name}: CRPS change vs shipped copula, %"); [print(f"  {q:13s} " + "  ".join(f"{k} {ch(S[k][0][q], S['ship'][0][q])}" for k in S if k != "ship")) for q in S["ship"][0]]
    sys.stdout.flush()
u = np.unique(d["st"]); half = np.isin(d["st"], rng.permutation(u)[:len(u) // 2]); LA = fitset(np.flatnonzero(half)); te = rng.permutation(np.flatnonzero(~half & np.isfinite(d["T"][:, -3])))[:6000]
top = {v: np.repeat(d[v][te, None, :3].astype(float), 50, 1) for v in VARS}; y = {v: d[v][te, 3:].astype(float) for v in VARS}
report(f"A: 2021, {len(te)} soundings to >= 30 km at {len(set(d['st'][te]))} unseen stations", d["st"][te], {k: measure(draw(d["lat"][te], d["lon"][te], d["time"][te], d["elev"][te], top, L, 5 + SEED), y) for k, L in LA.items()})
LB = fitset(np.arange(len(d["st"]))); print("class sizes / u 28-30 correlation by class, sd5:", [round(float((L @ L.T)[ik(28), ik(30)]), 2) for L in LB["sd5"][2]])
for nm in ("b5", "dev"):
    c, ix, ot, oe, _ = rows(nm); X = members(nm, "abc"[SEED], ix)
    for src, tp in (("oracle", {v: np.repeat(ot[v][:, None], 100, 1) for v in VARS}), ("chain", {v: X[v][:, :, IC] for v in VARS})):
        report(f"B: {nm} {src}", c.station.to_numpy(), {k: measure(draw(c.lat.to_numpy(), c.lon.to_numpy(), c.t.to_numpy(), c.elev_.to_numpy(), tp, L, 11 + SEED), oe) for k, L in LB.items()})
