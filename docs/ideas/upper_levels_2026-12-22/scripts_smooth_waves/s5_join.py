"""S5 the join at 34-38 km. usage: s5_join.py <gs dir> <sw dir> <folder with s34_rows.npz>
Rocket winds on 1 km levels from 20 km (|lat| >= 15, 1969-88), thinned to 2 km. Members: 600 real balloon tops 1991-2021 (stations never trained on, |lat| 15-70),
strat_v2_fit2021, 30 members each, fed into F1a as the chain does; heights above ground = heights (stations below 500 m only). O3 from the bundle, ln p at
34 km from SABER rows of the same month and latitude.
D2(z) = X(z-2) - 2 X(z) + X(z+2) removes the smooth wind. Rocket noise (1.5 m/s at 36-40 km, s1b) is taken out of the size: 6 n^2.
 served     34 km member + fresh F1a noise from 36 km (today)          sheet2     fresh five-number smooth part + SABER wave, from 36 km
 joined     same smooth + wave law over 24-76 km; the part above 34 km is drawn GIVEN the member's own departure at 28-34 km (F1a mean from the mean column)
RULES (before the run): no jump = size of D2 at 34 and 36 km, each divided by the mean size at 30 and 40 km, within 15 % of the rockets' ratio, u and v.
Connected = correlation of D2 at 32 and 38 km (no shared level) within .1 of the rockets'. Size: D2 at 28-32 km of the 18-34 km members against rockets."""
import contextlib, io
os_env = __import__("os").environ; os_env["S34"] = __import__("os").path.abspath(__import__("sys").argv[3])
from sw import *
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts_strat_18_34")); import lib as sl
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts_upper_34_80")); import common as cm
from w1_wind import layer
rng = np.random.default_rng(5); P = np.load(os.path.join(SW, "prof.npz"))["P"]; gz = np.arange(26, 47, 2); W_s2 = np.load(os.path.join(SW, "sheet2.npz"))["W_s2"]
g = al >= 15; Rk = {c: P[g, i][:, gz - 20].astype(float) for i, c in ((0, "u"), (1, "v"))}
M_ = sl.M; pool = np.flatnonzero((M_["grp"] == 2) & (np.abs(M_["lat"]) >= 15) & (np.abs(M_["lat"]) < 70) & (M_["elev"] < 500) & (M_["yr"] <= 2021)); i0 = np.sort(rng.choice(pool, 1500, False)); Xs, _ = sl.xy(i0); ok = np.isfinite(Xs).all(1); i0, Xs = i0[ok][:600], Xs[ok][:600]; n, M = len(i0), 30
mu, sd = sl.EXT.predict(Xs); ne = len(sl.EXT_M); y = mu[:, None] + sd[:, None] * (rng.standard_normal((n, M, 3 * ne)) @ sl.EXT.L.T); top = {v: sl.get(v, i0, sl.IC)[:, -1] for v in sl.VARS}; hb = np.r_[18000., sl.EXT_M]
z9 = uf.Z[uf.IN_K]; low = {v: np.apply_along_axis(lambda a: np.interp(z9, hb, a), 2, np.concatenate([np.zeros((n, M, 1)), y[..., j * ne:(j + 1) * ne]], 2)) + top[v][:, None, None] for j, v in enumerate(sl.VARS)}
B = uf.load(); sb = cm.load("saber", 2020, 2020); lat, lon, mo = M_["lat"][i0], M_["lon"][i0], M_["mo"][i0] - 1; hr = __import__("pandas").DatetimeIndex(M_["time"][i0]).hour.to_numpy().astype(float); lp = np.array([np.median(x) if len(x) else np.median(sb["X"][:, 4, uf.K34]) for x in (sb["X"][(sb["month"] == mo[q]) & (np.abs(sb["lat"] - lat[q]) < 7), 4, uf.K34] for q in range(n))])
def chain(l3, m):
    X = np.zeros((n * m, 5, 30), "f4"); [X.__setitem__((slice(None), j, slice(0, 9)), l3[v].reshape(n * m, 9)) for j, v in ((0, "T"), (1, "u"), (2, "v"))]; X[:, 3, :9] = np.repeat(np.stack([uf.o3_column(B, lat[q], lon[q], mo[q], hr[q]) for q in range(n)]), m, 0); X[:, 4, uf.K34] = np.repeat(lp, m)
    d = dict(X=X, lat=np.repeat(lat, m), lon=np.repeat((lon + 180) % 360 - 180, m), month=np.repeat(mo, m).astype(int), doy=np.repeat(M_["doy"][i0], m).astype(float), hour=np.repeat(hr, m)); _, a, s = uf.predict(B, d); L = np.stack([layer(d, c, X[:, i, 8])[0] for i, c in ((1, "u"), (2, "v"))], 1); return a.reshape(n, m, 3, 21), s.reshape(n, m, 3, 21), L.reshape(n, m, 2, 21)
F, S, L = chain(low, M); lm = {v: low[v].mean(1, keepdims=True) for v in sl.VARS}; F0, S0, L0 = chain(lm, 1); ch = lambda C: np.linalg.cholesky(C + 1e-6 * np.eye(len(C))).T
MEM = {}
zlow = np.arange(28, 35, 2); zall = np.r_[zlow, zk]; DA = np.abs(zall[:, None] - zall[None]); a_, L_ = 0, 0
pT = np.load(os.path.join(SW, "sheet2.npz"))["pT"]
for i, c in ((1, "u"), (2, "v")):
    b9 = low[c][:, :, 4:9]                                             # 26..34 km
    e6 = lambda: rng.standard_normal((n, M, 21)) @ ch(R6)
    MEM["served", c] = np.concatenate([b9, (.5 * F[:, :, i] + .5 * L[:, :, i - 1] + .5 * S[:, :, i] * e6() * 1.4 if i == 1 else L[:, :, 1] + S[:, :, i] * e6())[:, :, :6]], 2)
    fd = dict(F=F.mean(1), L=L.mean(1), S=np.sqrt((S ** 2).mean(1)), Xm=np.stack([low[v].mean(1) for v in ("T", "u", "v")], 1)); s5 = g1.sdv(g1.feat(fd, i), B5[i]); R = shape(*RS[i][:2])
    MEM["sheet2", c] = np.concatenate([b9, (mean(dict(F=F.reshape(-1, 3, 21), L=L.reshape(-1, 2, 21)), i).reshape(n, M, 21) + s5[:, None] * (rng.standard_normal((n, M, 21)) @ ch(R)) + rng.standard_normal((n, M, 21)) @ ch(W_s2))[:, :, :6]], 2)
    eb = low[c][:, :, 5:9] - lm[c][:, :, 5:9]; sb_ = eb.std(1); wA = np.sqrt(np.diag(W_s2)); wz = np.r_[wA[0] * np.exp(np.log(wA[7] / wA[0]) / 14 * (zlow - 36)), wA]; Wa = wz[:, None] * wz[None] * np.exp(-DA / np.exp(pT[2])); Ra = RS[i][0] + (1 - RS[i][0]) * np.exp(-.5 * (DA / RS[i][1]) ** 2); up = np.zeros((n, M, 21)); m0 = mean(dict(F=F0[:, 0], L=L0[:, 0]), i)
    for q in range(n):
        st_ = np.r_[np.sqrt(np.maximum(sb_[q] ** 2 - wz[:4] ** 2, .3 * sb_[q] ** 2)), s5[q]]; C = st_[:, None] * st_[None] * Ra + Wa + .05 * np.eye(25); G_ = C[4:, :4] @ np.linalg.inv(C[:4, :4]); up[q] = m0[q] + eb[q] @ G_.T + rng.standard_normal((M, 21)) @ ch(C[4:, 4:] - G_ @ C[:4, 4:])
    MEM["joined", c] = np.concatenate([b9, up[:, :, :6]], 2)
rb = lambda x: 1.4826 * np.nanmedian(np.abs(x - np.nanmedian(x, 0)), 0); D = lambda x: x[..., 2:] - 2 * x[..., 1:-1] + x[..., :-2]; zc = gz[1:-1]; nn = np.interp(gz, [26, 40, 50], [1.5, 1.5, 2.]); print("centres km", zc.tolist(), "| members", n, "x", M)
def corr(x, a, b): p, q = x[:, list(zc).index(a)], x[:, list(zc).index(b)]; k = np.isfinite(p) & np.isfinite(q); from_ = np.clip(p[k], -5 * rb(p), 5 * rb(p)), np.clip(q[k], -5 * rb(q), 5 * rb(q)); return np.corrcoef(*from_)[0, 1]
def out(nm, d, nse):
    s = rb(d); s = np.sqrt(np.maximum(s ** 2 - nse, .01)); w = lambda z: s[list(zc).index(z)]; ref = (w(30) + w(40)) / 2; print("  %-8s D2 sd m/s" % nm, " ".join("%5.2f" % v for v in s), "| 34 and 36 km over mean(30, 40): %.2f %.2f" % (w(34) / ref, w(36) / ref), "| corr D2 32-38 km %.3f, 30-36 %.3f, 28-34 %.3f, 38-44 %.3f" % (corr(d, 32, 38), corr(d, 30, 36), corr(d, 28, 34), corr(d, 38, 44)))
for i, c in ((1, "u"), (2, "v")):
    print(c); d = D(Rk[c]); print("  rows", int(np.isfinite(d[:, 0]).sum()), int(np.isfinite(d[:, 4]).sum())); out("rockets", d, 4 * nn[1:-1] ** 2 + nn[:-2] ** 2 + nn[2:] ** 2); win_ = d[(np.cos(2 * np.pi * (r["doy"][g] - 15) / 365.25) * np.sign(r["lat"][g])) > .3]; out("  winter", win_, 6 * nn[1:-1] ** 2)
    for nm in ("served", "sheet2", "joined"): out(nm, D(MEM[nm, c]).reshape(n * M, -1), 0.)
