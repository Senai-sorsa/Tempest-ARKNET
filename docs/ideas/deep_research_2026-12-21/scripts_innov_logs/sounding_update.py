"""Can the trained net take a sounding as extra input without retraining? Post-hoc update of saved bench members.
 Test 1: the station's own balloon L hours earlier. Test 2: the lowest 3 or 5 km of the same balloon, judged above it only.
Fit: b5 cases 2019-21, stations of the judged fold left out (4 folds). Judge: DEV 2022-23. Every time >= 2024 is masked first.
PASS RULES, written before the first run:
 T1 (lag 12 and 24 h, arm C): mean change over the 9 CRPS cells above 1 km <= -10 %, each <= -5 % with CI < 0, no cell of 12 worse,
    90 % range covers 0.86-0.94 in every cell. KILL if the mean is weaker than -3 %.
 T2 (0-5 km seen, arm N = gain from the net's own members, no balloon in the fit): crps 5-12 km <= -5 % in u, v and T with CI < 0,
    no cell above worse, and at least 70 % of the change of arm F (gain fitted on balloons).
Arms T1: A = the runtime chain's own memory exp(-L / 57 h), nothing fitted; B = one fitted correlation per height, variable, zone;
 C = ridge on all heights and variables of the old balloon; Ccl = C applied to station climatology members instead of the net.
Shortcut: the old balloon is measured against the net's mean at the NEW time (the product would run the net at both times), so the
 day-night step hurts lag 12 h near the ground. Run from the repo root with PYTHONPATH=. ."""
import sys, numpy as np, pandas as pd
sys.path[:0] = [".", "scripts/global"]
import earthgram_global as EG
B = "data/kit/rebuild/"; V = "uvT"; H = np.asarray(EG.heights(), float); NH = len(H)
BD = [("0-1", 0, 1000), ("1-5", 1000, 5000), ("5-12", 5000, 12000), ("12-18", 12000, 18001)]
J = {(v, b): k * NH + np.flatnonzero((H >= lo) & (H < hi)) for k, v in enumerate(V) for b, lo, hi in BD}
MISS = -32768

def bench(f, k):
    with np.load(B + f + ".npz") as z: return np.concatenate([z[v][k].astype(np.float32) for v in V], -1)

def soundings(c, lags):
    out = {L: np.full((len(c), 3 * NH), np.nan, np.float32) for L in lags}
    for s, g in c.groupby("station"):
        with np.load(f"data/igra_heights/{s}.npz") as d:
            t = d["time"]; ok = t < np.datetime64("2024-01-01"); t = t[ok]; X = np.concatenate([d[v][:, :NH][ok] for v in V], 1)
        for i, r in g.iterrows():
            for L in lags:
                q = np.datetime64(r.time_utc.replace(" ", "T"), "h") - np.timedelta64(L, "h"); j = np.searchsorted(t, q)
                if j < len(t) and t[j] == q: out[L][i] = np.where(X[j] == MISS, np.nan, X[j] / 10)
    return out

def crps(x, y):
    m = x.shape[1]; w = (2 * np.arange(1, m + 1) - m - 1)[None, :, None]
    return np.abs(x - y[:, None]).mean(1) - (np.sort(x, 1) * w).sum(1) / m ** 2

def ridge(X, Y, lam):
    """X, Y (n, d) standardised, NaN = unknown. -> K (dx, dy), r2 (dy,) out of 5 blocks of rows"""
    P = np.nan_to_num(X); ok = np.isfinite(Y); Q = np.where(ok, Y, 0)
    f = lambda k: np.linalg.solve(P[k].T @ P[k] + lam * k.sum() * np.eye(P.shape[1]), P[k].T @ Q[k])
    blk = np.arange(len(P)) * 5 // len(P); R = np.empty_like(Q)            # rows are sorted by station: blocks = stations
    for b in range(5): R[blk == b] = Q[blk == b] - P[blk == b] @ f(blk != b)
    r2 = 1 - (R ** 2 * ok).sum(0) / (Q ** 2).sum(0)
    return f(np.ones(len(P), bool)), r2

def best_ridge(X, Y):
    z = [(ridge(X, Y, l), l) for l in (.03, .1, .3, 1., 3.)]; (K, r2), l = max(z, key=lambda a: a[0][1].mean()); return K, np.clip(r2, 0, .98), l

def update(mu, sd, dev, pred, r2): return mu[:, None] + sd[:, None] * (pred[:, None] + np.sqrt(1 - r2) * dev)

def boot(a, b, st, n=2000):
    us, g = np.unique(st, return_inverse=True); R = np.random.default_rng(0).integers(0, len(us), (n, len(us)))
    m = np.isfinite(a) & np.isfinite(b); A, C = (np.bincount(g[m], q[m], len(us)) for q in (a, b))
    z = 100 * (A[R].sum(1) / C[R].sum(1) - 1); return 100 * (A.sum() / C.sum() - 1), *np.percentile(z, [2.5, 97.5])

def report(name, x, y, ref, st, cells):
    C = crps(x, y); lo, hi = np.percentile(x, [5, 95], 1); cv = np.where(np.isfinite(y), (y >= lo) & (y <= hi), np.nan); q, s = [], []
    for c in cells:
        j = J[c]; d = boot(np.nanmean(C[:, j], 1), np.nanmean(ref[:, j], 1), st); q.append(d[0]); s.append("%+.1f[%+.1f,%+.1f]%.2f" % (*d, np.nanmean(cv[:, j])))
    print(f"{name:5s} mean {np.mean(q):+.1f} | " + " ".join(s), flush=True); return dict(zip(cells, q))

def vario(x, y, k):
    """mean |x_i - x_j|^.5 misfit over height pairs of one variable, as a structure check"""
    i, j = np.triu_indices(NH, 1); i, j = i[::7] + k * NH, j[::7] + k * NH
    return np.nanmean((np.sqrt(np.abs(x[..., i] - x[..., j])).mean(1) - np.sqrt(np.abs(y[:, i] - y[:, j]))) ** 2, 1)

if __name__ == "__main__":
    import warnings; warnings.filterwarnings("ignore")
    lags = [12, 24, 48, 72, 120, 240]
    cf, cj = pd.read_csv(B + "b5_cases.csv"), pd.read_csv(B + "dev_cases.csv")
    kf, kj = (cf.year <= 2021).to_numpy(), cj.year.isin([2022, 2023]).to_numpy(); cf, cj = cf[kf].reset_index(drop=True), cj[kj].reset_index(drop=True)
    yf, yj = bench("b5_truth", kf), bench("dev_truth", kj); sf, sj = soundings(cf, lags), soundings(cj, lags)
    assert cf.station.is_monotonic_increasing or cf.station.groupby((cf.station != cf.station.shift()).cumsum()).first().is_unique
    st = cj.station.to_numpy(); us = np.unique(st); fold = {s: i % 4 for i, s in enumerate(np.random.default_rng(0).permutation(us))}
    Ff, Fj = cf.station.map(fold).to_numpy(), cj.station.map(fold).to_numpy()
    zn = lambda c: np.digitize(c.lat.abs(), [23.5, 60]); Zf, Zj = zn(cf), zn(cj); allc = list(J); up = [c for c in allc if c[1] in ("5-12", "12-18")]
    print("cells:", " ".join(f"{v}{b}" for v, b in allc), "| value = change %[CI]cover90")
    D = {}
    for nm, ff, fj in (("net", "b5_lr4nf4k_msw3a", "lr4nf4k_msw3a"), ("clim", "b5_clim", "dev_clim")):
        a, b = bench(ff, kf), bench(fj, kj)
        a, b = (np.where(np.isfinite(x), x, np.nanmean(x, 1)[:, None]) for x in (a, b))
        D[nm] = [(x.mean(1), x.std(1, ddof=1) + 1e-3, x) for x in (a, b)]
    (mf, df, xf), (mj, dj, xj) = D["net"]; ej = (xj - mj[:, None]) / dj[:, None]; ref = crps(xj, yj)
    print("no update"); report("prior", xj, yj, ref, st, allc)
    for L in lags:
        a = np.isfinite(sf[L]).mean(1) > .3; b = np.isfinite(sj[L]).mean(1) > .3; print(f"\nLAG {L} h: fit {a.sum()}, judged {b.sum()} cases"); r = ref[b]
        X = {}
        rho = np.exp(-L / 57); pr = lambda m, d: np.nan_to_num((sj[L] - m) / d)[b]
        X["A"] = update(mj[b], dj[b], ej[b], rho * pr(mj, dj), rho ** 2)
        for nm, arms in (("net", "BC"), ("clim", "C")):
            (m0, d0, _), (m1, d1, x1) = D[nm]; e1 = ((x1 - m1[:, None]) / d1[:, None])[b]
            if nm == "clim" and L not in (12, 24): continue
            Pf, Tf, Pj = (sf[L] - m0) / d0, (yf - m0) / d0, pr(m1, d1)
            Pf, Tf, Pj = np.clip(Pf, -6, 6), np.clip(Tf, -6, 6), np.clip(Pj, -6, 6)
            for arm in arms:
                P, R2 = np.zeros_like(Pj), np.zeros_like(Pj); ls = []
                for k in range(4):
                    i, o = a & (Ff != k), Fj[b] == k
                    if arm == "C": K, r2, l = best_ridge(Pf[i], Tf[i]); P[o] = Pj[o] @ K; R2[o] = r2; ls.append(l)
                    else:
                        for z in range(3):
                            u, w = i & (Zf == z), o & (Zj[b] == z); g = np.isfinite(Pf[u] * Tf[u])
                            c = np.where(g, Pf[u] * Tf[u], 0).sum(0) / np.where(g, Pf[u] ** 2, 0).sum(0)
                            r2 = 1 - np.where(g, (Tf[u] - c * Pf[u]) ** 2, 0).sum(0) / np.where(g, Tf[u] ** 2, 0).sum(0)
                            P[w] = Pj[w] * c; R2[w] = np.clip(r2, 0, .98)
                X[arm + ("cl" if nm == "clim" else "")] = update(m1[b], d1[b], e1, P, R2[:, None])
                if arm == "C": print("  ridge lambda", nm, ls)
        for n, x in X.items(): report(n, x, yj[b], r, st[b], allc)
        if L in (12, 24):
            print("  structure (variogram misfit) C vs prior:", " ".join("%s %+.1f[%+.1f,%+.1f]" % (v, *boot(vario(X["C"], yj[b], k), vario(xj[b], yj[b], k), st[b])) for k, v in enumerate(V)))
    rng = np.random.default_rng(1)
    for top in (3000, 5000):
        see = np.concatenate([k * NH + np.flatnonzero(H < top) for k in range(3)]); print(f"\nSAME BALLOON seen below {top} m, judged 5-18 km; {len(see)} numbers seen")
        Tf, Pj = np.clip((yf - mf) / df, -6, 6), np.clip(np.nan_to_num((yj - mj) / dj), -6, 6)[:, see]
        pick = rng.integers(0, 100, (len(xf), 4)); E = np.take_along_axis((xf - mf[:, None]) / df[:, None], pick[:, :, None], 1)
        X = {}
        for arm in "NF":
            P, R2, ls = np.zeros_like(mj), np.zeros_like(mj), []
            for k in range(4):
                i, o = Ff != k, Fj == k
                src = E[i].reshape(-1, 3 * NH) if arm == "N" else Tf[i]
                K, r2, l = best_ridge(src[:, see], src); P[o] = Pj[o] @ K; R2[o] = r2; ls.append(l)
            X[arm] = update(mj, dj, ej, P, R2[:, None]); print("  ridge lambda", arm, ls)
        q = {n: report(n, x, yj, ref, st, up) for n, x in X.items()}
        print("  share of F's change reached by N:", {f"{v}{b}": round(q["N"][v, b] / q["F"][v, b], 2) for v, b in up})
        d = (np.nan_to_num((yj - mj) / dj)[:, None, see] - ej[:, :, see]) / .3; ll = -.5 * (d ** 2).sum(-1); w = np.exp(ll - ll.max(1, keepdims=True)); w /= w.sum(1, keepdims=True)
        print("  effective members if the 100 draws were only re-weighted: median %.2f" % np.median(1 / (w ** 2).sum(1)))
