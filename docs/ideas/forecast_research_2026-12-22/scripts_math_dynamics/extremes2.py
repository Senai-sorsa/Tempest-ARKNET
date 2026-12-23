"""Test E: repair of test C, where two things were mixed up. (1) The tangent arms had one correlation for the globe while 'own' had one per zone; here every arm is fitted per zone.
(2) Only 'own' got the dull recalibration of each output; here every arm gets it (shift and spread factor per output, fitted on 2021 cases), so a gain is information and not a repaired bias.
Arms: served, own (per lead x zone), tang and warp (per lead x zone, EM on up to 8000 columns), each raw and Cal.
RULES (written before this run, after seeing test C on the same 2022 data): tangCal or warpCal must beat ownCal by >= 3 % CRPS (CI < 0) in >= 2 of 5 outputs, mean of days 3-9.
Zone table: own must beat served by >= 5 % (CI < 0) on max shear raw; the Cal comparison says how much a plain recalibration of the output would do instead."""
import numpy as np
import fclib as F, tangent as TG, extremes as X
from tangent import H, D
NC, M, KG = 1500, 50, X.KG; rng = np.random.default_rng(2)


def cal_fit(o, y):
    b, c = np.zeros(5), np.ones(5); gr = np.arange(.4, 1.81, .05)
    for k in range(5):
        m = o[..., k].mean(1); b[k] = np.median(y[:, k] - m)
        c[k] = gr[np.argmin([X.crps_ens((m[:, None] + b[k] + r * (o[..., k] - m[:, None]))[..., None], y[:, k:k + 1]).mean() for r in gr])]
    return b, c


A21, zone, _, lat = TG.load(2021); A22, _, _, _ = TG.load(2022); tot = {}
for l in TG.LE:
    a = A21[l]; na, pa = np.nonzero(a["ok"]); za = a["z"][a["ok"]]; day = l + 1; fit = []
    LS = np.linalg.cholesky(X.fs[1 if day <= 3 else 2 if day <= 6 else 3] + 1e-4 * np.eye(D))
    for k in range(3):
        i = np.flatnonzero(zone[pa] == k); LO = np.linalg.cholesky(np.cov(za[i].T) + 1e-4 * np.eye(D)); LO /= np.sqrt((LO ** 2).sum(1))[:, None]
        i = rng.permutation(i)[:8000]; A, C = TG.em(za[i], TG.tang(a["fc"][na[i], pa[i]], a["d"][na[i], pa[i]], a["s"][na[i], pa[i]], lat[pa[i]], KG)); fit.append((LO, np.linalg.cholesky(A), np.linalg.cholesky(C), np.diag(C)))
    res = {}
    for yr, P in ((2021, a), (2022, A22[l])):
        n_, p_ = np.nonzero(P["ok"]); j = np.sort(rng.choice(len(n_), NC, replace=False)); n_, p_ = n_[j], p_[j]; Z = zone[p_]
        s, mean = P["s"][n_, p_], P["mean"][n_, p_]; obs = mean - P["z"][n_, p_] * s; T = TG.tang(P["fc"][n_, p_], P["d"][n_, p_], s, lat[p_], KG)
        o = {k: np.empty((NC, M, 5)) for k in ("served", "own", "tang", "warp")}; un = {k: np.zeros(2) for k in o}
        for i in range(NC):
            LO, LA, LC, dc = fit[Z[i]]; g = rng.standard_normal((M, D)); q = rng.standard_normal((M, LA.shape[0])) @ LA.T
            dn = np.sqrt(dc + ((T[i] @ LA) ** 2).sum(1)); ep = g @ LC.T
            zz = np.maximum.accumulate(np.clip(H - 1000 * (q[:, :5] @ TG.bump) / dn[:44], H[0], H[-1]), -1)
            W = np.concatenate([np.interp(zz, H, mean[i, 44 * v:44 * v + 44]) for v in range(3)], -1)
            x = dict(served=mean[i] - g @ LS.T * s[i], own=mean[i] - g @ LO.T * s[i], tang=mean[i] - (ep + q @ T[i].T) / dn * s[i], warp=W - (ep + q[:, 5:] @ T[i][:, 5:].T) / dn * s[i])
            for k, xx in x.items():
                o[k][i] = X.outputs(xx); un[k] += X.structure(xx)[1:]
        oy = X.outputs(obs); res[yr] = o, oy
        if yr == 2022: print(f"d{day} % layers Ri<.25 / superadiabatic: truth {[round(100 * t, 2) for t in X.structure(obs)[1:]]} " + " ".join(f"{k} {(100 * v / NC).round(2)}" for k, v in un.items()), flush=True)
    (o1, y1), (o2, y2) = res[2021], res[2022]
    for k in o1:
        b, c = cal_fit(o1[k], y1); m = o2[k].mean(1, keepdims=True)
        for t, xx in ((k, o2[k]), (k + "Cal", m + b + c * (o2[k] - m))):
            cr = X.crps_ens(xx, y2); tot.setdefault(t, []).append(np.stack([np.bincount(n_, cr[:, q], 61) for q in range(5)], -1))


def table(ref, arms):
    print(f"\n% CRPS against {ref} (minus = better, * = 95 % interval off 0):", X.OUT)
    for k in arms:
        for t, sel in [(f"d{l + 1}", [i]) for i, l in enumerate(TG.LE)] + [("d3-9", [1, 2, 3, 4])]:
            line = f"{k:10s}{t:5s}"
            for q in range(5):
                r = F.boot(sum(tot[k][i][:, q] for i in sel)[:, None], sum(tot[ref][i][:, q] for i in sel)[:, None]); line += f" {100 * (r[0] - 1):+7.2f}{'*' if r[1] > 1 or r[2] < 1 else ' '}"
            print(line)


table("served", ("servedCal", "own", "ownCal")); table("ownCal", ("servedCal", "tang", "warp", "tangCal", "warpCal"))
