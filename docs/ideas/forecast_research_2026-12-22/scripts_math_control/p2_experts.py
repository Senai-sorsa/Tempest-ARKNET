"""P2. Prediction with expert advice (Bernstein / exponential weights with delayed feedback) for the mean shift at each place.
Experts = shifts added to the served net (constant shift and scale per height x lead from 2021 removed first): 0 none; ST fixed 2021 place offset, shrunk n/(n+3);
R30, R90 recent verified errors of this place with memory 30 / 90 days; ALL all verified errors so far; Z30 the 15-degree belt's recent error.
Learner = weights per place x variable x band x lead, exponential weights on the linearised CRPS loss (so the regret bound against the best fixed MIXTURE holds); rate from the
running range and variance of the losses (no tuning). A loss is known when s + 5 days <= start of the run (ERA5T delay). Weights start uniform on 2021-01 and only 2022 is scored.
ST is built leaving +-15 days out inside 2021. Dull baselines: 0; the single best expert per variable x band x lead chosen on 2021; the plain average of the experts (AVG).
KILL RULE (before the run): worth it if the learner beats the best single expert of 2021 AND the plain average by >= 0.5 % CRPS in at least one variable x band x lead group (CI < 0).
The free guarantee holds in practice if no group is worse than the served net by > 0.1 %. 11 heights (every 4th). One variant."""
import numpy as np
from fclib import load, crps, boot, VAR, BANDS, HEIGHTS
from scipy.stats import norm
H = np.asarray(HEIGHTS, float); hs = np.arange(1, 44, 3); HB = H[hs]; BD = [np.flatnonzero((HB >= a) & (HB <= b)) for a, b in BANDS.values()]; NM = ("0", "ST", "R30", "R90", "ALL", "Z30"); E = len(NM); worst = -9
for vi, v in enumerate(VAR):
    A, S, V, L = [], [], [], []
    for y in (2021, 2022):
        for m in range(1, 13): c = load(y, [m]); A.append((c["err"] + c["mu"])[..., hs + 44 * vi]); S.append(c["sd"][..., hs + 44 * vi]); V.append(c["valid"]); L.append(c["lead_h"])
    R, S, V, LH = np.concatenate(A), np.concatenate(S), np.concatenate(V).astype("datetime64[h]"), np.concatenate(L); lat = c["lat"]; pk = np.isfinite(R).any((0, 1, 3)); R, S, lat = R[:, :, pk], S[:, :, pk], lat[pk]
    y1 = V < np.datetime64("2022-01-01"); m = np.nanmean(R[y1], (0, 2)); R -= m[None, :, None]; S *= np.sqrt(np.nanmean((R[y1] / S[y1]) ** 2, (0, 2)))[None, :, None]; F = np.nan_to_num(R); T = len(V)
    zb = np.digitize(lat, np.arange(-60, 61, 15)); same = zb[:, None] == zb[None]; same = (same / same.sum(1, keepdims=True)).astype("f4"); D = (V[:, None] - V[None]).astype(float) / 24; X = np.zeros((E, *R.shape), "f4")
    w = (np.abs(D) > 15) & y1[None]; w = w / (w.sum(1, keepdims=True) + 3.); X[1] = np.einsum("ts,slpk->tlpk", w, F, optimize=True)
    KN = np.stack([D * 24 >= LH[:, l][:, None] + 120 for l in range(10)])                                  # KN[l, t, s]: error of time s known when the run for t starts
    for i, tau in ((2, 30), (3, 90), (4, 1e9)):
        for l in range(10): w = np.where(KN[l], np.exp(-D / tau), 0); w = w / (w.max(1, keepdims=True) + 1e-9); w = w / (w.sum(1, keepdims=True) + 3); X[i, :, l] = np.tensordot(w, F[:, l], 1)
    X[5] = np.einsum("pq,tlqk->tlpk", same, X[2], optimize=True)
    out = np.zeros_like(R); wt = np.zeros((4, 10, E))
    for b, ks in enumerate(BD):
        for l in range(10):
            sc = np.nanmean(S[:, l][..., ks], (0, 1)); LO = np.zeros((T, R.shape[2], E)); Wt = np.full((T, R.shape[2], E), 1. / E)
            for t in range(T):
                kn = KN[l, t]
                if kn.any():
                    lo = LO[kn]; reg = lo.sum(0); q2 = (lo ** 2).sum(0).max(-1, keepdims=True); mx = np.abs(lo).max((0, 2))[:, None]; eta = np.minimum(1 / (2 * mx + 1e-9), np.sqrt(np.log(E) / (q2 + 1e-9)))
                    g = -eta * reg; g -= g.max(-1, keepdims=True); Wt[t] = np.exp(g); Wt[t] /= Wt[t].sum(-1, keepdims=True)
                x = X[:, t, l][..., ks]; sh = np.einsum("pe,epk->pk", Wt[t], x); out[t, l][:, ks] = sh
                r = R[t, l][:, ks] - sh; dl = np.nan_to_num(-(2 * norm.cdf(r / S[t, l][:, ks]) - 1)); LO[t] = ((x - sh[None]) * dl[None] / sc).mean(-1).T
            wt[b, l] = Wt[~y1].mean((0, 1))
    base = crps(R, S); lear = crps(R - out, S); sing = [crps(R - X[e], S) for e in range(E)]; avg = crps(R - X.mean(0), S)
    for b, (bn, ks) in enumerate(zip(BANDS, BD)):
        for gn, sl in (("d1-3", slice(0, 3)), ("d4-6", slice(3, 6)), ("d7-10", slice(6, 10))):
            f = lambda a, yy: a[yy][:, sl][..., ks]; e = int(np.argmin([np.nanmean(f(q, y1)) for q in sing])); p = lambda a, b_: "%+.2f [%+.2f, %+.2f]" % tuple(100 * (z - 1) for z in boot(f(a, ~y1), f(b_, ~y1)))
            worst = max(worst, 100 * (boot(f(lear, ~y1), f(base, ~y1))[0] - 1))
            print(f"{v:2s} {bn:5s} {gn:5s} learner v net {p(lear, base)} | v best single ({NM[e]}) {p(lear, sing[e])} | v average {p(lear, avg)} | singles v net " + " ".join(f"{n} {100 * (np.nanmean(f(q, ~y1)) / np.nanmean(f(base, ~y1)) - 1):+.2f}" for n, q in zip(NM[1:], sing[1:])) + f" | mean weights {wt[b, sl].mean(0).round(2)}", flush=True)
print("worst group, learner against the served net, %:", round(worst, 2))
