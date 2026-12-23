"""S4a: the SABER size rule (s2 'column', fit 2002-14) applied to rockets and to the 2020 SABER cache. Saves the log wave-energy factor against the fixed map: own column and another column (same station / 10 deg band, same month).
Rockets enter as a member would: 18-34 km balloon-like T, u, v (Xm) + served smooth column 36-76 km (F1a). No rocket energy is used. usage: s4a_factor.py <pairs dir> <scratch dir>"""
import sys, numpy as np
A1, A2 = sys.argv[1:3]; src = open("s2_saber.py", encoding="utf-8").read().split('"""', 2)[2]; src = src[:src.index('print("profiles fit')]; i0 = src.index("T_, U, V = "); i1 = src.index("def pred(M, y)")
sys.argv = ["x", A1]; exec(compile(src, "s4a", "exec"))
def coef(M, y):
    F = C if M is None else np.column_stack([C, M]); it = np.flatnonzero(tr); mu = y[it].mean(0); G = 5 * np.eye(F.shape[1]); B = 0
    for q in range(0, len(it), 20000): f = F[it[q:q + 20000]].astype(float); G += f.T @ f; B = B + f.T @ (y[it[q:q + 20000]] - mu)
    return np.linalg.solve(G, B)
y0 = Y[:, :1]; c0, c1 = coef(None, y0), coef(inter(FC), y0); fm_, fs_ = FC[tr].mean(0), FC[tr].std(0); d0 = (C @ (c1[:C.shape[1]] - c0) + inter(FC) @ c1[C.shape[1]:])[:, 0]; print("SABER 2015-21 log factor sd %.3f mean %.3f" % (d0[te].std(), d0[te].mean()))
body = src[i0:i1].replace("(M - M[tr].mean(0)) / M[tr].std(0)", "(M - fm_) / fs_")
def apply(X_, la_, lo_, mo_, hr_):
    e = dict(np=np, X=X_, la=la_, lo=lo_, mo=mo_, hr=hr_, n=len(la_), zm=zm, fm_=fm_, fs_=fs_); exec(compile(body, "apply", "exec"), e); print("  share of inputs beyond 4 sd %.4f" % (abs((e["FC"] - fm_) / fs_) > 4).mean()); return (e["C"] @ (c1[:C.shape[1]] - c0) + e["inter"](e["FC"]) @ c1[C.shape[1]:])[:, 0]
chk = np.flatnonzero(te)[:500]; assert np.allclose(apply(X[chk], la[chk], lo[chk], mo[chk], hr[chk]), d0[chk], atol=1e-3)
r = np.load(A2 + "/gs/rock.npz"); mb = r["month"].astype(int); mb = mb - (mb.max() == 12); st = np.char.strip(r["st"].astype(str)); XR = np.concatenate([r["Xm"][:, :3], r["F"][:, :3]], 2).astype(float); print("rocket column levels", XR.shape, "month range", mb.min(), mb.max()); fin = np.isfinite(XR).all((1, 2)); print("rockets with a full input", fin.mean())
own = np.zeros(len(st)); own[fin] = apply(XR[fin], r["lat"][fin], r["lon"][fin], mb[fin], r["hour"][fin].astype(float)); key = np.char.add(np.char.add(st, "_"), mb.astype(str)); oth = own.copy()
for q in np.unique(key): a = np.flatnonzero(key == q); oth[a] = own[rng.permutation(a)]
g = abs(r["lat"]) >= 15; print("rockets |lat|>=15: log factor mean %.3f sd %.3f, sd inside station x month %.3f" % (own[g].mean(), own[g].std(), (own - oth)[g].std() / 2 ** .5))
z = np.load("../scripts_upper_34_80/cache2/saber_2020.npz"); XS = z["X"][:, :3].astype(float)
for k in range(1, 30): q = ~np.isfinite(XS[:, :, k]); XS[:, :, k][q] = XS[:, :, k - 1][q]
sb = apply(XS, z["lat"], z["lon"], z["month"].astype(int), z["hour"].astype(float)); np.savez(A1 + "/factor.npz", own=own, oth=oth, sab=sb); print("saved")
