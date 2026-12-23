"""Part 1, joint checks: shipped net strat_v2_fit2021 (one copula and the 3-class matrices), one draw per balloon, against the balloon itself.
Rows: grp 2 (comparison stations 1991-2021) complete 19-30 km, and grp 1 (2021). Flag rule written first:
an issue = member/balloon ratio outside 0.85-1.15 for a spread or extreme, or a correlation off by > 0.15, or a member rate of impossible layers > 2 x balloon and > 0.1 %."""
from lib import *
C3 = np.load("docs/ideas/deep_research_2026-12-21/scripts_upper_air/copula_sd3.npz"); print("copula_sd3 keys", {k: C3[k].shape for k in C3.files})
R = np.random.default_rng(0); Ls = [C3[k] for k in C3.files if C3[k].ndim == 2 and C3[k].shape == (42, 42)]
if not Ls: Ls = list(next(C3[k] for k in C3.files if C3[k].ndim == 3))
EDGE = (1.208, 1.538); sel = [v * E + k for v in range(3) for k in range(E) if 24000 <= EXT_M[k] <= 32000]
i = np.flatnonzero((M["grp"] == 1) | (M["grp"] == 2)); i = i[M["yr"][i] <= 2021]; X, Y = xy(i); n1 = list(range(12)); full = np.isfinite(Y[:, n1 + [E + k for k in n1] + [2 * E + k for k in n1]]).all(1); i, X, Y = i[full], X[full], Y[full]
mu, sd = EXT.predict(X); z = R.standard_normal(mu.shape); d1 = mu + sd * (z @ EXT.L.T)
def cls(s):
    for nm, a in (("all", s), ("u v T 24-32", s[:, sel])):
        m = np.log(a).mean(1); yield nm, m
for nm, m in cls(sd): print("class score", nm, "tercile edges", np.round(np.quantile(m, [1/3, 2/3]), 3), "vs", EDGE)
m = np.log(sd[:, sel]).mean(1); c = np.digitize(m, EDGE); print("class share", np.bincount(c, minlength=3) / len(c)); d3 = np.empty_like(d1)
for k in range(3): d3[c == k] = mu[c == k] + sd[c == k] * (z[c == k] @ Ls[k].T)
top = {v: get(v, i, [IC[2]])[:, 0] for v in VARS}; lat = M["lat"][i]; g = M["grp"][i]
def prof(Q, v): a = VARS.index(v) * E; return np.c_[np.zeros(len(Q)), Q[:, a:a + 12]] + top[v][:, None]     # 18..30 km, 1 km
P = {n: {v: prof(q, v) for v in VARS} for n, q in (("balloon", Y), ("shipped", d1), ("3-class", d3))}
GR = {"tropics <15": np.abs(lat) < 15, "15-45": (np.abs(lat) >= 15) & (np.abs(lat) < 45), "45-60": (np.abs(lat) >= 45) & (np.abs(lat) < 60), "60+": np.abs(lat) >= 60}
def line(name, f):
    for b, q in GR.items():
        o = [f({v: P[n][v][q & (g == 2)] for v in VARS}) for n in P]; print(f"{name:34s} {b:12s} balloon {o[0]:8.3f}  shipped {o[1]:8.3f} ({o[1]/o[0] if o[0] else np.nan:5.2f})  3-class {o[2]:8.3f} ({o[2]/o[0] if o[0] else np.nan:5.2f})")
dv = lambda p: np.hypot(np.diff(p["u"]), np.diff(p["v"])); dT = lambda p: np.diff(p["T"]); d2 = lambda a: np.diff(a, 2, axis=1)
line("vector shear /km median", lambda p: np.median(dv(p))); line("vector shear /km 99 %", lambda p: np.quantile(dv(p), .99)); line("vector shear /km 99.9 %", lambda p: np.quantile(dv(p), .999)); line("largest shear in profile, mean", lambda p: dv(p).max(1).mean())
line("dT/dz 0.1 % (K/km)", lambda p: np.quantile(dT(p), .001)); line("dT/dz 1 %", lambda p: np.quantile(dT(p), .01)); line("dT/dz 99 %", lambda p: np.quantile(dT(p), .99)); line("layers colder than -9.8 K/km, %", lambda p: 100 * (dT(p) < -9.8).mean())
line("roughness u (rms 2nd diff) 24-30", lambda p: d2(p["u"][:, 6:]).std()); line("roughness T 24-30", lambda p: d2(p["T"][:, 6:]).std()); line("roughness u 18-24", lambda p: d2(p["u"][:, :7]).std()); line("roughness T 18-24", lambda p: d2(p["T"][:, :7]).std())
def ri(p):
    N2 = 9.81 / (.5 * (p["T"][:, 1:] + p["T"][:, :-1])) * (dT(p) / 1000 + .0098); return 100 * (N2 / np.maximum(dv(p) / 1000, 1e-6) ** 2 < 1).mean()
line("layers with Ri < 1 (1 km), %", ri)
print("\nresidual correlations (balloon or draw minus mean, over sd), by band; balloon / shipped / 3-class")
Rz = {"balloon": (Y - mu) / sd, "shipped": (d1 - mu) / sd, "3-class": (d3 - mu) / sd}; j = lambda v, h: VARS.index(v) * E + int(np.flatnonzero(EXT_M == h)[0])
for nm, a, b in (("u25-T25", ("u", 25000), ("T", 25000)), ("u27-T25", ("u", 27000), ("T", 25000)), ("u25-T27", ("u", 25000), ("T", 27000)), ("u25-v25", ("u", 25000), ("v", 25000)), ("v25-T25", ("v", 25000), ("T", 25000)), ("u20-u25", ("u", 20000), ("u", 25000)), ("u25-u30", ("u", 25000), ("u", 30000)), ("T20-T25", ("T", 20000), ("T", 25000)), ("T25-T30", ("T", 25000), ("T", 30000))):
    print(f"{nm:9s}", " | ".join(f"{q} " + "/".join(f"{np.corrcoef(Rz[n][m & (g == 2), j(*a)], Rz[n][m & (g == 2), j(*b)])[0, 1]:+.2f}" for n in Rz) for q, m in GR.items()))
S, N = lat < -45, lat > 45; mo = M["mo"][i]; W = (N & np.isin(mo, (12, 1, 2)))
print("u25-T25 / v25-T25 NH winter >45N by |days since warming| 0-30 vs none:", [f"{np.corrcoef(Rz['balloon'][q, j(a, 25000)], Rz['balloon'][q, j('T', 25000)])[0,1]:+.2f}" for q in (W & (dssw(i) >= 0) & (dssw(i) < 30), W & (np.abs(dssw(i)) > 60)) for a in ("u", "v")])
print("\nvertical wave spectrum of residuals 19-30 km (power by wavelength 11, 5.5, 3.7, 2.75, 2.2 km), 3-class / balloon")
for v in VARS:
    for q, m in GR.items():
        s = []
        for n, Q in (("balloon", Y), ("shipped", d1), ("3-class", d3)):
            r = (Q - mu)[m & (g == 2), VARS.index(v) * E:VARS.index(v) * E + 12]; r = r - r.mean(0); x = np.arange(12) - 5.5; r = r - r.mean(1, keepdims=True) - ((r @ x) / (x @ x))[:, None] * x; s.append((np.abs(np.fft.rfft(r * np.hanning(12), axis=1)) ** 2).mean(0)[1:6])
        print(v, f"{q:12s} shipped", np.round(s[1] / s[0], 2), " 3-class", np.round(s[2] / s[0], 2))
print("\nT outliers at 32-34 km, tropics: |z| > 5 share, %, by grp"); 
i2 = np.flatnonzero((np.abs(M["lat"]) < 15) & (M["yr"] <= 2021) & (M["grp"] > 0)); X, Y2 = xy(i2); m2, s2 = EXT.predict(X); zz = (Y2 - m2) / s2; cT = cols("T", "32-34")
for gg in (1, 2):
    q = M["grp"][i2] == gg; a = zz[q][:, cT]; bad = (np.abs(a) > 5).any(1); st = M["st"][i2][q][bad]; k, cn = np.unique(st, return_counts=True); o = np.argsort(-cn)[:4]; r = (Y2 - m2)[q][:, cT]; ok = np.abs(a) <= 5
    print("grp", gg, f"{100*np.nanmean(np.abs(a[np.isfinite(a)]) > 5):.2f}", "stations with bad rows", len(k), "top 4 hold", f"{cn[o].sum()}/{bad.sum()}", "| rms z all", f"{np.sqrt(np.nanmean(a**2)):.2f}", "without |z|>5", f"{np.sqrt(np.mean(a[ok]**2)):.2f}", "bias K without", f"{np.mean(r[ok]):+.2f}")
