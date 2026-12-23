"""S3 wind generators against rockets. usage: s3_wind.py <gs dir> <sw dir>
Member = half F1a + half layer + smooth part (five numbers, MERRA-2 2016-21) + wave part + (only when scored on rockets) rocket noise from s1b.
Wave part fitted on rockets 1969-78, half the stations, |lat| >= 15 (CRPS of value, 2, 4, 8 km differences); scored 1979-88 at the OTHER half, both ways.
 served      today's spread, noise shape 6 km            five6   five numbers, 6 km shape          five    five numbers, MERRA-2 height shape
 G7 level    five + independent extra per level (2)      G7 6km  the same level spread in the 6 km shape (2)
 AR          first-order autoregressive waves (3)        GW      saturated spectrum, size grows with height (2)     GWa  same, short end free (3)
 columns     real residual columns of the fit half, same zone and half-year, rescaled to the target spread (0)
 matrix      full 21 x 21 residual covariance of the fit half as wave part (231 numbers; ceiling, not a candidate)
RULES (before the run), |lat| >= 15, 36-70 km: PASS if (a) CRPS of the 2 km AND 4 km difference beat 'G7 6km' (best level spread in the shape the
chain draws today), station-month CI < 0, for u and v, and (b) level CRPS no worse than G7 6km (CI upper < +.5 %), and (c) cov90 .87-.93 in the bands
40-46, 48-56, 58-66, 68-70 km for u and v. BREAKTHROUGH: >= 5 % on a shear CRPS or on the column energy score against G7 6km AND five6.
Column scores: energy score of (u, v) over 36-60 km, each level divided by its rocket error sd, 40 members; variogram score p = .5 on the same."""
from sw import *
Q4 = [(40, 46), (48, 56), (58, 66), (68, 70)]; print("smooth part height shape (constant share, km):", {c: np.round(RS[i][:2], 2).tolist() for i, c in ((1, "u"), (2, "v"))}); [print(" MERRA-2 error correlation", c, "lag 2 4 6 8 12 16 20", " ".join("%.2f" % np.diag(RS[i][2], l).mean() for l in (1, 2, 3, 4, 6, 8, 10)), "model", " ".join("%.2f" % shape(*RS[i][:2])[0, l] for l in (1, 2, 3, 4, 6, 8, 10))) for i, c in ((1, "u"), (2, "v"))]
E = {i: r["Y"][:, i - 1] - mean(r, i) for i in (1, 2)}
for i in E: E[i][np.abs(E[i]) > 8 * 1.4826 * np.nanmedian(np.abs(E[i]), 0)] = np.nan
Es = r["Y"][:, 1] - r["L"][:, 1]; SVu, SVv = r["su"], np.sqrt(r["Lv"][:, 1]); SV = {1: SVu, 2: SVv}
G = {"served": (W0, None), "five6": (W0, None), "five": (W0, None), "G7 level": (W_wh, [1.5, .5]), "G7 6km": (W_wh, [1.5, .5]), "AR": (W_ar, [1.5, .5, 1.5]), "GW": (W_gw, [2., .5]), "GWa": (W_gw, [2., .5, 0.]), "matrix": (None, None)}
PAR = {}
for i, c in ((1, "u"), (2, "v")):
    R = shape(*RS[i][:2])
    for hn, a in (("A", half), ("B", ~half)):
        k = np.flatnonzero(a & old & (al >= 15)); assert len(k) > 500
        for nm, (fun, x0) in G.items():
            if x0 is not None: PAR[nm, i, hn] = fitw(fun, x0, E[i][k], S5r[i][k], R6 if nm.startswith("G7") else R, (0,) if nm.startswith("G7") else LAG)
        X = E[i][k]; X = X - np.nanmean(X, 0); o = np.isfinite(X).astype(float); X0 = np.nan_to_num(X); C = X0.T @ X0 / np.maximum(o.T @ o, 30); s0 = np.sqrt(np.mean(S5r[i][k] ** 2, 0))
        W = C - s0[:, None] * s0[None] * R - np.diag(NOISE ** 2); w, V = np.linalg.eigh(W); PAR["matrix", i, hn] = (V * np.clip(w, 0, None)) @ V.T
        print(c, "fit half", hn, "n", len(k), "|", "; ".join(nm + " " + str(np.round(PAR[nm, i, hn], 2).tolist()) for nm, (_, x0) in G.items() if x0 is not None))
        for nm in ("AR", "GW", "GWa"): W = G[nm][0](PAR[nm, i, hn]); print("   ", nm, "wave sd 40 50 60 70 km", " ".join("%.1f" % W[j, j] ** .5 for j in (2, 7, 12, 17)), "| correlation 2 4 8 12 km at 50 km", " ".join("%.2f" % (W[7, 7 + l] / np.sqrt(W[7, 7] * W[7 + l, 7 + l])) for l in (1, 2, 4, 6)))
np.savez(os.path.join(SW, "par3.npz"), **{f"{a}|{b}|{c}": v for (a, b, c), v in PAR.items()})
def wcov(nm, i, hn): return PAR[nm, i, hn] if nm == "matrix" else G[nm][0](PAR[nm, i, hn]) if G[nm][1] is not None else np.zeros((21, 21))
def var(nm, i, l, obs=True):
    """per row, parameters from the half the station is NOT in"""
    s = SV[i] if nm == "served" else S5r[i]; R = shape(*RS[i][:2]) if nm in ("five", "AR", "GW", "GWa", "matrix") else R6; o = np.zeros((len(s), 21 - l))
    for hn, a in (("B", half), ("A", ~half)):
        if nm == "G7 6km": t = np.sqrt(s[a] ** 2 + np.diag(wcov(nm, i, hn))); o[a] = dvar(t, R6, np.zeros((21, 21)), l, obs)
        else: o[a] = dvar(s[a], R, wcov(nm, i, hn), l, obs)
    return o
if __name__ == "__main__":
    for zn, g in (("|lat|>=15", ~old & (al >= 15)), ("|lat|<15 (3 stations, not fitted)", ~old & (al < 15))):
        for i, c in ((1, "u"), (2, "v")):
            print(f"\n{c}, rockets 1979-88, stations not used, {zn}: n {g.sum()}, {len(set(st[g]))} stations | % change of CRPS against 'G7 6km' [95 %]; last: cov90 40-46 48-56 58-66 68-70 km")
            T = {}
            for nm in G:
                x = {l: df((Es if nm == "served" and i == 2 else E[i])[g], l) for l in LAG}; T[nm] = {l: np.nanmean(crps(x[l], np.sqrt(var(nm, i, l)[g]))[:, :KM - l], 1) for l in LAG}
            for nm in G:
                x = (Es if nm == "served" and i == 2 else E[i])[g]; s = np.sqrt(var(nm, i, 0)[g]); cv = np.where(np.isfinite(x), np.abs(x) < 1.645 * s, np.nan); d2 = df(x, 1); s2 = np.sqrt(var(nm, i, 1)[g]); c2 = np.where(np.isfinite(d2), np.abs(d2) < 1.645 * s2, np.nan)
                print("  %-9s" % nm, " ".join("%-6s %6.2f [%6.2f,%6.2f]" % (("value", "2 km", "4 km", "", "8 km")[l], *boot_ratio(T[nm][l], T["G7 6km"][l], clu[g])) for l in LAG), "| cov90", " ".join("%.2f" % np.nanmean(cv[:, bi(*b)]) for b in Q4), "| 2 km diff", " ".join("%.2f" % np.nanmean(c2[:, bi(*b)[:20]]) for b in Q4))
            print("  CRPS m/s of G7 6km: value %.2f, 2 km %.2f, 4 km %.2f, 8 km %.2f" % tuple(np.nanmean(T["G7 6km"][l]) for l in LAG))
    # column scores with drawn members
    rng = np.random.default_rng(1); K = 13; M = 40; g = np.flatnonzero(~old & (al >= 15) & np.isfinite(E[1][:, :K]).all(1) & np.isfinite(E[2][:, :K]).all(1)); SDN = np.stack([1.4826 * np.nanmedian(np.abs(E[i][old & (al >= 15)]), 0)[:K] for i in (1, 2)])
    ch = lambda C: np.linalg.cholesky(C + 1e-6 * np.eye(len(C))); T2 = {}
    zone = np.digitize(al, [15, 35, 55]); hy = (np.isin((r["month"] + np.where(r["lat"] < 0, 6, 0)) % 12, (3, 4, 5, 6, 7, 8))).astype(int); tot = {i: {hn: np.sqrt(S5r[i] ** 2 + np.diag(wcov("G7 6km", i, hn))) for hn in "AB"} for i in (1, 2)}
    full = np.isfinite(E[1][:, :K]).all(1) & np.isfinite(E[2][:, :K]).all(1)
    def draw(nm, ix, hn):
        n = len(ix); out = np.zeros((n, M, 2, K))
        if nm == "columns":
            a = half if hn == "A" else ~half; don = np.flatnonzero(a & old & full & (al >= 15)); mu = {i: np.nanmean(E[i][don][:, :K], 0) for i in (1, 2)}
            for q in range(n):
                d = don[(zone[don] == zone[ix[q]]) & (hy[don] == hy[ix[q]])]; d = d if len(d) >= 50 else don; j = rng.choice(d, M)
                for i in (1, 2): out[q, :, i - 1] = (E[i][j][:, :K] - mu[i]) * tot[i][hn][ix[q], :K] / tot[i][hn][j][:, :K]
            return out
        for i in (1, 2):
            s = (SV[i] if nm == "served" else S5r[i])[ix, :K]; R = (shape(*RS[i][:2]) if nm in ("five", "AR", "GW", "GWa", "matrix") else R6)[:K, :K]; W = wcov(nm, i, hn)[:K, :K]
            if nm == "G7 6km": s = np.sqrt(s ** 2 + np.diag(W)); W = W * 0
            out[:, :, i - 1] = s[:, None] * (rng.standard_normal((n, M, K)) @ ch(R).T) + rng.standard_normal((n, M, K)) @ ch(W).T + rng.standard_normal((n, M, K)) * NOISE[:K]
            if nm == "served" and i == 2: out[:, :, 1] += (r["L"][ix, 1, :K] - mean(r, 2)[ix, :K])[:, None]
        return out
    X = np.stack([E[1][g][:, :K], E[2][g][:, :K]], 1) / SDN; print("\ncolumn scores (u, v) 36-60 km, |lat|>=15, 1979-88, n", len(g), "| % against G7 6km: energy score, variogram score; shear sd ratio drawn/rocket at 2 km, 4 km; CRPS of 2 km difference from members")
    pr = [(a, b) for a in range(K) for b in range(a + 1, K) if b - a <= 6]; pa, pb = np.array(pr).T; vy = np.abs(X[:, :, pa] - X[:, :, pb]) ** .5; STAT = {}
    for nm in [*G, "columns"]:
        es, vs, sh = np.zeros(len(g)), np.zeros(len(g)), np.zeros((len(g), 2)); rat = []
        for hn, a in (("B", half), ("A", ~half)):
            p = np.flatnonzero(a[g])
            for q in np.array_split(p, max(1, len(p) // 400)):
                D = draw(nm, g[q], hn); Dn = D / SDN; y = X[q]; e1 = np.sqrt(((Dn - y[:, None]) ** 2).sum((2, 3))).mean(1); pp = rng.permutation(M); e2 = np.mean([np.sqrt(((Dn - Dn[:, np.roll(np.arange(M), s_)]) ** 2).sum((2, 3))).mean(1) for s_ in range(1, 20)], 0)
                es[q] = e1 - .5 * e2; vs[q] = ((vy[q] - (np.abs(Dn[..., pa] - Dn[..., pb]) ** .5).mean(1)) ** 2).mean((1, 2))
                d = np.sort(np.diff(D, axis=-1), 1); yd = np.diff(np.stack([E[1][g[q]][:, :K], E[2][g[q]][:, :K]], 1), axis=-1); wt = (2 * np.arange(1, M + 1) - M - 1)[None, :, None, None]; sh[q] = (np.abs(d - yd[:, None]).mean(1) - (wt * d).sum(1) / (M * (M - 1))).mean(2)
                rat.append([(np.diff(D, axis=-1) ** 2).mean() * len(q), (yd ** 2).mean() * len(q), ((D[..., 2:] - D[..., :-2]) ** 2).mean() * len(q), ((np.stack([E[1][g[q]][:, :K], E[2][g[q]][:, :K]], 1)[..., 2:] - np.stack([E[1][g[q]][:, :K], E[2][g[q]][:, :K]], 1)[..., :-2]) ** 2).mean() * len(q)])
        z = np.sum(rat, 0); T2[nm] = (es, vs, sh); STAT[nm] = (np.sqrt(z[0] / z[1]), np.sqrt(z[2] / z[3]))
    for nm in T2: print("  %-9s energy %6.2f [%6.2f,%6.2f] variogram %6.2f [%6.2f,%6.2f] | shear sd ratio %.2f %.2f | 2 km diff CRPS u %6.2f v %6.2f" % (nm, *boot_ratio(T2[nm][0], T2["G7 6km"][0], clu[g]), *boot_ratio(T2[nm][1], T2["G7 6km"][1], clu[g]), *STAT[nm], *[boot_ratio(T2[nm][2][:, j], T2["G7 6km"][2][:, j], clu[g])[0] for j in (0, 1)]))
    print("  GW against five6: energy %.2f [%.2f, %.2f]" % boot_ratio(T2["GW"][0], T2["five6"][0], clu[g]))
