"""S6. The served spread is sqrt(net sd^2 + rep_sd^2) and ONE correlation table (forecast error against ERA5: smooth) is applied to the total.
But the rep_sd part is balloon-minus-ERA5 detail, which has its own, much rougher, vertical correlation. So thin-layer differences of members should be too small against balloons.
Repair without training: covariance = net part with the served table + balloon part with its own correlation. Single-height scores cannot change (same sd).
Outcomes against balloons, fits on 2021, scores on 2022: differences over .5, 1, 2, 6 km (closed form) and means over 1-5, 5-12, 12-18 km (closed form); all 36 heights 0.5-18 km.
Arms: 0 served (incl. rep_bias). D dull: served with one spread factor per outcome x height x lead (2021 balloons). I = balloon part independent between heights.
R = balloon part with the correlation of balloon - ERA5 (2021, one table). Z = as R, one table per zone. Same mean in every arm.
Gates: D is not usable for members (each outcome has its own factor); it is the bar to match.
Kill rule (before the run): alive only if R or Z vs 0 <= -5 % CRPS with interval below 0 for the .5 or 1 km differences in at least two of T, u, v and at least two lead groups,
AND no layer mean gets worse by more than 1 %, AND 90 % range coverage gets closer to .90."""
from bal import *
E = np.flatnonzero((H >= 500) & (H % 500 == 0)); HE = H[E]; t = np.load("models/global/modeF_v2_full/tables.npz"); CC = t["C"]
O = {}
for n in (1, 2, 4, 12): O[f"diff {n*.5:g} km"] = np.eye(36)[n:] - np.eye(36)[:-n]
O["means"] = np.stack([((HE >= a) & (HE <= b)) / ((HE >= a) & (HE <= b)).sum() for a, b in ((1e3, 5e3), (5e3, 12e3), (12e3, 18e3))])
def pw(Y):
    m = np.isfinite(Y); y = np.where(m, Y - np.nanmean(Y, 0), 0); c = y.T @ y; d = (y ** 2).T @ m.astype(float); return c / np.sqrt(d * d.T)
def psd(C): w, v = np.linalg.eigh((C + C.T) / 2); C = (v * np.maximum(w, 1e-4)) @ v.T; s = np.sqrt(np.diag(C)); return C / np.outer(s, s)
for var in ("T", "u", "v", "RH"):
    A, B = loadv(2021, var), loadv(2022, var); Z = np.digitize(np.abs(A["lat"]), [23.5, 60]); oa, ob = balloons(A, 2021, var)[..., E], balloons(B, 2022, var)[..., E]
    e = VAR[var].start + E; bi, rs = t["rep_bias"][e].astype(np.float32), t["rep_sd"][e].astype(np.float32); Y = oa - A["obs"][..., E]
    R = psd(pw(Y.reshape(-1, 36))); RZ = np.stack([psd(pw(Y[:, Z == q].reshape(-1, 36))) for q in range(3)])
    nb = np.arange(35); print(f"== {var}: neighbour (500 m) correlation, median over heights: served tables {' '.join(f'{np.median(CC[b][np.ix_(e, e)][nb, nb+1]):.2f}' for b in range(4))} | balloon - ERA5 {np.median(R[nb, nb+1]):.2f}, zones {' '.join(f'{np.median(x[nb, nb+1]):.2f}' for x in RZ)}")
    acc = {}
    for l in range(10):
        C = CC[1 if l < 3 else 2 if l < 6 else 3][np.ix_(e, e)]; J = {y: np.nonzero(np.isfinite(o).any(-1) & np.isfinite(S["sd"][:, l]).all(-1)) for y, S, o in ((0, A, oa), (1, B, ob))}
        P = {}
        for y, S, o in ((0, A, oa), (1, B, ob)): i, p = J[y]; P[y] = ((S["r"][:, l][i, p] + S["obs"][i, p])[:, E] + bi - o[i, p], S["sd"][:, l][i, p][:, E], Z[p], i)
        for on, W in O.items():
            s_ = {}; v_ = {}
            for y in (0, 1):
                r, sd, z, i = P[y]; rr = np.where(np.isfinite(r), r, 0) @ W.T; bad = (~np.isfinite(r)).astype(float) @ (np.abs(W.T) > 0); rr[bad > 0] = np.nan; s_[y] = rr
                q = lambda s, K: np.stack([np.einsum("ij,jk,ik->i", s * w, K, s * w) for w in W], 1); tot = np.sqrt(sd ** 2 + rs ** 2); net = q(sd, C); one = np.ones((1, 36)) * rs
                v_[y] = {"0": q(tot, C), "I": net + q(one, np.eye(36)), "R": net + q(one, R), "Z": net + np.concatenate([q(one, k) for k in RZ])[z]}
            v_[1]["D"] = v_[1]["0"] * np.nanmean(s_[0] ** 2 / v_[0]["0"], 0)
            for k in "0DIRZ":
                sg = np.sqrt(v_[1][k]).astype(np.float32); c = crps(s_[1], sg); full = np.full((len(ob), W.shape[0], 2), 0.0); cov = np.abs(s_[1]) <= 1.6449 * sg; ok = np.isfinite(s_[1])
                np.add.at(full[..., 0], P[1][3], np.where(ok, c, 0)); np.add.at(full[..., 1], P[1][3], ok); acc[on, k, l] = (full, np.where(ok, cov, np.nan), np.nanmean(s_[1] ** 2 / sg ** 2))
    rng = np.random.default_rng(0); w = rng.multinomial(len(ob), np.ones(len(ob)) / len(ob), 1000)
    for on in O:
        for ln, ls in LEADS.items():
            tb = {k: sum(acc[on, k, l][0] for l in ls) for k in "0DIRZ"}
            def ch(k, d, j=slice(None)): x, y = tb[k][:, j, 0].sum(1), tb[d][:, j, 0].sum(1); b = (w @ x) / (w @ y); return g((x.sum() / y.sum(), *np.quantile(b, [.025, .975])))
            cv = " ".join(f"{np.nanmean([np.nanmean(acc[on, k, l][1]) for l in ls]):.2f}" for k in "0DIRZ"); ra = " ".join(f"{np.sqrt(np.mean([acc[on, k, l][2] for l in ls])):.2f}" for k in "0DIRZ")
            ex = "" if on != "means" else " | Z/0 per layer " + " ".join(ch("Z", "0", slice(j, j + 1)) for j in range(3))
            print(f"{var:2s} {on:11s} {ln:5s} CRPS {tb['0'][..., 0].sum()/tb['0'][..., 1].sum():6.3f} | D/0 {ch('D','0')} | I/0 {ch('I','0')} | R/0 {ch('R','0')} | Z/0 {ch('Z','0')} | Z/D {ch('Z','D')} | cover 90 % (0 D I R Z) {cv} | error/spread {ra}{ex}")
