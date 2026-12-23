"""Is the net's year / daily-driver signal over-learned, and does partial pooling (hierarchical shrink) of that signal pay at ANY place, without station data?
SELF = the net's own samples for the same place in other years (over 45 days apart, day of year within 20, launch hour within 3 h), from 2019-23 cases: a stand-in for 'the same query with the drivers drawn from other years'.
No truth enters SELF. d = member mean - SELF mean. (1) Slope of (truth - SELF mean) on d: 1 = the driver signal is right, < 1 = noise learned as signal. d also holds season differences inside +-20 days.
(2) Score: LIN = 30 % of members replaced by SELF draws; SHR = members moved by -0.3 d (mean shrink only). CLIM30 = 30 % replaced by the station's own balloon climatology (known places only, reference).
Fair CRPS in every case. Cases need >= 3 SELF cases. RULE set first: worth building if LIN or SHR gives >= 0.7 % in >= 2 cells with CI < 0 on a, b and c, and no cell loses > 0.3 % with CI > 0. Weight 0.3 fixed, not tuned.
DEV 2022-23 diagnostic; raw msw3 files (no later post steps)."""
from headroom import *
from eb_station_scale import fair
CL = load("dev_cases.csv", "dev_truth.npz", "dev_clim.npz", 2023)[2]; rg = np.random.default_rng(5)
for r_ in "abc":
    cf, yf, xf = load("b5_cases.csv", "b5_truth.npz", f"b5_lr4nf4k_msw3{r_}.npz", 2021); cd, Y, X = load("dev_cases.csv", "dev_truth.npz", f"lr4nf4k_msw3{r_}.npz", 2023)
    c = pd.concat([cf, cd], ignore_index=True); M = meta(c); hr = pd.to_datetime(c.time_utc).dt.hour.to_numpy(); n0 = len(cf); idx = np.arange(n0, len(c))
    dy = np.abs(M["y"][:, None] - M["y"][None]); dy = np.minimum(dy, 365 - dy); dh = np.abs(hr[:, None] - hr[None]); dh = np.minimum(dh, 24 - dh)
    K = (M["st"][:, None] == M["st"][None]) & (np.abs(M["d"][:, None] - M["d"][None]) > 45) & (dy <= 20) & (dh <= 3); ns = K.sum(1); use = ns[idx] >= 3; ii = np.flatnonzero(use); sd = cd.station.to_numpy()[ii]
    if r_ == "a": print("DEV cases with >= 3 SELF cases", use.sum(), "of", len(idx), "median SELF cases", np.median(ns[idx][use]))
    rep = np.arange(0, 30)
    for v in RE.V:
        A = np.concatenate([xf[v], X[v]]); me = A.mean(1); Kn = K / np.maximum(ns, 1)[:, None]; sm = Kn @ me; yy = np.concatenate([yf[v], Y[v]]); x, y = X[v][ii], Y[v][ii]; z = x.copy()
        for q, i in enumerate(ii): z[q, rep] = A[rg.choice(np.flatnonzero(K[idx[i]]), 30), rg.integers(0, 100, 30)]
        cl = x.copy(); cl[:, rep] = CL[v][ii][:, rep]; cl[~np.isfinite(cl)] = x[~np.isfinite(cl)]; d = me - sm; sh = x - .3 * d[idx[ii]][:, None]
        for bn, j in BD.items():
            sl = []
            for w in (np.flatnonzero(ns[:n0] >= 3), idx[ii]):
                a, b = d[w][:, j], (yy - sm)[w][:, j]; ok = np.isfinite(b); a = np.where(ok, a, 0); b = np.where(ok, b, 0); us, g = np.unique(M["st"][w], return_inverse=True); p, q = np.bincount(g, (a * b).sum(1)), np.bincount(g, (a * a).sum(1))
                B_ = np.random.default_rng(2).integers(0, len(us), (1000, len(us))); sl.append("%.2f [%.2f,%.2f]" % (p.sum() / q.sum(), *np.percentile(p[B_].sum(1) / q[B_].sum(1), [2.5, 97.5])))
            r2 = 100 * np.nansum(d[idx[ii]][:, j] ** 2) / np.nansum((yy - sm)[idx[ii]][:, j] ** 2); F0 = np.nanmean(fair(x[..., j], y[:, j]), 1); k = 100 / np.nanmean(F0)
            o = ["%+.2f [%+.2f,%+.2f]" % tuple(k * t for t in EG.boot(np.nanmean(fair(q[..., j], y[:, j]), 1) - F0, sd, np.random.default_rng(3))) for q in (z, sh, cl)]
            print(f"{r_} {v} {bn:9s} slope b5 {sl[0]} DEV {sl[1]} var(d)/var(y) {r2:4.1f} % | LIN {o[0]:22s} SHR {o[1]:22s} CLIM30 {o[2]}", flush=True)
