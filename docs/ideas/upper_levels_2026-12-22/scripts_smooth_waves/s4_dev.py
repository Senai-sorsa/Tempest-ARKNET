"""S4 cost on smooth references, the satellite-only wave repaired, the turning of the wind. usage: s4_dev.py <gs dir> <sw dir>
(1) sheet2 = one repair of 'sheet' (s3b: right shear, but level range too wide, because the SABER fit took long features that the five-number spread already holds):
    SABER variance per level = smooth + wave (AR shape: size, growth, length) + SABER noise; only the wave is used. Fit 2016-21, no rocket number.
    RULE: PASS (a) 2 and 4 km CRPS below G7 6km for u and v, CI < 0; (b) level CI upper < +.5 %; (c) cov90 .87-.93 all bands.
(2) turning: cross term between u and v, share c of the wave part in quarter-phase, sign by hemisphere, one number fitted on rockets 1969-78 half the
    stations by log score of whole (u, v) columns 36-60 km. RULE: KEEP if the log score per sounding rises, CI > 0, at the unseen stations 1979-88.
    Log scores of the other generators with the same rows are given against G7 6km (positive = better).
(3) cost, DEV 2022-23 looked at once, nothing chosen: CRPS against MERRA-2 and balance wind, members WITHOUT rocket noise, against five6.
    G7 cost there was u +1.3 / +2.1 %, v +2.4 / +5.6 % (MERRA-2 / balance). RULE: AR is cheaper than G7 if its cost is lower for all four."""
from s3b_repair import *
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts_upper_34_80")); import common as cm
z_ = np.load(os.path.join(SW, "par3b.npz")); PAR = {(a.split("|")[0], int(a.split("|")[1]), a.split("|")[2]): z_[a] for a in z_.files if "|" in a}; W_sheet = z_["W_sheet"]
# (1)
rg = np.random.default_rng(3); acc = {j: [] for j in (1, 2, 3)}; TM, X0 = [], []
for y in range(2016, 2022):
    d = cm.load("saber", y, y); a = np.flatnonzero((np.abs(d["lat"]) >= 15) & (np.abs(d["lat"]) < 70)); a = np.sort(rg.choice(a, min(len(a), 6000), False)); d = {k_: v[a] for k_, v in d.items()}; m_ = cm.predict(d)[1][:, 0]; x = d["y"] - m_; TM.append(m_); X0.append(x)
    for j in acc: acc[j].append(x[:, 2 * j:] - 2 * x[:, j:-j] + x[:, :-2 * j])
rob = lambda x: (1.4826 * np.nanmedian(np.abs(x - np.nanmedian(x, 0)), 0)) ** 2
TM = np.concatenate(TM).mean(0); S2 = {j: rob(np.concatenate(v)) for j, v in acc.items()}; TOT = rob(np.concatenate(X0)); nT = np.interp(zk, [36, 60, 80], [1., 1., 2.]); gT = np.gradient(TM, zk * 1e3); N = np.sqrt(9.81 / TM * (gT + .0098)); RT = shape(*RS[1][:2])
def loss(p):
    W = W_ar(p); sm = np.sqrt(np.maximum(TOT - np.diag(W) - nT ** 2, 1e-2)); Q = W + np.diag(nT ** 2) + sm[:, None] * sm[None] * RT; o = ((np.maximum(np.diag(W) + nT ** 2 - TOT, 0) / TOT)[:KM] ** 2).mean() * 100
    for j in S2:
        c = np.arange(j, 21 - j); q = Q[c, c] * 4 + Q[c - j, c - j] + Q[c + j, c + j] - 4 * Q[c, c - j] - 4 * Q[c, c + j] + 2 * Q[c - j, c + j]; o += (np.log(q / S2[j])[c < KM] ** 2).mean()
    return o
pT = minimize(loss, [1., .5, 1.], method="Nelder-Mead", options=dict(maxiter=400, initial_simplex=simplex([1., .5, 1.], [.4, .4, .5]))).x; W_T2 = W_ar(pT); fac = 9.81 / N / TM * np.sqrt(5 / 6); W_s2 = W_T2 * fac[:, None] * fac[None]
print("SABER minus model sd K at 40 50 60 70 km", " ".join("%.1f" % TOT[j] ** .5 for j in (2, 7, 12, 17)), "| wave part", " ".join("%.1f" % W_T2[j, j] ** .5 for j in (2, 7, 12, 17)), "length km %.1f loss %.3f" % (np.exp(pT[2]), loss(pT)), "| wind wave", " ".join("%.1f" % W_s2[j, j] ** .5 for j in (2, 7, 12, 17)), "m/s")
np.savez(os.path.join(SW, "sheet2.npz"), W_T2=W_T2, W_s2=W_s2, pT=pT, N=N, TM=TM)
Q4 = [(40, 46), (48, 56), (58, 66), (68, 70)]
def var(nm, i, hn, s, l, obs=True):
    R = shape(*RS[i][:2]); Z0 = R * 0; W = W_s2 if nm == "sheet2" else W_sheet if nm == "sheet" else Z0 if nm in ("five6", "five") else PAR[nm, i, hn] if nm == "matrix" else FUN[nm if nm != "G7 level" else "G7 6km"](PAR[nm, i, hn])
    if nm == "G7 6km": return dvar(np.sqrt(s ** 2 + np.diag(W)), R6, Z0, l, obs)
    return dvar(s, R6 if nm in ("five6", "G7 level") else R, W, l, obs)
for zn, g in (("|lat|>=15", ~old & (al >= 15)), ("|lat|<15", ~old & (al < 15))):
    for i, c in ((1, "u"), (2, "v")):
        O = {}
        for nm in ("G7 6km", "AR", "sheet2"):
            C = {l: np.full((g.sum(), 21 - l), np.nan) for l in LAG}; cv = np.full((g.sum(), 21), np.nan)
            for hn, a in (("B", half[g]), ("A", ~half[g])):
                for l in LAG: x = df(E[i][g][a], l); s = np.sqrt(var(nm, i, hn, S5r[i][g][a], l)); C[l][a] = crps(x, s); cv[a] = np.where(np.isfinite(x), np.abs(np.nan_to_num(x)) < 1.645 * s, np.nan) if l == 0 else cv[a]
            O[nm] = {l: np.nanmean(C[l][:, :KM - l], 1) for l in LAG}; O[nm]["c"] = " ".join("%.2f" % np.nanmean(cv[:, bi(*b)]) for b in Q4)
        for nm in ("AR", "sheet2"): print(c, zn, "%-7s" % nm, "against G7 6km: value, 2, 4, 8 km", " ".join("%6.2f [%5.2f,%5.2f]" % boot_ratio(O[nm][l], O["G7 6km"][l], clu[g]) for l in LAG), "| cov90", O[nm]["c"])
# (2)
K = 13; full = np.isfinite(E[1][:, :K]).all(1) & np.isfinite(E[2][:, :K]).all(1); sg = np.sign(r["lat"])
def Rcs(L): F = dm / (1 + (mm * L * 1e3) ** 2); F = F / F.sum(); d = (zk[:, None] - zk[None])[..., None] * 1e3 * mm; return (np.cos(d) @ F)[:K, :K], (np.sin(d) @ F)[:K, :K]
def cov(nm, ix, hn, c=0.):
    V = np.zeros((len(ix), 2 * K, 2 * K))
    for q, i in enumerate((1, 2)):
        s = S5r[i][ix][:, :K]; R = (R6 if nm in ("five6", "G7 6km", "G7 level") else shape(*RS[i][:2]))[:K, :K]; W = np.zeros((K, K))
        if nm in ("AR", "turn"):
            p = PAR["AR", i, hn]; t = np.exp(p[0] + p[1] * h)[:K]; W = t[:, None] * t[None] * (Rcs(np.exp(p[2]))[0] if nm == "turn" else np.exp(-DZ[:K, :K] / np.exp(p[2])))
        elif nm == "sheet2": W = W_s2[:K, :K]
        elif nm == "matrix": W = PAR[nm, i, hn][:K, :K]
        elif nm == "GWs": W = W_gs(PAR[nm, i, hn])[:K, :K]
        elif nm.startswith("G7"): W = W_wh(PAR["G7 6km", i, hn])[:K, :K]
        if nm == "G7 6km": s = np.sqrt(s ** 2 + np.diag(W)); W = W * 0
        V[:, q * K:(q + 1) * K, q * K:(q + 1) * K] = s[:, :, None] * s[:, None] * R + W + np.diag(NOISE[:K] ** 2)
    if nm == "turn" and c:
        t = [np.exp(PAR["AR", i, hn][0] + PAR["AR", i, hn][1] * h)[:K] for i in (1, 2)]; L = np.exp((PAR["AR", 1, hn][2] + PAR["AR", 2, hn][2]) / 2); X = c * t[0][:, None] * t[1][None] * Rcs(L)[1] * .9; V[:, :K, K:] = sg[ix][:, None, None] * X; V[:, K:, :K] = V[:, :K, K:].transpose(0, 2, 1)
    return V
def logs(nm, ix, hn, c=0.):
    V = cov(nm, ix, hn, c); y = np.concatenate([E[1][ix][:, :K], E[2][ix][:, :K]], 1); C = np.linalg.cholesky(V); q = np.linalg.solve(C, y[..., None])[..., 0]; return -.5 * (q ** 2).sum(1) - np.log(np.einsum("nii->ni", C)).sum(1)
te = np.flatnonzero(~old & full & (al >= 15)); LS = {nm: np.zeros(len(te)) for nm in ("five6", "G7 6km", "G7 level", "AR", "GWs", "sheet2", "matrix", "turn0", "turn")}
for hn, a in (("B", half), ("A", ~half)):
    tr = np.flatnonzero((half if hn == "A" else ~half) & old & full & (al >= 15)); tr = tr[::max(1, len(tr) // 1500)]; gr = np.arange(-.8, .81, .1); v = []
    for c in gr:
        try: v.append(logs("turn", tr, hn, c).mean())
        except np.linalg.LinAlgError: v.append(-1e9)
    cb = gr[int(np.argmax(v))]; print("turning share, fit half", hn, "n", len(tr), "best c %.1f" % cb, "log score gain on the fit rows %.2f" % (max(v) - v[8])); q = np.flatnonzero(a[te])
    for nm in LS: LS[nm][q] = logs("turn" if nm.startswith("turn") else nm, te[q], hn, cb if nm == "turn" else 0.)
def bm(x, g, nb=1000):
    u, k = np.unique(g, return_inverse=True); a, b = np.bincount(k, x), np.bincount(k); w = np.random.default_rng(0).multinomial(len(u), np.full(len(u), 1 / len(u)), nb); return (x.mean(), *np.percentile((w @ a) / (w @ b), [2.5, 97.5]))
print("log score per (u, v) column 36-60 km, 26 values, 1979-88 unseen stations |lat|>=15, n", len(te), "| gain on G7 6km [95 %], median gain")
for nm in LS: print("  %-8s %7.2f [%6.2f,%6.2f] median %6.2f" % (nm, *bm(LS[nm] - LS["G7 6km"], clu[te]), np.median(LS[nm] - LS["G7 6km"])))
print("  turn against turn0 %.2f [%.2f, %.2f]" % bm(LS["turn"] - LS["turn0"], clu[te]))
# (3)
for i, c in ((1, "u"), (2, "v")):
    for tn, Y in (("MERRA-2", e["Y"][:, i - 1]), ("balance", e["yb"][:, i - 1])):
        x = Y - mean(e, i); C = {}
        for nm in ("five6", "five", "G7 6km", "AR", "sheet2"): C[nm] = {l: np.mean([np.nanmean(crps(df(x, l), np.sqrt(var(nm, i, hn, S5e[i], l, False)))[:, :KM - l], 1) for hn in "AB"], 0) for l in (0, 1, 2)}
        for nm in ("five", "G7 6km", "AR", "sheet2"): print("DEV", c, tn, "%-7s" % nm, "cost against five6: value, 2 km, 4 km", " ".join("%6.2f [%5.2f,%5.2f]" % boot_ratio(C[nm][l], C["five6"][l], e["day"]) for l in (0, 1, 2)))
