"""S4: the draw with wave size set by the member's own column against the fixed SABER map (sheet2) and the five-number spread. usage: s4_draw.py <gs dir> <sw dir> <factor.npz>
Wave covariance of a column = W_s2 x exp(k d), d = log energy factor of the SABER rule (s4a, own column); k = 1 is the rule as it is (no rocket number).
Repair, the only one: k chosen on rockets 1969-78 of the other half of the stations by log score (grid 0-5), because SABER noise flattens the measured size.
Control: the same with d of another column of the same station and month. Rows: rockets 1979-88, unseen stations, |lat| >= 15, 36-60 km whole columns.
RULE (before the run). BREAKTHROUGH: at least 5 % better than sheet2, range below 0, on the CRPS of the 2 km or 4 km change or of the largest shear.
SMALL BUT REAL: log score gain over sheet2 above 0 (range) AND above the control (range). Else FAIL.
Tail: 50/90/99 % points within 10 % of the rockets and 3-7 % of rockets above their members' 95 % point. Stability: impossible layers at most .1 point above SABER."""
import contextlib, io, sys; FA = sys.argv[3]
with contextlib.redirect_stdout(io.TextIOWrapper(io.BytesIO(), encoding="utf-8")): from s4b_extremes_copy import *
fz = np.load(FA); own, oth, sab = fz["own"], fz["oth"], fz["sab"]; Wb = np.zeros((2 * K, 2 * K)); Wb[:K, :K] = Wb[K:, K:] = W_s2[:K, :K]; nz2 = np.diag(nz ** 2)
def lgs(ix, f, base="sheet2"):
    V = cov(base, ix, "A") + ((f - 1)[:, None, None] * Wb if base == "sheet2" else 0); y_ = np.concatenate([E[1][ix][:, :K], E[2][ix][:, :K]], 1); L_ = np.linalg.cholesky(V); q = np.linalg.solve(L_, y_[..., None])[..., 0]; return -.5 * (q ** 2).sum(1) - np.log(np.einsum("nii->ni", L_)).sum(1)
grid = np.arange(0, 5.1, .5); kb = np.zeros(len(own))
for hn, a in (("B", half), ("A", ~half)):
    t = np.flatnonzero((half if hn == "A" else ~half) & old & full & (al >= 15)); v = [np.mean([lgs(q, np.exp(k * own[q])).mean() for q in np.array_split(t, 6)]) for k in grid]; k = grid[int(np.argmax(v))]; kb[a] = k; print("fit half", hn, "n", len(t), "best k %.1f, gain on the fit rows %.3f, at k = 1 %.3f" % (k, max(v) - v[0], v[2] - v[0]))
f1 = lambda d, k: np.exp(k * d); ARM = {"fixed": np.ones(len(own)), "own k=1": f1(own, 1), "other k=1": f1(oth, 1), "own k fit": f1(own, kb), "other k fit": f1(oth, kb)}
print("wave size factor (sd) on the test rows, 5/50/95 %:", {nm: np.percentile(np.sqrt(v[te]), [5, 50, 95]).round(2).tolist() for nm, v in ARM.items()}, "| root of the mean energy factor (what the join sees) %.3f / %.3f" % (ARM["own k=1"][te].mean() ** .5, ARM["own k fit"][te].mean() ** .5))
LG = {nm: np.concatenate([lgs(q, v[q]) for q in np.array_split(te, 6)]) for nm, v in ARM.items()}; LG["five6"] = np.concatenate([lgs(q, None, "five6") for q in np.array_split(te, 6)])
print("log score per column (26 values), n", len(te))
for a, b in (("own k=1", "fixed"), ("other k=1", "fixed"), ("own k=1", "other k=1"), ("own k fit", "fixed"), ("other k fit", "fixed"), ("own k fit", "other k fit"), ("fixed", "five6")): print("  %-10s against %-11s %+.3f [%+.3f, %+.3f]" % (a, b, *bm(LG[a] - LG[b], clu[te])))
g = ~old & (al >= 15)
for i, c in ((1, "u"), (2, "v")):
    CC, cv = {}, {}
    for nm in ("five6", *ARM):
        CC[nm] = {}
        for l in (0, 1, 2):
            R = R6 if nm == "five6" else shape(*RS[i][:2]); s = dvar(S5r[i][g], R, R * 0, l, True)
            if nm != "five6": s = s + ARM[nm][g][:, None] * dvar(np.zeros((1, 21)), R, W_s2, l, False)
            x = df(E[i][g], l); s = np.sqrt(s); CC[nm][l] = np.nanmean(crps(x, s)[:, :KM - l], 1)
            if l == 0: q = np.where(np.isfinite(x), abs(np.nan_to_num(x)) < 1.645 * s, np.nan); cv[nm] = " ".join("%.3f" % np.nanmean(q[:, bi(*b)]) for b in Q4)
    for nm in CC: print(c, "%-11s" % nm, "CRPS % against fixed: value, 2 km, 4 km change", " ".join("%+.2f [%+.2f,%+.2f]" % boot_ratio(CC[nm][l], CC["fixed"][l], clu[g]) for l in (0, 1, 2)), "| 90 % range holds", cv[nm])
B_ = {}; print("largest 2 km change, 50/90/99 %: rockets", fm(my))
for nm in ("five6", *ARM):
    A = np.zeros((len(te), M)); rg2 = np.random.default_rng(11)   # same random numbers for all arms
    for q in np.array_split(np.arange(len(te)), 8):
        ix = te[q]; V = cov("five6" if nm == "five6" else "sheet2", ix, "A") - nz2 + (0 if nm == "five6" else (ARM[nm][ix] - 1)[:, None, None] * Wb); L_ = np.linalg.cholesky(V + 1e-5 * np.eye(2 * K)); X = mu[q][:, None] + np.einsum("nij,nmj->nmi", L_, rg2.standard_normal((len(ix), M, 2 * K))); A[q] = Dn(X + nz * rg2.standard_normal(X.shape)).max(2)
    s = np.sort(A, 1); B_[nm] = abs(s - my[:, None]).mean(1) - ((2 * np.arange(1, M + 1) - M - 1) * s).sum(1) / (M * (M - 1)); print("  %-11s %s | rockets above the members' 95 %% point %.1f %%" % (nm, fm(A), 100 * (my > np.percentile(A, 95, 1)).mean()))
print("  CRPS % of the largest change against fixed:", "; ".join("%s %+.2f [%+.2f, %+.2f]" % (nm, *boot_ratio(B_[nm], B_["fixed"], clu[te])) for nm in B_ if nm != "fixed"))
sf = sab[a_sab]; print("stability, SABER 2020, layers past -9.8 K/km; 1 % and .1 % points"); res("SABER", d["y"]); rs = np.random.default_rng(5); w0 = rs.standard_normal((n, 21)) @ np.linalg.cholesky(W_T2 + 1e-6 * np.eye(21)).T; s0 = rs.standard_normal(w0.shape)
for nm, k in (("fixed", 0.), ("own k=1", 1.), ("own k fit", kb[te].mean())): x = sheet(b2, w0 * np.exp(k * sf / 2)[:, None]); res(nm + ", +1 K", x + s0); res(nm + ", no noise", x)
