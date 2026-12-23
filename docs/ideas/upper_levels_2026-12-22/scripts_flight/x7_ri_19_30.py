"""Is the turbulence fault of x1 (shear and stability unrelated, so too many low-Ri layers) also there at 19-30 km? 1 km layers, 2022-23 balloons (look only), tool sampler from the recipe's own 16-18 km.
Arms of f2_column.py: served, links (s1.183), links+storm (s1.185), all; plus "all" with T swapped between members. Rank link of layer shear with layer stability, shares Ri < 1 and < 2 per 1000, by belt.
Rule set before the run: a fault worth a repair = Ri < 1 share more than 2 times the balloons' (with at least 20 balloon layers) in "all"."""
import sys, os
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "f2_column.py"), encoding="utf8").read().split("R = {}; us =")[0]; exec(src)
J = np.flatnonzero(e30); zE = se.EXT_M[e30].astype(float); D = np.diff(zE); la = cd.lat.abs().to_numpy(); g = fin & np.isfinite(U[:, :, J]).all((1, 2))
def lay(q):
    q = q[..., J].astype(float); S = np.hypot(*np.moveaxis(np.diff(q[..., :2, :], axis=-1), -2, 0)) / D; T = q[..., 2, :]; N = np.diff(T, axis=-1) / D + .0098; return S, N, 9.80665 / (.5 * (T[..., 1:] + T[..., :-1])) * N / np.maximum(S, 1e-6) ** 2
sw = up["all"].copy(); sw[:, :, 2] = np.roll(sw[:, :, 2], 7, 1); rk = lambda a: a.argsort().argsort() / len(a)
for b in ((0, 23.5), (23.5, 50), (50, 91)):
    m = g & (la >= b[0]) & (la < b[1]); print(f"belt {b[0]}-{b[1]} balloons {m.sum()}")
    for a, q in [("balloons", U[m][:, None])] + [(a, up[a][m]) for a in ARMS] + [("T swapped", sw[m])]:
        S, N, Ri = lay(q); r = np.mean([np.corrcoef(rk(S[..., j].ravel()), rk(N[..., j].ravel()))[0, 1] for j in range(len(D))])
        print(f"   {a:12s} rank link {r:+.2f} | Ri < 1 {1e3 * (Ri < 1).mean():.2f}, < 2 {1e3 * (Ri < 2).mean():.1f}, < 4 {1e3 * (Ri < 4).mean():.1f} per 1000 | layers Ri < 1: {(Ri < 1).sum()} of {Ri.size} | mean shear {1e3 * S.mean():.2f}, 99 % {1e3 * np.quantile(S, .99):.1f}")
