"""S1. Optimal recovery between the forecast's pressure levels. The forecast and its ERA5 truth hold 13 pressure levels (none between 150-100 and 100-50 hPa) joined by straight lines,
so a sharp tropopause between two levels is cut off. Balloons see it. Can the 13-level profile itself say what was cut off (Micchelli-Rivlin / kriging: best linear map from the data to the value)?
Fit, 2021 only, no forecast used: balloon - ERA5 at height h = a_h + B_h x (standardised ERA5 profile of the same variable), ridge, one map for all leads; ridge size from odd/even valid times.
Applied in 2022 to the SERVED mean profile. Truth = 2022 balloons. Arms (CRPS, sd = net sd with rep_sd for all):
  0 served incl. rep_bias; G dull: zone x height x lead shift from 2021 balloons; K = ridge map, then the same dull shift refitted on the 2021 residuals of K;
  P placebo = as K, map fitted with the profiles of another random sounding of the same zone.
Kill rule (before the run): alive only if K vs G <= -2 % with interval below 0 in some variable x band for at least two lead groups, and P vs G is not below -.5 % there."""
from bal import *
t = np.load("models/global/modeF_v2_full/tables.npz")
def zone(la): return np.digitize(np.abs(la), [23.5, 60])
for var in ("T", "u", "v", "RH"):
    A, B = loadv(2021, var), loadv(2022, var); la = A["lat"]; Z = zone(la); oa, ob = balloons(A, 2021, var), balloons(B, 2022, var)
    bi, rs = t["rep_bias"][VAR[var]].astype(np.float32), t["rep_sd"][VAR[var]].astype(np.float32)
    ok = np.isfinite(A["obs"]).all(-1); mu, s = A["obs"][ok].mean(0), A["obs"][ok].std(0) + 1e-6
    st = lambda x: np.nan_to_num((x - mu) / s)
    I = np.isfinite(oa).any(-1) & ok; ii, pp = np.nonzero(I); X = st(A["obs"][I]); Y = oa[I] - A["obs"][I]; zz = Z[pp]
    rng = np.random.default_rng(0); perm = np.arange(len(X))
    for q in range(3): w = np.flatnonzero(zz == q); perm[w] = rng.permutation(w)
    def fit(X, Y, lam):
        W = np.zeros((45, 44))
        for h in range(44):
            m = np.isfinite(Y[:, h]); 
            if m.sum() < 100: continue
            x = np.c_[X[m], np.ones(m.sum())]; W[:, h] = np.linalg.solve(x.T @ x + np.diag([lam] * 44 + [1e-6]), x.T @ Y[m, h])
        return W
    def cv(X, lam):
        e = []
        for k in (0, 1):
            tr = ii % 2 == k; e.append((Y[~tr] - np.c_[X[~tr], np.ones((~tr).sum())] @ fit(X[tr], Y[tr], lam)) ** 2)
        return np.nanmean(np.concatenate(e) / np.nanvar(Y, 0))
    print(f"== {var} soundings {len(X)} / {(np.isfinite(ob).any(-1)).sum()}")
    M = {}
    for nm, x in (("K", X), ("P", X[perm])):
        c = {l: cv(x, l) for l in (3, 30, 300, 3000, 3e4)}; l = min(c, key=c.get); M[nm] = fit(x, Y, l)
        print(nm, "cv share of balloon-ERA5 variance left", {k: round(float(v), 3) for k, v in c.items()}, "used", l)
    J = np.isfinite(ob).any(-1) & np.isfinite(B["obs"]).all(-1); XB = np.c_[st(B["obs"][J]), np.ones(J.sum())]; YB = ob[J] - B["obs"][J]
    r2 = 1 - np.nanvar(YB - XB @ M["K"], 0) / np.nanvar(YB, 0)
    print("2022, perfect forecast: share of balloon-ERA5 variance explained, by height:", " ".join(f"{h/1000:g}:{v:.2f}" for h, v in zip(H, r2) if h in (10, 500, 1000, 2000, 3000, 5000, 7000, 9000) or h >= 10000))
    for ln, ls in LEADS.items():
        cr = {k: [] for k in "0GKP"}
        for l in ls:
            sw = np.sqrt(B["sd"][:, l] ** 2 + rs ** 2); fa, fb = A["r"][:, l] + A["obs"], B["r"][:, l] + B["obs"]
            cr["0"].append(crps(fb + bi - ob, sw))
            for k in "GKP":
                a, b = fa, fb
                if k != "G": a, b = (f + (st(f) @ M[k][:44] + M[k][44]).astype(np.float32) for f in (fa, fb))
                ra, rb = a - oa, b - ob
                for q in range(3): rb[:, Z == q] -= np.nan_to_num(np.nanmean(ra[:, Z == q], (0, 1)))
                cr[k].append(crps(rb, sw))
        cr = {k: np.stack(v, 1).astype(np.float32) for k, v in cr.items()}
        for zn, m in {"all": Z >= 0, "trop": Z == 0, "mid": Z == 1, "polar": Z == 2}.items():
            print(f"{ln:5s} {zn:5s} " + " | ".join(f"{c} {np.nanmean(cr['0'][:, :, m][..., j]):.2f} " + " ".join(f"{k} {g(boot(cr[k][:, :, m][..., j], cr[d][:, :, m][..., j]))}" for k, d in (("G", "0"), ("K", "G"), ("P", "G"))) for c, j in CV[var].items()))
