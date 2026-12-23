"""Detail layer of w7_detail_season.py, repeated with proper members. w6/w7 took the second row of rocket_served2.npz u,v for a spread; it is the F1a MEAN wind, so their numbers do not count.
Set-up, members and noise = w9_fair.py. New arms: 'fline' = five on the 2 km levels, straight line between; 'fdet' = fline + random part at odd heights (belt x season sizes and patch factor from the other stations' rockets).
RULE of w6/w7 (unchanged, fdet against fline, 40-64 km, noisy decides): R1 1 km step CRPS >= 5 % lower for u and v, CI below 0; R2 odd-height CRPS not worse by > .5 %; R3 observed mid-layer |r| 50/90/99 % over drawn within .8-1.25; R4 levels unchanged by construction.
Usage: w10_detail_fair.py <rocket.npz> <rocket_served2.npz> <upper_wind_spread.npz> <noisy|clean>"""
import sys, numpy as np
import os
R, V, B = (dict(np.load(p, allow_pickle=True)) for p in sys.argv[1:4]); rng = np.random.default_rng(0); sys.path.insert(0, "../../../..")
sys.path[:0] = [os.path.abspath("../scripts_upper_34_80"), os.path.abspath("../../../..")]; os.chdir("../../../..")
from w2_noisy import eps as eps_, S0, S1, B0
from w1_wind import layer
from tempest.output import upper_f1a as uf
NOISY = sys.argv[4] == "noisy"
G = R["Z"].astype(int); gi = lambda hs: [int(np.where(G == h)[0][0]) for h in hs]
lo, hi = np.arange(28, 35, 2), np.arange(36, 65); nl, nh = len(lo), len(hi); n = 24
st, lat = R["station"].astype(str), R["lat"].astype(float); t_ = R["t"]; dy = t_.astype("M8[D]"); yy = t_.astype("M8[Y]").astype(int) + 1970
do = (dy - t_.astype("M8[Y]").astype("M8[D]")).astype(int); hr = (t_ - dy.astype("M8[m]")).astype(int); A = {}
for i in range(len(st)): A.setdefault((st[i], yy[i], do[i], hr[i]), []).append(i)
sv = V["st"].astype(str); idx = np.array([(lambda c: c[0] if len(c) == 1 else -1)(A.get((sv[j], int(V["year"][j]), int(round(V["doy"][j])), int(round(V["hour"][j] * 60))), [])) for j in range(len(sv))])
J = np.where((idx >= 0) & (R["wsen"].astype(str)[np.maximum(idx, 0)] != "051"))[0]; J = np.sort(rng.permutation(J)[:9000]); K = idx[J]; print("flights", len(J))
zo = uf.geometric(uf.Z)[uf.OUT_K] / 1000.; f = lambda a: np.apply_along_axis(lambda y: np.interp(hi, zo, y), -1, a)
N = len(J); X0 = np.zeros((N, 5, uf.Z.size)); X0[:, :, :9] = V["X"][J]; X0[:, 4] = V["X"][J][:, 4, :1]
dd0 = dict(lat=V["lat"][J], lon=V["lon"][J], month=V["month"][J].astype(int), year=V["year"][J], doy=V["doy"][J], hour=V["hour"][J].astype(float))
def chain(X):
    _, m, s = uf.predict(B0, dict(dd0, X=X)); L = [layer(dd0, c, X[:, i, 8])[0] for i, c in ((1, "u"), (2, "v"))]
    return f(np.stack([.5 * m[:, 1] + .5 * L[0], L[1]], 1)), f(np.stack([.5 * s[:, 1], 0 * L[1]], 1))
mu, _ = chain(X0); com = {c: eps_(rng, N) for c in "tuv"}; rr = np.linspace(0, 1, 9); MU, SD, LOW = np.empty((N, 2, n, nh)), np.empty((N, 2, n, nh)), np.empty((N, 2, n, nl))
for m_ in range(n):
    X = X0.copy()
    if NOISY:
        for i, c in ((0, "t"), (1, "u"), (2, "v")): X[:, i, :9] += (com[c] + eps_(rng, N)) * (S0[c] + (S1[c] - S0[c]) * rr)
    MU[:, :, m_], SD[:, :, m_] = chain(X); LOW[:, :, m_] = X[:, 1:3, 5:9]
print("inputs", sys.argv[4], "| served member sd at 36/50/64 km", MU.std(2).mean(0)[:, [0, 14, 28]].round(1).tolist())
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
base = smooth(rng, 6., (N, 2, n), hi.astype(float)); served = MU + SD * base
z4 = np.digitize(la, B["zone_edges"]); c16 = z4 * 4 + ((ms + 1) % 12) // 3; zt = B["z_m"] / 1000.; five = served.copy()
for q, key in enumerate(("u_const", "v")):
    e = rng.standard_normal((N, n, len(zt))) @ B["chol_" + "uv"[q]].astype(float).T; e = np.apply_along_axis(lambda y: np.interp(hi, zt, y), -1, e)
    five[:, q] += e * np.stack([np.interp(hi, zt, B[key][c]) for c in c16])[:, None] * np.clip((hi - 34.) * 1000 / float(B["ramp_m"]), 0, 1)
joint = np.empty_like(served)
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
        A1 = (LOW - MU[..., :1])[te].transpose(0, 2, 1, 3).reshape(len(te), n, -1) - mm[iL]; eps = (rng.standard_normal((len(te), n, 2 * nh)) @ Lq.T) * np.sqrt(rng.choice(k2, (len(te), n, 1)))
        joint[te] = MU[te] + (A1 @ H.T + eps).reshape(len(te), n, 2, nh).transpose(0, 2, 1, 3)
def crps(x, y): x = np.sort(x, 2); w = 2 * np.arange(1, n + 1) - n - 1; return np.abs(x - y[:, :, None]).mean(2) - (x * w[None, None, :, None]).sum(2) / (n * (n - 1))
blk = np.unique(np.array([f"{p}{q}" for p, q in zip(s_, mon)]), return_inverse=True)[1]; nb = blk.max() + 1; wB = rng.multinomial(nb, np.full(nb, 1 / nb), 1000)
def rat(a_, b_):
    q = np.isfinite(a_) & np.isfinite(b_); f_ = lambda v: np.bincount(blk, np.where(q, v, 0).reshape(N, -1).sum(1), nb); A_, B_ = f_(a_), f_(b_); t = (wB @ A_) / (wB @ B_) - 1
    return f"{100*(A_.sum()/B_.sum()-1):6.2f} [{100*np.quantile(t,.025):6.2f},{100*np.quantile(t,.975):6.2f}]"
ze = hi[1:-1:2]; ev = np.arange(0, nh, 2); q_tab = np.linspace(0, 1.2, 25); z00 = np.random.default_rng(1).standard_normal((2, 400000)); q_rat = [np.quantile(x, .99) / np.quantile(x, .5) for x in (np.abs(z00[0]) * np.exp(g * z00[1]) for g in q_tab)]
mido = yh[..., 1:-1:2] - (yh[..., 0:-2:2] + yh[..., 2::2]) / 2; fline = five.copy(); fline[..., 1:-1:2] = (five[..., 0:-2:2] + five[..., 2::2]) / 2; det = np.zeros((N, 2, n, len(ze)))
for k in range(5):
    s = np.zeros((9, len(ze))); rt = []
    for c in range(9):
        x = np.abs(mido[(fo != k) & (ce == c)])
        for i in range(len(ze)):
            v = x[..., max(i - 1, 0):i + 2]; v = v[np.isfinite(v)]; s[c, i] = np.quantile(v, .5) / .6745; rt.append(np.quantile(v, .99) / np.quantile(v, .5))
    sg = float(np.interp(np.mean(rt), q_rat, q_tab)); te = fo == k; g_ = rng.standard_normal((2, te.sum(), 2, n, len(ze))); det[te] = s[ce[te]][:, None, None] * np.exp(sg * g_[0]) * g_[1]
fdet = fline.copy(); fdet[..., 1:-1:2] += det
arms = {"served": served, "five": five, "joint": joint, "fline": fline, "fdet": fdet}
for z0, z1 in ((36, 40), (40, 52), (52, 64), (40, 64)):
    o = np.where((ze > z0) & (ze < z1))[0]; h0 = 2 * o
    for c in (0, 1):
        st_ = {m: (crps(x[..., h0 + 1] - x[..., h0], yh[..., h0 + 1] - yh[..., h0])[:, c] + crps(x[..., h0 + 2] - x[..., h0 + 1], yh[..., h0 + 2] - yh[..., h0 + 1])[:, c]) for m, x in arms.items() if m in ("fline", "fdet", "joint")}
        od = {m: crps(arms[m][..., h0 + 1], yh[..., h0 + 1])[:, c] for m in ("fline", "fdet", "joint")}
        a_, b_ = np.abs(mido[:, c][:, o]).ravel(), np.abs(det[:, c][..., o]).ravel(); a_ = a_[np.isfinite(a_)]
        print(f"DETAIL {z0}-{z1} {'uv'[c]}: step 1 fdet/fline {rat(st_['fdet'], st_['fline'])} joint/fdet {rat(st_['joint'], st_['fdet'])} | odd height fdet/fline {rat(od['fdet'], od['fline'])} joint/fdet {rat(od['joint'], od['fdet'])} | seen/drawn |r| 50/90/99 %", " ".join(f"{np.quantile(a_, q) / np.quantile(b_, q):.2f}" for q in (.5, .9, .99)))
for z0, z1 in ((36, 40), (40, 64), (40, 52), (52, 64)):
    for dz in (0, 1, 2, 5):
        if dz >= z1 - z0: continue
        g = np.where((hi >= z0) & (hi + dz <= z1))[0]; dd = (lambda x: x[..., g + dz] - x[..., g]) if dz else (lambda x: x[..., g]); y = dd(yh); sc = {}; cv = {}
        for nm, x in arms.items():
            x = dd(x); sc[nm] = crps(x, y); q0, q1 = np.quantile(x, [.05, .95], 2); ok = np.isfinite(y); cv[nm] = [(((y >= q0) & (y <= q1))[:, c][ok[:, c]]).mean() for c in (0, 1)]
        print(f"{z0}-{z1} km", "wind   " if dz == 0 else f"step {dz}", " | ".join(f"{c}: " + "  ".join(f"{nm} {rat(sc[nm][:, q], sc['five'][:, q])} %" for nm in ("served", "joint", "fline", "fdet")) for q, c in enumerate("uv")), "| both", rat(sc["joint"], sc["five"]), "| 90 % range", {nm: [round(float(v), 2) for v in cv[nm]] for nm in arms})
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
    x = arms[nm]; low = LOW; at = lambda h, X_, L_: X_[..., h - 36] if h >= 36 else L_[..., (h - 28) // 2]; out = []
    for c in (0, 1):
        o = [np.nanmedian(np.abs(at(h - 2, x, low) - 2 * at(h, x, low) + at(h + 2, x, low))[:, c]) / np.nanmedian(np.abs(at(h - 2, yh, yl) - 2 * at(h, yh, yl) + at(h + 2, yh, yl))[:, c]) for h in (32, 34, 36, 38, 44, 54)]
        cc = lambda p, q: (lambda k_: np.corrcoef(p[k_], q[k_])[0, 1])(np.isfinite(p) & np.isfinite(q)); s1 = cc((at(34, x, low) - at(30, x, low))[:, c].ravel(), (at(38, x, low) - at(34, x, low))[:, c].ravel()); s0 = cc((at(34, yh, yl) - at(30, yh, yl))[:, c], (at(38, yh, yl) - at(34, yh, yl))[:, c])
        out.append("uv"[c] + " roughness drawn/seen at 32/34/36/38/44/54 km " + " ".join(f"{v:.2f}" for v in o) + f", step link 30-34 with 34-38 drawn {s1:.2f} seen {s0:.2f}")
    print("join", nm, "|", " | ".join(out))
ys = np.hypot(*np.moveaxis(yh[..., 1:] - yh[..., :-1], 1, 0))
for z0, z1 in ((36, 40), (40, 52), (52, 64)):
    g = (hi[:-1] >= z0) & (hi[:-1] < z1); y = ys[:, g]; y = y[np.isfinite(y)]
    print(f"{z0}-{z1} km 1 km vector step drawn/seen 50/90/99/99.9 %:", {nm: " ".join(f"{np.quantile(np.hypot(*np.moveaxis(x[..., 1:] - x[..., :-1], 1, 0))[..., g], q)/np.quantile(y, q):.2f}" for q in (.5, .9, .99, .999)) for nm, x in arms.items()})
