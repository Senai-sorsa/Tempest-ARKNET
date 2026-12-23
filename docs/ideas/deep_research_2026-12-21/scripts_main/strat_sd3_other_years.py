"""Own check of the three-matrix noise in strat_v2_fit2021 (upper_air.md idea 1) on years that played no part in finding it: 2015 and 2019. The matrices are the saved 2021 ones
(scripts_upper_air/copula_sd3.npz); only the draw changes. The nets trained on these years, so means and spreads are in-sample; the choice of noise matrix is not.
RULE set first: CONFIRMED if in both years the step CRPS (2 km steps) is better with CI < 0 for u, v, T at 24-30 and 30-34 km, the step sd ratio at 30-34 km moves closer to 1, and per-height CRPS stays within +-0.3 %.
Rows come from strat_rows.npz, read one height at a time; every other year is dropped at once and never scored. Usage (repo root): python strat_sd3_other_years.py"""
import sys, zipfile, numpy as np
sys.path[:0] = [".", "scripts/global"]
import strat_ext as SE
from tempest.output.strat_ext import EXT_M, VARS, StratExt, features
F = "data/train/strat_rows.npz"; z = np.load(F); d = {k: z[k] for k in ("time", "st", "station", "lat", "lon", "elev")}; Hh = z["heights"]
yr = d["time"].astype("datetime64[Y]").astype(int) + 1970; keep = ~SE.test_station_mask(d)[d["st"]]; rng = np.random.default_rng(11)
need = np.sort(np.concatenate([rng.choice(np.flatnonzero(keep & (yr == y)), 60000, replace=False) for y in (2015, 2019)])); assert set(yr[need]) == {2015, 2019}
cols = [int(np.flatnonzero(Hh == h)[0]) for h in (*SE.COND, *EXT_M)]; X = {}
for v in VARS:
    with zipfile.ZipFile(F).open(v + ".npy") as f:
        np.lib.format.read_magic(f); sh, fo, dt = np.lib.format.read_array_header_1_0(f); assert fo and dt.itemsize == 2; a = np.empty((len(need), len(cols)))
        for j in range(max(cols) + 1):
            b = f.read(2 * sh[0])
            if j in cols: b = np.frombuffer(b, dt)[need]; a[:, cols.index(j)] = np.where(b == SE.MISSING, np.nan, b / 10)
    X[v] = a
E = len(EXT_M); i32 = int(np.flatnonzero(EXT_M == 32000)[0]); ok = np.all([np.isfinite(X[v][:, :3]).all(1) & np.isfinite(X[v][:, 3 + i32]) for v in VARS], 0)
ext = StratExt("models/global/strat_v2_fit2021"); tab = SE.qbo_table(); cp = np.load("docs/ideas/deep_research_2026-12-21/scripts_upper_air/copula_sd3.npz"); KL = (EXT_M >= 24000) & (EXT_M <= 32000); M = 40
def crps(x, y): s = np.sort(x, 1); w = 2 * np.arange(1, M + 1) - M - 1; return np.abs(x - y[:, None]).mean(1) - np.einsum("m,nm...->n...", w, s) / M ** 2
at = lambda q: int(np.flatnonzero(EXT_M == q)[0]); ST = {"24-30": (24000, 26000, 28000), "30-34": (30000, 32000)}; good = []
for y in (2015, 2019):
    p = np.flatnonzero(ok & (yr[need] == y)); p = p[rng.permutation(len(p))[:5000]]; r = need[p]; top = {v: X[v][p, :3] for v in VARS}
    mu, sd = ext.predict(features(d["lat"][r], d["lon"][r], d["time"][r], d["elev"][r], top, SE.qbo_at(tab, d["time"][r])))
    g = np.digitize(np.log(sd.reshape(len(p), 3, E)[:, :, KL]).mean((1, 2)), cp["edges"]); e = rng.standard_normal((len(p), M, mu.shape[1]))
    arms = {"ship": e @ ext.L.T, "sd3": np.einsum("nmk,njk->nmj", e, cp["chol"][g])}
    st = d["st"][r]; us, gi = np.unique(st, return_inverse=True); R = np.random.default_rng(0).integers(0, len(us), (1000, len(us)))
    def ch(a, b): m = np.isfinite(a) & np.isfinite(b); A, C = (np.bincount(gi[m], q[m], len(us)) for q in (a, b)); q = 100 * (A[R].sum(1) / C[R].sum(1) - 1); return 100 * (A.sum() / C.sum() - 1), *np.percentile(q, [2.5, 97.5])
    print(y, "soundings to 32 km", len(p), "stations", len(us), "class shares", np.bincount(g, minlength=3) / len(g))
    for k, v in enumerate(VARS):
        T = X[v][p, 3:]; P = {n: X[v][p, 2][:, None, None] + mu[:, None, k * E:(k + 1) * E] + sd[:, None, k * E:(k + 1) * E] * a[:, :, k * E:(k + 1) * E] for n, a in arms.items()}
        c = ch(*(np.nanmean(crps(P[n], T), 1) for n in ("sd3", "ship"))); good.append(abs(c[0]) < .3); print(f"  {v} per-height CRPS {c[0]:+.2f} [{c[1]:+.2f},{c[2]:+.2f}] %")
        for n, lo in ST.items():
            s = lambda q: np.stack([q[..., at(h + 2000)] - q[..., at(h)] for h in lo], -1); t = s(T); S = {a: s(q) for a, q in P.items()}
            c = ch(*(np.nanmean(crps(S[a], t), 1) for a in ("sd3", "ship"))); w = np.isfinite(t); rt = {a: q.transpose(0, 2, 1)[w].std() / t[w].std() for a, q in S.items()}
            good.append(c[2] < 0 and (n != "30-34" or abs(rt["sd3"] - 1) < abs(rt["ship"] - 1))); print(f"  {v} steps {n} km CRPS {c[0]:+.2f} [{c[1]:+.2f},{c[2]:+.2f}] %, step sd ratio {rt['ship']:.2f} -> {rt['sd3']:.2f}", "" if good[-1] else "  <-- misses the rule")
print("=> CONFIRMED" if all(good) else "=> NOT CONFIRMED in full")
