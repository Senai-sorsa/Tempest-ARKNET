"""T2: the live corrector on an instrument that nobody used for fitting: lidar T at 44-48 N, 2019-23.
Written before the run. Corrector fitted on MLS + SABER rows of the northern winter half 2006-21, the judged winter always left out; applied to the lidar nights unchanged (kind = SABER).
Late data on a lidar night is 3-7 days old for '5 d' (the ERA5 cache is 5-daily) and 8-12 days for '10 d'.
PASS: >= 5 % better than the own-column corrector and than the net alone at 36-70 km, night interval below 0, on nights up to April 2021 (fit years); 2021/22 on is DEV, look only. KILL: < 2 %. Few winters (about 2 to 3 in the fit years): a pass here only supports T1, it cannot stand alone.
Usage: p7_lidar.py WP WPL"""
from p3_ceiling import *
from common import boot_ratio
WL = os.path.abspath(sys.argv[2])
def ll(cols):
    o = []
    for y in range(2019, 2024):
        with np.load(f"{WL}/f_{y}.npz") as z: o.append({k: z[k] for k in cols})
    return {k: np.concatenate([a[k] for a in o]) for k in cols}
SETS = {"own": [], "ERA5 5 d + clock": ["e10_5", "e1_5", "site_5", "clock"], "ERA5 10 d + clock": ["e10_10", "e1_10", "site_10", "clock"], "ERA5 at site 5 d": ["site_5"], "MLS last pass 10 d": ["mls_10"], "SABER last pass 10 d": ["sab_10"]}
L = ll(["eT", "own", "sea", "day", "year", "doy", "sdT"]); mo = L["day"].astype("datetime64[D]").astype("datetime64[M]").astype(int) % 12 + 1; lw = L["year"] + (mo >= 7); ld = L["day"] >= (np.datetime64("2021-07-01") - np.datetime64("1970-01-01")).astype(int)
def go(names, lam):
    G = load(names) if names else {}; H = ll(names) if names else {}; F = np.concatenate([M["own"], M["sea"]] + [G[k] for k in names], 1); E_ = np.concatenate([L["own"], L["sea"]] + [H[k] for k in names], 1)
    ok = np.isfinite(F).all(1) & np.isfinite(M["eT"]).all(1) & ~S & ~dev; P = np.full(L["eT"].shape, np.nan); s = P.copy(); g = np.isfinite(E_).all(1)
    for w in np.unique(lw):
        t = np.flatnonzero(ok & (win != w)); m, sd = F[t].mean(0, dtype=float), F[t].std(0, dtype=float) + 1e-6; f = np.c_[np.ones(len(t)), (F[t] - m) / sd]; I = np.eye(f.shape[1]); I[0, 0] = 0
        b = np.linalg.solve(f.T @ f + lam * len(t) * I, f.T @ M["eT"][t].astype(float)); z = abs(M["lat"][t]) < 58; i = g & (lw == w); P[i] = np.c_[np.ones(i.sum()), (E_[i] - m) / sd] @ b; s[i] = np.sqrt(((M["eT"][t] - f @ b)[z] ** 2).mean(0))
    return P, s
LAM = float(sys.argv[3]) if len(sys.argv) > 3 else .3
A = {k: go(v, LAM) for k, v in SETS.items()}; Y = L["eT"]; net = crps_g(Y, 0, L["sdT"])
for tag, q in (("fit years, winter left out", ~ld), ("DEV, look only", ld)):
    print(f"\n{tag}: nights {len(np.unique(L['day'][q]))} rows {q.sum()} winters {np.unique(lw[q])}; rms of the net by band " + " ".join("%.1f" % np.sqrt(np.nanmean(Y[q][:, K] ** 2)) for K in B))
    c0 = crps_g(Y, *A["own"])
    for k, (p, s) in A.items():
        c = crps_g(Y, p, s); i = q & np.isfinite(p).all(1); v = lambda K, r: 100 * (np.nanmean(np.where(np.isfinite(r), c, np.nan)[i][:, K]) / np.nanmean(np.where(np.isfinite(c), r, np.nan)[i][:, K]) - 1)
        x = lambda r: "%+.1f [%.1f, %.1f]" % boot_ratio(np.nanmean(c[i][:, Q], 1), np.nanmean(r[i][:, Q], 1), L["day"][i]); print(f"  {k:22s} n {i.sum():4d} | vs own " + " ".join(f"{v(K, c0):+6.1f}" for K in B) + " | 36-70 vs own", x(c0), "| vs net alone", x(net))
