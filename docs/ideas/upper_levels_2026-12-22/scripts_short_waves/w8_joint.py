"""One joint wind draw 36-64 km learned from rocket flights, given the member's own wind at 24-34 km, on a 1 km grid: spread, smoothness, 1 km detail and the 34-36 km join
from one covariance, in place of three separate patches. Usage: w8_joint.py <rocket.npz> <rocket_served2.npz> <upper_wind_spread.npz>
Residual r = rocket - served mean (36-64 km); low part a = rocket 24-34 km minus served mean at 36 km, minus its cell mean (|lat| 0-25-50-90 x 3 seasons).
Pairwise covariances per cell, pulled toward the belt's (n / (n + 300)), made positive; r | a Gaussian, times one size factor per member (spread of the flights' own mean squared size).
The served MEAN stays (mean ideas failed before); only departures from the cell mean of a move it. Fit on other stations (5 folds), clipped at 5 robust sd.
Arms, 24 members: served; five = five-number spread; joint; joint_n = joint with the low part disturbed by a 3 m/s, 4 km smooth error (members are not the truth).
RULE (set before any number), 40-64 km unless said, left-out stations, joint_n against five:
 P1 CRPS of the wind not worse by more than .5 % (u and v); P2 CRPS of the 2 km and 5 km steps at least 5 % lower on the mean of u and v, CI below 0;
 P3 90 % ranges of wind and of the 1, 2, 5 km steps within .78-.88 (24 perfect members: .831) for u and v; P4 join: median |x(h-2)-2x(h)+x(h+2)| at h = 34 and 36 km, drawn / seen within .8-1.25, and
 correlation of the steps 30-34 and 34-38 km within .15 of the rockets; P5 energy score of the 36-64 km u, v profile lower, CI below 0. PASS = all five."""
import sys, numpy as np
R, V, B = (dict(np.load(p, allow_pickle=True)) for p in sys.argv[1:4]); rng = np.random.default_rng(0); sys.path.insert(0, "../../../..")
from tempest.output import upper_f1a as uf
G = R["Z"].astype(int); gi = lambda hs: [int(np.where(G == h)[0][0]) for h in hs]
lo, hi = np.arange(24, 35), np.arange(36, 65); nl, nh = len(lo), len(hi); n = 24
st, lat = R["station"].astype(str), R["lat"].astype(float); t_ = R["t"]; dy = t_.astype("M8[D]"); yy = t_.astype("M8[Y]").astype(int) + 1970
do = (dy - t_.astype("M8[Y]").astype("M8[D]")).astype(int); hr = (t_ - dy.astype("M8[m]")).astype(int); A = {}
for i in range(len(st)): A.setdefault((st[i], yy[i], do[i], hr[i]), []).append(i)
sv = V["st"].astype(str); idx = np.array([(lambda c: c[0] if len(c) == 1 else -1)(A.get((sv[j], int(V["year"][j]), int(round(V["doy"][j])), int(round(V["hour"][j] * 60))), [])) for j in range(len(sv))])
J = np.where((idx >= 0) & (R["wsen"].astype(str)[np.maximum(idx, 0)] != "051"))[0]; K = idx[J]; print("flights", len(J))
zo = uf.geometric(uf.Z)[uf.OUT_K] / 1000.; f = lambda a: np.apply_along_axis(lambda y: np.interp(hi, zo, y), -1, a)
mu, sd = (np.stack([f(V[c][q][J]) for c in "uv"], 1) for q in (0, 1))                 # (N,2,nh)
yh = np.stack([R[c][K][:, gi(hi)] for c in "UV"], 1).astype(float); yl = np.stack([R[c][K][:, gi(lo)] for c in "UV"], 1).astype(float); y35 = np.stack([R[c][K][:, gi([35])] for c in "UV"], 1).astype(float)
la, s_ = np.abs(lat[K]), st[K]; mon = t_[K].astype("M8[M]").astype(int) % 12; ms = (mon + np.where(lat[K] < 0, 6, 0)) % 12
SE = np.where(np.isin(ms, [10, 11, 0, 1, 2]), 0, np.where(np.isin(ms, [4, 5, 6, 7, 8]), 1, 2)); be = np.digitize(la, [25, 50]); ce = 3 * be + SE
S_ = sorted(set(s_), key=lambda s: (np.median(la[s_ == s]), s)); fo = np.array([{s: i % 5 for i, s in enumerate(S_)}[s] for s in s_])
r = yh - mu; a = yl - mu[:, :, :1]
W = np.concatenate([a, r], 2).reshape(len(J), -1); d = nl + nh; iL = np.r_[0:nl, d:d + nl]; iH = np.r_[nl:d, d + nl:2 * d]
def pcov(x):
    m = np.isfinite(x); x0 = np.where(m, x, 0); c = m.T.astype(float) @ m; return (x0.T @ x0) / np.maximum(c, 1), c
def psd(C):
    s = np.sqrt(np.diag(C)); w, Q = np.linalg.eigh(C / s[:, None] / s); return (Q * np.maximum(w, 1e-3)) @ Q.T * s[:, None] * s
def smooth(rng_, L, size, zz):  # unit smooth noise
    C = np.exp(-.5 * ((zz[:, None] - zz) / L) ** 2) + 1e-6 * np.eye(len(zz)); return rng_.standard_normal(size + (len(zz),)) @ np.linalg.cholesky(C).T
N = len(J); base = smooth(rng, 6., (N, 2, n), hi.astype(float)); served = mu[:, :, None] + sd[:, :, None] * base
z4 = np.digitize(la, B["zone_edges"]); c16 = z4 * 4 + ((ms + 1) % 12) // 3; zt = B["z_m"] / 1000.; five = served.copy()
for q, key in enumerate(("u_const", "v")):
    e = rng.standard_normal((N, n, len(zt))) @ B["chol_" + "uv"[q]].astype(float).T; e = np.apply_along_axis(lambda y: np.interp(hi, zt, y), -1, e)
    five[:, q] += e * np.stack([np.interp(hi, zt, B[key][c]) for c in c16])[:, None] * np.clip((hi - 34.) * 1000 / float(B["ramp_m"]), 0, 1)
joint, jn = np.empty_like(served), np.empty_like(served); noise = 3. * smooth(rng, 4., (N, 2, n), lo.astype(float))
for k in range(5):
    tr = fo != k; Cb, cl = {}, {}
    for b in range(3):
        for s in range(3):
            m = tr & (be == b) & (SE == s); x = W[m].copy(); med = np.nanmedian(x, 0); mm = np.nanmean(np.where(np.abs(x - med) < 5 * 1.4826 * np.nanmedian(np.abs(x - med), 0), x, np.nan), 0); mm[iH] = 0
            rs = 1.4826 * np.nanmedian(np.abs(x - med), 0); x = np.where(np.abs(x - med) < 5 * rs, x - mm, np.nan); cl[3 * b + s] = (mm, x)
        Cb[b] = pcov(np.concatenate([cl[3 * b + s][1] for s in range(3)]))[0]
    for c in range(9):
        te = np.where((fo == k) & (ce == c))[0]
        if not len(te): continue
        mm, x = cl[c]; C, cnt = pcov(x); w = cnt / (cnt + 300.); C = psd(w * C + (1 - w) * Cb[c // 3]); C = (C + C.T) / 2
        CL = C[np.ix_(iL, iL)] + 1.0 * np.eye(2 * nl); H = C[np.ix_(iH, iL)] @ np.linalg.inv(CL); Q = psd(C[np.ix_(iH, iH)] - H @ C[np.ix_(iL, iH)]); Lq = np.linalg.cholesky(Q)
        al = np.where(np.isfinite(x[:, iL]), x[:, iL], 0); e = x[:, iH] - al @ H.T; k2 = np.nanmean((e / np.sqrt(np.diag(Q))) ** 2, 1); k2 = k2[(np.isfinite(e).sum(1) > 20)]
        k2 = np.clip(k2, *np.quantile(k2, [.01, .99])); k2 = k2 / k2.mean()
        if c in (0, 3, 6) and k == 0: print("cell", c, "n", len(x), "share of variance explained at 36/40/50/60 km u", [round(float(1 - Q[i, i] / C[iH[i], iH[i]]), 2) for i in (0, 4, 14, 24)], "size factor 10/50/90 %", np.sqrt(np.quantile(k2, [.1, .5, .9])).round(2))
        A0 = a[te].reshape(len(te), -1) - mm[iL]; A0 = np.where(np.isfinite(A0), A0, 0); eps = (rng.standard_normal((len(te), n, 2 * nh)) @ Lq.T) * np.sqrt(rng.choice(k2, (len(te), n, 1)))
        joint[te] = mu[te][:, :, None] + ((A0 @ H.T)[:, None] + eps).reshape(len(te), n, 2, nh).transpose(0, 2, 1, 3)
        A1 = A0[:, None] + noise[te].transpose(0, 2, 1, 3).reshape(len(te), n, -1); jn[te] = mu[te][:, :, None] + (A1 @ H.T + eps).reshape(len(te), n, 2, nh).transpose(0, 2, 1, 3)
def crps(x, y): x = np.sort(x, 2); w = 2 * np.arange(1, n + 1) - n - 1; return np.abs(x - y[:, :, None]).mean(2) - (x * w[None, None, :, None]).sum(2) / (n * (n - 1))
blk = np.unique(np.array([f"{p}{q}" for p, q in zip(s_, mon)]), return_inverse=True)[1]; nb = blk.max() + 1; wB = rng.multinomial(nb, np.full(nb, 1 / nb), 1000)
def rat(a_, b_):
    q = np.isfinite(a_) & np.isfinite(b_); f_ = lambda v: np.bincount(blk, np.where(q, v, 0).reshape(N, -1).sum(1), nb); A_, B_ = f_(a_), f_(b_); t = (wB @ A_) / (wB @ B_) - 1
    return f"{100*(A_.sum()/B_.sum()-1):6.2f} [{100*np.quantile(t,.025):6.2f},{100*np.quantile(t,.975):6.2f}]"
arms = {"served": served, "five": five, "joint": joint, "joint_n": jn}
for z0, z1 in ((36, 40), (40, 64), (40, 52), (52, 64)):
    for dz in (0, 1, 2, 5):
        if dz >= z1 - z0: continue
        g = np.where((hi >= z0) & (hi + dz <= z1))[0]; dd = (lambda x: x[..., g + dz] - x[..., g]) if dz else (lambda x: x[..., g]); y = dd(yh); sc = {}; cv = {}
        for nm, x in arms.items():
            x = dd(x); sc[nm] = crps(x, y); q0, q1 = np.quantile(x, [.05, .95], 2); ok = np.isfinite(y); cv[nm] = [(((y >= q0) & (y <= q1))[:, c][ok[:, c]]).mean() for c in (0, 1)]
        print(f"{z0}-{z1} km", "wind   " if dz == 0 else f"step {dz}", " | ".join(f"{c}: " + "  ".join(f"{nm} {rat(sc[nm][:, q], sc['five'][:, q])} %" for nm in ("served", "joint", "joint_n")) for q, c in enumerate("uv")), "| both joint_n", rat(sc["joint_n"], sc["five"]), "| 90 % range", {nm: [round(float(v), 2) for v in cv[nm]] for nm in arms})
# energy score (members have full profiles, use heights seen in each flight)
m = np.isfinite(yh).all(1); w = m[:, None, None]; es = {}
for nm, x in arms.items():
    cnt = np.maximum(m.sum(1), 1); t1 = np.sqrt((np.where(w, x - np.where(np.isfinite(yh), yh, 0)[:, :, None], 0) ** 2).sum((1, 3)) / cnt[:, None]).mean(1); t2 = 0
    for s in range(1, n): t2 = t2 + np.sqrt((np.where(w, x - np.roll(x, s, 2), 0) ** 2).sum((1, 3)) / cnt[:, None]).mean(1)
    es[nm] = np.where(m.sum(1) > 15, t1 - t2 / (2 * (n - 1)), np.nan)
print("energy score against five, %:", {nm: rat(es[nm], es["five"]) for nm in arms if nm != "five"})
# join
ylm = np.where(np.isfinite(yl), yl, np.nan)
for nm in arms:
    x = arms[nm]; low = np.broadcast_to(ylm[:, :, None], (N, 2, n, nl)) + (noise if nm == "joint_n" else 0); at = lambda h, X_, L_: X_[..., h - 36] if h >= 36 else L_[..., h - 24]; out = []
    for c in (0, 1):
        o = [np.nanmedian(np.abs(at(h - 2, x, low) - 2 * at(h, x, low) + at(h + 2, x, low))[:, c]) / np.nanmedian(np.abs(at(h - 2, yh, yl) - 2 * at(h, yh, yl) + at(h + 2, yh, yl))[:, c]) for h in (32, 34, 36, 38, 44, 54)]
        cc = lambda p, q: (lambda k_: np.corrcoef(p[k_], q[k_])[0, 1])(np.isfinite(p) & np.isfinite(q)); s1 = cc((at(34, x, low) - at(30, x, low))[:, c].ravel(), (at(38, x, low) - at(34, x, low))[:, c].ravel()); s0 = cc((at(34, yh, yl) - at(30, yh, yl))[:, c], (at(38, yh, yl) - at(34, yh, yl))[:, c])
        out.append("uv"[c] + " roughness drawn/seen at 32/34/36/38/44/54 km " + " ".join(f"{v:.2f}" for v in o) + f", step link 30-34 with 34-38 drawn {s1:.2f} seen {s0:.2f}")
    print("join", nm, "|", " | ".join(out))
ys = np.hypot(*np.moveaxis(yh[..., 1:] - yh[..., :-1], 1, 0))
for z0, z1 in ((36, 40), (40, 52), (52, 64)):
    g = (hi[:-1] >= z0) & (hi[:-1] < z1); y = ys[:, g]; y = y[np.isfinite(y)]
    print(f"{z0}-{z1} km 1 km vector step drawn/seen 50/90/99/99.9 %:", {nm: " ".join(f"{np.quantile(np.hypot(*np.moveaxis(x[..., 1:] - x[..., :-1], 1, 0))[..., g], q)/np.quantile(y, q):.2f}" for q in (.5, .9, .99, .999)) for nm, x in arms.items()})
