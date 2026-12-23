"""S4b largest shear and lowest stability. usage: s4b_extremes.py <gs dir> <sw dir>
(1) largest 2 km vector wind change per column 36-60 km: rockets 1979-88, |lat| >= 15, unseen stations, against 40 drawn members per column with rocket
    noise added. RULE: a generator is GOOD if the 50, 90 and 99 % points are within 10 % of the rockets, and 3-7 % of rockets lie above their own
    members' 95 % point. CRPS of the largest change is given against G7 6km. Members without rocket noise are shown too: that is what a user would get.
(2) stability: SABER T 2020, |lat| 15-70, 36-70 km, 2 km layers; members with 1 K SABER noise. RULE: PASS if the share of impossible layers (T falling by
    more than 9.8 K/km) is at most .1 point above SABER's own, and the steepest 1 % point of dT/dz is within 15 % of SABER's.
    sheet map = the wave moves the member's own potential temperature up and down by a height shift that never folds."""
import sys as _s, os as _o; _s.path.insert(0, _o.path.abspath("../scripts_smooth_waves"))
import contextlib, io
with contextlib.redirect_stdout(io.StringIO()): from s4_dev import *
rng = np.random.default_rng(7); M = 40; Dn = lambda x: np.hypot(x[..., 1:K] - x[..., :K - 1], x[..., K + 1:] - x[..., K:-1]) / 2.
y = np.concatenate([E[1][te][:, :K] + mean(r, 1)[te][:, :K], E[2][te][:, :K] + mean(r, 2)[te][:, :K]], 1); mu = np.concatenate([mean(r, 1)[te][:, :K], mean(r, 2)[te][:, :K]], 1); my = Dn(y).max(1); Q = (50, 90, 99)
fm = lambda x: " ".join("%5.1f" % v for v in np.percentile(x, Q)); nz = np.tile(NOISE[:K], 2); CR = {}; print("largest 2 km wind change, m/s per km, 50 / 90 / 99 % points; n", len(te), "| rockets", fm(my))
for nm in ("served", "five6", "G7 6km", "G7 level", "AR", "turn", "GWs", "sheet2"):
    A, B = np.zeros((len(te), M)), np.zeros((len(te), M))
    for hn, a in (("B", half[te]), ("A", ~half[te])):
        for q in np.array_split(np.flatnonzero(a), 4):
            ix = te[q]
            if nm == "served":
                V = np.zeros((len(ix), 2 * K, 2 * K))
                for j, s in enumerate((r["su"][ix, :K], np.sqrt(r["Lv"][ix, 1, :K]))): V[:, j * K:(j + 1) * K, j * K:(j + 1) * K] = s[:, :, None] * s[:, None] * R6[:K, :K]
            else: V = cov(nm, ix, hn, .5) - np.diag(nz ** 2)
            C = np.linalg.cholesky(V + 1e-5 * np.eye(2 * K)); X = mu[q][:, None] + np.einsum("nij,nmj->nmi", C, rng.standard_normal((len(ix), M, 2 * K))); B[q] = Dn(X).max(2); A[q] = Dn(X + nz * rng.standard_normal(X.shape)).max(2)
    s = np.sort(A, 1); CR[nm] = np.abs(s - my[:, None]).mean(1) - ((2 * np.arange(1, M + 1) - M - 1) * s).sum(1) / (M * (M - 1))
    print("  %-8s with rocket noise %s | without %s | rockets above the members' 95 %% point %.1f %%" % (nm, fm(A), fm(B), 100 * (my > np.percentile(A, 95, 1)).mean()))
print("  CRPS of the largest change against G7 6km:", "; ".join("%s %.1f [%.1f, %.1f]" % (nm, *boot_ratio(CR[nm], CR["G7 6km"], clu[te])) for nm in CR)); print("  CRPS of the largest change, sheet2 against served: %.1f [%.1f, %.1f]" % boot_ratio(CR["sheet2"], CR["served"], clu[te]))
# (2)
d = cm.load("saber", 2020, 2020); a = np.flatnonzero((np.abs(d["lat"]) >= 15) & (np.abs(d["lat"]) < 70) & np.isfinite(d["y"][:, :KM]).all(1)); a = np.sort(rng.choice(a, min(len(a), 5000), False)); a_sab = a; d = {k_: v[a] for k_, v in d.items()}
_, m_, s_ = cm.predict(d); T0, sT = m_[:, 0], s_[:, 0]; n = len(a); eps = lambda C: rng.standard_normal((n, 21)) @ np.linalg.cholesky(C + 1e-6 * np.eye(21)).T; g, cp = 9.81, 1004.
base = T0 + sT * eps(R6); wv = eps(W_T2); lev = rng.standard_normal((n, 21)) * np.sqrt(np.diag(W_T2))
def sheet(Tb, w):
    """height shift from the wave size, limited so that layers keep at least a fifth of their thickness; T from the moved potential temperature"""
    Nq = g / Tb * (np.gradient(Tb, zk * 1e3, axis=1) + g / cp); ze = w * g / (Tb * np.maximum(Nq, 1e-4)); dz = np.clip(np.diff(ze, axis=1), -1600, 1600); ze = ze[:, :1] + np.concatenate([np.zeros((n, 1)), np.cumsum(dz, 1)], 1); ze -= (ze - w * g / (Tb * np.maximum(Nq, 1e-4))).mean(1, keepdims=True)
    zz = zk * 1e3; lnth = np.log(Tb) + np.concatenate([np.zeros((n, 1)), np.cumsum(g / cp / (.5 * (Tb[:, 1:] + Tb[:, :-1])) * 2000, 1)], 1); o = np.zeros_like(Tb)
    for q in range(n):
        lo, hi = (lnth[q, 1] - lnth[q, 0]) / 2000, (lnth[q, -1] - lnth[q, -2]) / 2000; x = zz - ze[q]; v = np.interp(x, zz, lnth[q]); v = np.where(x < zz[0], lnth[q, 0] + lo * (x - zz[0]), np.where(x > zz[-1], lnth[q, -1] + hi * (x - zz[-1]), v)); o[q] = np.exp(v - (lnth[q] - np.log(Tb[q])))
    return o
sm = lambda W: np.sqrt(np.maximum(np.diag(W) * 0 + sT ** 2 * 0 + np.maximum(TOT - np.diag(W) - 1, .5), .25)); b2 = T0 + sm(W_T2) * eps(RT)
print("\nstability: %d SABER columns 2020 | %% of 2 km layers with T falling > 9.8 K/km; steepest 1 %% and .1 %% point of dT/dz K/km; second-difference sd K at 40 54 64 km" % n)
res = lambda nm, x: print("  %-34s %6.3f %% | %6.2f %6.2f | %s" % (nm, 100 * (np.diff(x[:, :KM], axis=1) / 2 < -9.8).mean(), *np.percentile(np.diff(x[:, :KM], axis=1) / 2, [1, .1]), " ".join("%.1f" % (1.4826 * np.median(np.abs(q - np.median(q)))) for q in (x[:, j + 1] - 2 * x[:, j] + x[:, j - 1] for j in (2, 9, 14)))))
res("SABER", d["y"])
for nm, x in (("served", base), ("served + independent level noise", base + lev), ("smooth + AR wave", b2 + wv), ("smooth + sheet map", sheet(b2, wv))): res(nm + ", +1 K", x + rng.standard_normal(x.shape)); res(nm + ", no noise", x)
