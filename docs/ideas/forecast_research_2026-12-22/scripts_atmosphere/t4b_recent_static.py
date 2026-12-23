"""T4b: recent verified errors (5 day verification delay) v a fixed 2021 offset per place. ST fixed, R10/R30/R90 recent, RS = ST + R30 + R90 + zone R30. Weights fitted 2021, scored 2022."""
import numpy as np
from fclib import crps, boot, VAR, BANDS
from tempest.profiles.to_heights import HEIGHTS
from fclib import load
H = np.asarray(HEIGHTS, float); hs = np.arange(1, 44, 2); HB = H[hs]
for vi, v in enumerate(VAR):
    R, S, V, L = [], [], [], []
    for y in (2021, 2022):
        for m in range(1, 13):
            c = load(y, [m]); R.append((c["err"] + c["mu"])[..., hs + 44 * vi]); S.append(c["sd"][..., hs + 44 * vi]); V.append(c["valid"]); L.append(c["lead_h"])
    R, S, V, LH, lat = np.concatenate(R), np.concatenate(S), np.concatenate(V).astype("datetime64[h]"), np.concatenate(L), c["lat"]
    y1 = V < np.datetime64("2022-01-01"); zb = np.digitize(lat, np.arange(-60, 61, 15)); ZW = np.stack([(zb == q) / (zb == q).sum() for q in range(zb.max() + 1)])
    m = np.nanmean(R[y1], (0, 2)); R = R - m[None, :, None]; S = S * np.sqrt(np.nanmean((R[y1] / S[y1]) ** 2, (0, 2)))[None, :, None]; base = crps(R, S); F = np.nan_to_num(R)
    D = (V[:, None] - V[None]).astype(float) / 24                                    # days
    X = np.zeros((5, *R.shape), np.float32)
    w = (np.abs(D) > 15) & y1[None]; w = w / (w.sum(1, keepdims=True) + 3); X[0] = np.einsum("ts,slpk->tlpk", w, F, optimize=True)
    for i, tau in enumerate((10, 30, 90)):
        for l in range(10):
            w = np.where((D * 24 >= LH[:, l][:, None] + 120), np.exp(-D / tau), 0); w = w / (w.max(1, keepdims=True) + 1e-9); w = w / (w.sum(1, keepdims=True) + 3)
            X[1 + i, :, l] = np.tensordot(w, F[:, l], 1)
    X[4] = np.einsum("qp,tlpk->tlqk", ZW, X[2])[:, :, zb]
    sc = {}
    for nm, js in dict(ST=[0], R10=[1], R30=[2], R90=[3], RS=[0, 2, 3, 4]).items():
        sh = np.zeros_like(R)
        for l in range(10):
            for k in range(len(hs)):
                ok = np.isfinite(R[y1, l, :, k]); A = np.stack([X[j][y1, l, :, k][ok] / S[y1, l, :, k][ok] for j in js], 1).astype(float); b = R[y1, l, :, k][ok] / S[y1, l, :, k][ok]
                c = np.linalg.solve(A.T @ A + 1e-3 * np.trace(A.T @ A) * np.eye(len(js)) + 1e-9 * np.eye(len(js)), A.T @ b); sh[:, l, :, k] = sum(X[j][:, l, :, k] * q for j, q in zip(js, c))
        sc[nm] = crps(R - sh, S)
    for bn, (lo, hi) in BANDS.items():
        ks = np.flatnonzero((HB >= lo) & (HB <= hi))
        for gn, sl in (("d1-3", slice(0, 3)), ("d4-6", slice(3, 6)), ("d7-10", slice(6, 10))):
            f = lambda A: A[~y1][:, sl][..., ks]; e = [100 * (x - 1) for x in boot(f(sc["RS"]), f(sc["ST"]))]
            print(f"{v:2s} {bn:5s} {gn:5s} " + " ".join(f"{q} {100 * (boot(f(sc[q]), f(base))[0] - 1):+.2f}" for q in sc) + f" | RS v ST {e[0]:+.2f} [{e[1]:+.2f}, {e[2]:+.2f}]", flush=True)
