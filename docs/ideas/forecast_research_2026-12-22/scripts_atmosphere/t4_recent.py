"""T4: do the net's verified recent errors predict the next one? One variable at a time, 2021 fits the weights, 2022 scores.
Known set for lead L at valid time t: earlier valid times s with s <= t - lead. Weight exp(-(t - s) / tau). Fields: place mean, zone mean (10 degree belts) of the residual r,
zone mean of log z^2. Shift = a * place + b * zone (least squares per height x lead), spread factor exp(c * zone log ratio) (grid search).
Also prints how residuals of different leads at one valid time correlate per band."""
import numpy as np
from fclib import load, crps, boot, VAR, BANDS
from tempest.profiles.to_heights import HEIGHTS
H = np.asarray(HEIGHTS, float); hs = np.arange(1, 44, 2)


def cube(vi):
    R, S, V, L = [], [], [], []
    for y in (2021, 2022):
        for m in range(1, 13):
            c = load(y, [m]); R.append((c["err"] + c["mu"])[..., hs + 44 * vi]); S.append(c["sd"][..., hs + 44 * vi]); V.append(c["valid"]); L.append(c["lead_h"])
    return np.concatenate(R), np.concatenate(S), np.concatenate(V).astype("datetime64[h]"), np.concatenate(L), c["lat"]


for vi, v in enumerate(VAR):
    R, S, V, LH, lat = cube(vi); assert (np.diff(V) > np.timedelta64(0, "h")).all()
    y1 = V < np.datetime64("2022-01-01"); zb = np.digitize(lat, np.arange(-60, 61, 15)); W = np.stack([(zb == q) / (zb == q).sum() for q in range(zb.max() + 1)])
    m = np.nanmean(R[y1], (0, 2)); R = R - m[None, :, None]; s = np.sqrt(np.nanmean((R[y1] / S[y1]) ** 2, (0, 2))); S = S * s[None, :, None]
    C = np.nan_to_num(R / S); base = crps(R, S); out = {}
    cc = {b: np.array([[np.mean([np.corrcoef(C[:, i][..., k].ravel(), C[:, j][..., k].ravel())[0, 1] for k in np.flatnonzero((H[hs] >= lo) & (H[hs] <= hi))]) for j in (i + 1, min(i + 3, 9))] for i in (0, 2, 5)]) for b, (lo, hi) in BANDS.items()}
    print(v, "correlation of z between leads d1-2,d1-4 | d3-4,d3-6 | d6-7,d6-9:", {b: np.round(x, 2).tolist() for b, x in cc.items()})
    F = np.nan_to_num(R); Zm = np.nan_to_num(np.einsum("qp,tlpk->tlqk", W, F)); Q = np.log(np.einsum("qp,tlpk->tlqk", W, C ** 2) + .05); Q -= Q[y1].mean(0)
    for tau in (10, 30, 90):
        P = np.zeros_like(R); Z = np.zeros_like(R); U = np.zeros_like(R)
        for t in range(len(V)):
            for l in range(10):
                age = (V[t] - V).astype(float) / 24; w = np.where(age * 24 >= LH[t, l], np.exp(-age / tau), 0); w[age <= 0] = 0
                if w.sum() == 0: continue
                w /= w.sum(); P[t, l] = np.tensordot(w, F[:, l], 1); Z[t, l] = np.tensordot(w, Zm[:, l], 1)[zb]; U[t, l] = np.tensordot(w, Q[:, l], 1)[zb]
        sh = np.zeros_like(R)
        for l in range(10):
            for k in range(len(hs)):
                X = np.stack([P[y1, l, :, k].ravel(), Z[y1, l, :, k].ravel()], 1).astype(float); w = 1 / S[y1, l, :, k].ravel(); ok = np.isfinite(R[y1, l, :, k].ravel())
                b = np.linalg.solve((X[ok] * w[ok, None]).T @ (X[ok] * w[ok, None]) + 1e-3 * ok.sum() * np.diag(np.maximum((X[ok] * w[ok, None]).var(0), 1e-9)), (X[ok] * w[ok, None]).T @ (R[y1, l, :, k].ravel()[ok] * w[ok]))
                sh[:, l, :, k] = P[:, l, :, k] * b[0] + Z[:, l, :, k] * b[1]
        g = min((0, .1, .2, .35, .5), key=lambda c: np.nanmean(crps(R[y1], S[y1] * np.exp(c * U[y1])) / base[y1].mean()))
        out[tau] = crps(R - sh, S), crps(R, S * np.exp(g * U)), g
    best = min(out, key=lambda q: np.nanmean(out[q][0][y1]))
    print(v, "best tau (2021)", best, "spread factor weight", {q: out[q][2] for q in out})
    for bn, (lo, hi) in BANDS.items():
        ks = np.flatnonzero((H[hs] >= lo) & (H[hs] <= hi))
        for gn, sl in (("d1-3", slice(0, 3)), ("d4-6", slice(3, 6)), ("d7-10", slice(6, 10))):
            f = lambda A: A[~y1][:, sl][..., ks]
            a, b = boot(f(out[best][0]), f(base)), boot(f(out[best][1]), f(base))
            print(f"   {bn:5s} {gn:5s} shift {100 * (a[0] - 1):+.2f} [{100 * (a[1] - 1):+.2f}, {100 * (a[2] - 1):+.2f}]  spread {100 * (b[0] - 1):+.2f} [{100 * (b[1] - 1):+.2f}, {100 * (b[2] - 1):+.2f}]", flush=True)
