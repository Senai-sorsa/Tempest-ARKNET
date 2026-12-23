"""All balloons near a place, older than L hours, combined: does it work at a place WITHOUT a station? The bench station's own balloons are left out ("new place"); "with own" adds them.
Step 1: simple kriging of the standardised anomalies per cell, correlation c0 exp(-d/D) exp(-lag/tau), up to 8 nearest per lag within 2000 km; D, tau, c0 chosen on 2019-21.
Step 2: ridge K from the kriged profile to z = (truth - m)/s (judged station's fold left out); residual size grows with the kriging variance, r^2 = a + b * var per height (fit on 2019-21).
RULE set before the run, "new place", DEV 2022-23: lags 12+24 h: mean of 9 cells above 1 km <= -20 %; lags 24+48 h: <= -12 %; in both no cell of 12 worse (CI > 0) and cover90 0.86-0.94.
Loads the station records and helpers of neighbour_balloon.py (everything above its results part)."""
src = open("docs/ideas/deep_research_2026-12-21/scripts_main/neighbour_balloon.py", encoding="utf-8").read().split('print("cells"')[0]; exec(src)
CN = list(CL); tr = ~isj
def gather(lags, own):
    N = 8 * len(lags); val = np.zeros((len(C), N, 3 * NH), np.float32); ok = np.zeros((len(C), N, 12), bool); pos = np.zeros((len(C), N, 3)); near_ = np.full(len(C), np.nan)
    for n in range(len(C)):
        o = Q[np.argsort(D[n, Q])]; o = o[D[n, o] < 2000]; o = [q for q in o if own or not (ig[q] == cs[n] or D[n, q] < 20)]
        for il, L in enumerate(lags):
            g = 0
            for q in o:
                t, v = A[q]; j = np.searchsorted(t, KEY[L][n])
                if j < len(t) and t[j] == KEY[L][n]:
                    i = 8 * il + g; pos[n, i] = la[q], lo[q], L; f = np.isfinite(v[j]); val[n, i] = np.nan_to_num(v[j]); ok[n, i] = [f[c].mean() > .5 for c in CL.values()]
                    if np.isnan(near_[n]) or D[n, q] < near_[n]: near_[n] = D[n, q]
                    g += 1
                    if g == 8: break
    return val, ok, pos, near_
def krige(ok, pos, k, Dl, tau, c0, L0):
    d = dist(pos[:, :, None, 0], pos[:, :, None, 1], pos[:, None, :, 0], pos[:, None, :, 1]); S = c0 * np.exp(-d / Dl - np.abs(pos[:, :, None, 2] - pos[:, None, :, 2]) / tau); i = np.arange(S.shape[1]); S[:, i, i] = 1.
    a = ok[:, :, k]; S = S * a[:, :, None] * a[:, None]; S[:, i, i] = 1.; s0 = c0 * np.exp(-dist(pos[:, :, 0], pos[:, :, 1], cla[:, None], clo[:, None]) / Dl - pos[:, :, 2] / tau) * a
    w = np.linalg.solve(S, s0[..., None])[..., 0]; return w, 1 - (w * s0).sum(1)
def go(lab, lags, own):
    val, ok, pos, nr = gather(lags, own); Z = np.zeros((len(C), 3 * NH)); V = np.zeros_like(Z); par = {}
    for k, (c, ix) in enumerate(CL.items()):
        y = np.nan_to_num(T[:, ix]); best = None
        for Dl in (500, 800, 1200, 1800):
            for tau in (40, 80, 160):
                for c0 in (.8, .95):
                    w, v = krige(ok, pos, k, Dl, tau, c0, lags[0]); p = np.einsum("ni,nih->nh", w, val[:, :, ix]); e = ((y - p)[tr] ** 2).mean()
                    if best is None or e < best[0]: best = (e, p, v, (Dl, tau, c0))
        Z[:, ix] = best[1]; V[:, ix] = best[2][:, None]; par[c] = best[3]
    has_ = ok.any((1, 2)); j = isj & has_; jj = np.flatnonzero(j); new = np.full(X[j].shape, np.nan, np.float32); o_ = np.isfinite(T); y = np.nan_to_num(T)
    for f in range(4):
        i = tr & has_ & (fold != f); K, r0, l = fit(np.where(o_ | True, Z, Z), i); bk = np.unique(cs[i], return_inverse=True)[1] % 5; e = np.empty((i.sum(), 3 * NH)); G = Z[i]
        for b in range(5): h = bk != b; e[~h] = y[i][~h] - G[~h] @ np.linalg.solve(G[h].T @ G[h] + l * h.sum() * np.eye(G.shape[1]), G[h].T @ y[i][h])
        e2 = np.where(o_[i], e ** 2, np.nan); vv = np.where(o_[i], V[i], np.nan); mv, me = np.nanmean(vv, 0), np.nanmean(e2, 0); b1 = np.clip(np.nanmean((vv - mv) * (e2 - me), 0) / (np.nanvar(vv, 0) + 1e-9), 0, 1.5); w = fold[jj] == f; n = jj[w]
        rs = np.sqrt(np.clip(me + b1 * (V[n] - mv), .02, 1.5)); new[w] = m[n][:, None] + s[n][:, None] * ((Z[n] @ K)[:, None] + rs[:, None] * E[n])
    c, yy = crps(new, Y[j]), Y[j]; a, b = np.percentile(new, [5, 95], 1); cv = np.where(np.isfinite(yy), (yy >= a) & (yy <= b), np.nan); rr = np.where(np.isfinite(c), ref[j], np.nan)
    print(f"\n{lab}: DEV {j.sum()} cases, {len(np.unique(cs[j]))} stations, nearest balloon median {np.nanmedian(nr[j]):.0f} km; D/tau/c0 " + " ".join(f"{k}:{v[0]}/{v[1]}/{v[2]}" for k, v in par.items()))
    for lb, q in {"all": np.ones(len(jj), bool), "2022": C.year.to_numpy()[jj] == 2022, "2023": C.year.to_numpy()[jj] == 2023, "nearest < 400 km": nr[jj] < 400, "400-800 km": (nr[jj] >= 400) & (nr[jj] < 800), "> 800 km": nr[jj] >= 800, "|lat| < 25": abs(cla[jj]) < 25, "lat < -25": cla[jj] < -25}.items():
        if q.sum() < 40: print(f"  {lb}: {q.sum()} cases, skipped"); continue
        R_ = {}; t = []
        for k, ix in CL.items(): z = boot(np.nanmean(c[q][:, ix], 1), np.nanmean(rr[q][:, ix], 1), cs[jj][q]); R_[k] = z[0]; t.append("%+.1f[%+.1f,%+.1f]%.2f" % (*z, np.nanmean(cv[q][:, ix])))
        print(f"  {lb:17s} n {q.sum():4d} mean9 {np.mean([R_[k] for k in UP]):+.1f} | " + " ".join(t), flush=True)
print("cells", " ".join(CL), "| change % [CI] cover90")
exec("W = 2 * np.arange(1, X.shape[1] + 1) - X.shape[1] - 1\n" + "def crps" + open("docs/ideas/deep_research_2026-12-21/scripts_main/neighbour_balloon.py", encoding="utf-8").read().split("def crps")[1].split('print("cells"')[0])
for own in (False, True):
    for lags in ((0,), (12, 24), (24, 48)):
        if own and lags == (0,): continue
        go(("with own" if own else "new place") + f", balloons {'+'.join(map(str, lags))} h old", lags, own)
print(round(time.time() - t0), "s")
