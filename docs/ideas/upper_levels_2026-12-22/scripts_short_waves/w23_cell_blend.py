"""s1.194: joint_wind_v5 (cells blended after they answer) against v3's blend of covariances, both with the blended weights the tool uses, on stations left out (bundles refit per fold as in w13 / w18, v mean of s1.192).
'hard' = the nearest cell only (what w13 / w17 scored; not servable, it jumps at borders).
RULE (set before): (1) step per .2 deg of latitude <= .5 m/s and per day of the year <= .5 m/s, conditional mean with low winds up to +-10 m/s off, tide included, 85 S-85 N, all months; (2) u and v 36-70 km each not worse than the covariance blend (upper end <= +.5 %);
(3) 90 % range 40-66 km .80-.90; (4) 1 km and 2 km steps not worse than +.5 %; (5) roughness at 40-62 km within .05 of the covariance blend or nearer 1; 99 % level of the 1 km vector step within 5 % of it.
First run (w23_cell_blend_first.log): one random draw per arm, u upper end +.71 % (missed (2)), all else met. Now 8 draws per arm averaged (same rule), and the noise through symmetric roots.
Usage: SPIKE=1 LAG=1 w23_cell_blend.py <rocket.npz> <rocket_served2.npz> <upper_wind_spread.npz> noisy"""
import os, sys, numpy as np
H0 = os.getcwd(); sys.path[:0] = [H0]; import tide_v, joint_wind_v3 as J3, joint_wind_v5 as J5; TB = dict(np.load("tide_v.npz")); B4 = dict(np.load("joint_wind_v4.npz")); sys.argv = sys.argv[:5] + ["-"]
# (1) steps
pre = J5.parts(B4); C4 = B4["C"].astype(float); zz = np.arange(36, 78) * 1e3; an = np.array([[u] * 4 + [v] * 4 for u in (-10., 0, 10) for v in (-10., 0, 10)]); an = np.r_[an, [[-10, -3, 3, 10] + [0] * 4, [0] * 4 + [-10, -3, 3, 10]]]
def m5(la, d): w = J3.weights(la, d); return np.einsum("tk,khl,akl->tah", w, pre[0], an[:, None] - B4["mm"][:, J3.IL])
def m3(la, d):
    o = []
    for wj in J3.weights(la, d): C = np.tensordot(wj, C4, 1); o.append((an - wj @ B4["mm"][:, J3.IL]) @ np.linalg.solve(C[np.ix_(J3.IL, J3.IL)] + np.eye(8), C[np.ix_(J3.IL, J3.IH)]))
    return np.array(o)
LA = np.arange(-85, 85.01, .2); DD = np.arange(5, 365, 15.); tide = lambda la, d: np.stack([np.r_[np.zeros(42), .75 * tide_v.part(TB, a, 0, q, 14, zz)] for a, q in zip(la, d)])[:, None]
for nm, f in (("covariance blend (v3 form)", m3), ("cells blended after (v5)", m5)):
    s = [(np.abs(np.diff(f(LA, np.full(LA.size, d)) + T, axis=0)).max((1, 2)), np.abs(np.diff(T, axis=0)).max()) for d in DD for T in [tide(LA, np.full(LA.size, d))]]; a = np.array([x[0] for x in s]); i = np.unravel_index(a.argmax(), a.shape)
    dy = np.arange(0, 366.); q = max(np.abs(np.diff(f(np.full(366, l), dy) + tide(np.full(366, l), dy), axis=0)).max() for l in range(-85, 86, 10)); print(f"{nm}: largest step per .2 deg {a.max():.2f} m/s at lat {LA[i[1]]:.1f} day {DD[i[0]]:.0f} (tide alone {max(x[1] for x in s):.2f}) | per day {q:.2f}")
class R0:  # the same random numbers everywhere: does one seed change smoothly?
    def __init__(s): s.r = np.random.default_rng(3)
    def __getattr__(s, k): return getattr(s.r, k)
one = lambda M, la: np.array([M.draw(B4, np.array([l]), np.array([15.]), np.zeros((1, 2, 24, 42)), np.zeros((1, 2, 24)), np.zeros((1, 2, 24, 4)), R0())[0] for l in la])
for nm, M in (("v3", J3), ("v5", J5)): x = np.abs(np.diff(one(M, np.arange(20, 60, .2)), axis=0)); print(nm, "one seed, single members, change per .2 deg: median", np.median(x).round(3), "99.9 %", np.quantile(x, .999).round(2), "largest", x.max().round(2))
# (2)-(5)
src = open("w13_top.py", encoding="utf8").read().split("wf = np.clip((68. - hi)")[0]
def put(a, b):
    global src; assert src.count(a) == 1, a; src = src.replace(a, b)
put("f(np.stack([.5 * m[:, 1] + .5 * L[0], L[1]], 1))", "f(np.stack([.5 * m[:, 1] + .5 * L[0], .75 * (L[1] + WT) + .25 * m[:, 2]], 1))")
put("mu, _ = chain(X0)", """ZG = uf.geometric(uf.Z)[uf.OUT_K]; WT = np.stack([tide_v.part(TB, float(a), float(o), float(q), float(h), ZG) for a, o, q, h in zip(dd0["lat"], dd0["lon"], dd0["doy"], dd0["hour"])])
mu, _ = chain(X0)""")
put("joint = np.empty_like(served);", "AR = {(q, i): np.empty_like(served) for q in ('cov', 'cell') for i in range(8)}; joint = np.empty_like(served);")
put("    if k < 5: pass\n", """    if k < 5:
        t5 = np.where(fo == k)[0]
        for q, M in (('cov', J3), ('cell', J5)): 
            for i in range(8): AR[q, i][t5] = M.draw(bun, lat[K][t5], dd0['doy'][t5], MU[t5], MU[t5][..., 0], LOW[t5], np.random.default_rng([7, k, i]))
""")
exec(compile(src, "w13_top.py", "exec")); os.chdir(H0)
def crps(x, y): x = np.sort(x, 2); w = 2 * np.arange(1, n + 1) - n - 1; return np.abs(x - y[:, :, None]).mean(2) - (x * w[None, None, :, None]).sum(2) / (n * (n - 1))
blk = np.unique(np.array([f"{p}{q}" for p, q in zip(s_, mon)]), return_inverse=True)[1]; nb = blk.max() + 1; wB = np.random.default_rng(1).multinomial(nb, np.full(nb, 1 / nb), 1000)
def rat(a_, b_, m=None):
    q = np.isfinite(a_) & np.isfinite(b_); q &= True if m is None else m[:, None]; f_ = lambda v: np.bincount(blk, np.where(q, v, 0).sum(1), nb); A_, B_ = f_(a_), f_(b_); t = (wB @ A_) / (wB @ B_) - 1
    return f"{100*(A_.sum()/B_.sum()-1):6.2f} [{100*np.quantile(t,.025):5.2f},{100*np.quantile(t,.975):5.2f}]"
g = (hi >= 36) & (hi <= 70); S = {}
for (q, i), x in AR.items():
    for dz in (0, 1, 2): dd = (lambda a: a[..., dz:] - a[..., :-dz]) if dz else (lambda a: a); S[q, dz] = S.get((q, dz), 0) + crps(dd(x), dd(yh)) / 8
off = np.abs(la[:, None] - J3.LATC).min(1); mid = (la > 15) & (la < 62.5) & (off > 3)
print("flights", N, "| between belt centres", mid.sum())
for q in ("cell",):
    for dz in (0, 1, 2): print(q, "over cov, step", dz, "km |", " | ".join(f"{'uv'[c]} {rat(S[q, dz][:, c][:, g[dz:]], S['cov', dz][:, c][:, g[dz:]])} % between centres {rat(S[q, dz][:, c][:, g[dz:]], S['cov', dz][:, c][:, g[dz:]], mid)}" for c in (0, 1)))
h = (hi >= 40) & (hi <= 66)
for (q, i), x in AR.items():
    if i: continue
    q0, q1 = np.quantile(x, [.05, .95], 2); ok = np.isfinite(yh); b2 = lambda a: np.abs(a[..., 4:] - 2 * a[..., 2:-2] + a[..., :-4]); ro = [[np.nanmedian(b2(x)[:, c][..., i - 38]) / np.nanmedian(b2(yh)[:, c][..., i - 38]) for i in range(40, 63, 2)] for c in (0, 1)]
    vs = lambda a: np.hypot(*np.moveaxis(a[..., 1:] - a[..., :-1], 1, 0))[..., (hi[:-1] >= 36) & (hi[:-1] < 64)]; ys = vs(yh); ys = ys[np.isfinite(ys)]
    print(q, "| range 40-66 u v", [round(float((((yh >= q0) & (yh <= q1))[:, c][:, h])[ok[:, c][:, h]].mean()), 3) for c in (0, 1)], "| roughness 2 km, 40-62 km u", np.round(ro[0], 2), "v", np.round(ro[1], 2), "| 1 km vector step 50/90/99/99.9 %", [round(float(np.quantile(vs(x), p) / np.quantile(ys, p)), 2) for p in (.5, .9, .99, .999)])
