"""Does the linear anchor taper cause the 13-14 km spread dip? Identity: lev = la + w (ld_s - la_s), ld and la independent given the
inputs -> Var = Vz + w^2 (Dss + Vss) - 2 w Czs. Uses the frozen base bench (la) and the model's own level s (ld). Then EOF spectra."""
from common import *
c = pd.read_csv(f"{K}/dev_cases.csv"); k = (c.year <= 2023).to_numpy(); ids = c.case[k]
def g(f):
    z = np.load(f"{K}/{f}.npz", allow_pickle=True); i = pd.Series(range(len(z["case"])), index=z["case"]).reindex(ids).to_numpy(int); return {v: z[v][i].astype(np.float32) for v in V}
y, base = g("dev_truth"), g("i5e_base")
dev = lambda x: x - x.mean(1, keepdims=True)
def cov(x): d = dev(x); return np.einsum("nmi,nmj->ij", d, d, optimize=True) / (len(x) * (x.shape[1] - 1))
def rcov(x, y):
    e = y - x.mean(1); a = np.isfinite(e); e0 = np.where(a, e, 0).astype(float); return (e0.T @ e0) / (a.T.astype(float) @ a)
def w_lin(seam): return np.where(H >= H[seam], np.clip(1 - (H - H[seam]) / 4500, 0, 1), 0)
def pred(V_, Dss, s, w): return np.diag(V_) + w ** 2 * (Dss + V_[s, s]) - 2 * w * V_[:, s]
r = np.random.default_rng(0); L = np.linalg.cholesky(np.array([[1, .7], [.7, 1]])); a, b = r.normal(size=(2, 200000, 2)) @ L.T   # self-check of the identity
assert abs(np.var(a[:, 1] + .5 * (b[:, 0] - a[:, 0])) - pred(np.array([[1, .7], [.7, 1.]]), 1, 0, np.array([1, .5]))[1]) < .02
CB = {v: cov(base[v]) for v in V}
print("levels km", (H[24:] / 1e3).tolist())
arms = {"seam11": ["gxs_lr4nf4k_s100", "gxs_lr4nf4k_s200", "gxs_lr4nf4k_s300"], "seam11_3k": ["gxs_lr4nf_s100", "gxs_lr4nf_s200", "gxs_lr4nf_s300"], "seam12.5": ["gxs_lr4nfz125_s100", "gxs_lr4nfz125_s200", "gxs_lr4nfz125_s300"]}
out = {}
for a, fs in arms.items():
    C = {v: 0 for v in V}; R = {v: 0 for v in V}
    for f in fs:
        x = g(f)
        for v in V: C[v] = C[v] + cov(x[v]) / 3; R[v] = R[v] + rcov(x[v], y[v]) / 3
    out[a] = C, R
RB = {v: rcov(base[v], y[v]) for v in V}
for v in V:
    print(f"\n{v}: sd ratio model/base, measured vs predicted from the splice identity; r = error/spread; beta = variance-preserving weight Czs/Vss; corr with level below seam")
    for j in range(28, 44):
        row = f"{H[j]/1e3:5.1f}km base r {np.sqrt(RB[v][j,j]/CB[v][j,j]/1.01):.2f}"
        for a, z in (("seam11", 11000), ("seam12.5", 12500)):
            C, R = out[a]; sm = int(np.searchsorted(H, z)); s = sm - 1; w = w_lin(sm); p = pred(CB[v], C[v][s, s], s, w)
            be = CB[v][j, s] / CB[v][s, s]; rr = lambda M: M[j, s] / np.sqrt(M[j, j] * M[s, s])
            row += f" | {a} meas {np.sqrt(C[v][j,j]/CB[v][j,j]):.2f}" + (f" pred {np.sqrt(p[j]/CB[v][j,j]):.2f} w {w[j]:.2f} beta {be:.2f} corr model {rr(C[v]):+.2f} base {rr(CB[v]):+.2f} truth-resid {rr(R[v]):+.2f}" if j >= sm else " " * 6) + f" r {np.sqrt(R[v][j,j]/C[v][j,j]/1.01):.2f}"
        print(row)
    for a in arms:
        C, R = out[a]; j = (H >= 11500) & (H <= 17500); sm = int(np.searchsorted(H, 12500 if a == "seam12.5" else 11000)); p = pred(CB[v], C[v][sm - 1, sm - 1], sm - 1, w_lin(sm)); q = np.arange(44) >= sm
        print(f"  {a}: over levels >= seam, corr(measured, predicted sd ratio) {np.corrcoef(np.sqrt(np.diag(C[v])/np.diag(CB[v]))[q], np.sqrt(p/np.diag(CB[v]))[q])[0,1]:+.2f}, mean abs gap {np.abs(np.sqrt(np.diag(C[v])/np.diag(CB[v]))[q]-np.sqrt(p/np.diag(CB[v]))[q]).mean():.3f}")
print("\nEOF spectra, 1-18 km, levels standardised by ensemble sd; EOFs of the member deviations; ratio = residual / deviation variance per EOF (1 = right)")
j = np.flatnonzero(H >= 1000)
for v in V:
    for a in ("seam11", "seam12.5"):
        C, R = out[a]; d = np.sqrt(np.diag(C[v]))[j]; Cs, Rs = C[v][np.ix_(j, j)] / np.outer(d, d), R[v][np.ix_(j, j)] / np.outer(d, d) / 1.01
        lam, E = np.linalg.eigh(Cs); lam, E = lam[::-1], E[:, ::-1]; q = np.einsum("ik,ij,jk->k", E, Rs, E) / lam; mu = np.linalg.eigvalsh(Rs)[::-1]
        print(f"{v} {a:9s} dev var% {np.round(100*lam[:8]/lam.sum(),1).tolist()} resid own-EOF% {np.round(100*mu[:8]/mu.sum(),1).tolist()} ratio EOF1-10 {np.round(q[:10],2).tolist()} 11-20 {q[10:20].mean():.2f} 21+ {q[20:].mean():.2f}")
