"""REPEAT of e1_noise.py on 2022-23 (a look only; nothing is chosen here), without the wave and factor models. Same rule.
Experiment 1-4: the noise that ties heights and variables together. Mean and spread of every single height stay as shipped (strat_v2_fit2021).
Fitted on 2021 at stations not used for judging (grp 1); judged on the 45 comparison stations 1991-2020 (grp 2), which neither the net nor the noise has seen.
ship: one matrix. sd3: refit of the three spread classes (s1.138). lat4: four |lat| bands. lat4sd2: 4 bands x 2 spread halves.
wave: sum of random vertical waves (8 wavelengths 2-40 km + white part), power per wavelength and variable and a u-T quarter-wave lag, smooth functions of the inputs (small net).
factor: 10 hidden factors + own noise, loadings from a small net of the 21 inputs (weather dependent).
RULE (before the run), against sd3: joint log score (nats per profile) better with 95 % CI (station x year blocks) clear of 0; 2 km step CRPS (exact, Gaussian) mean over u, v, T at 19-30 km not worse in any of 4 lat bands by > 0.3 %;
polar layers steeper than -9.8 K/km <= 0.05 %; roughness of u and T at 24-30 km within 0.85-1.15 of the balloons in at least 7 of 8 band cells. Breakthrough = step CRPS 5 % better than sd3 or a joint fault removed that sd3 leaves."""
from lib import *
import torch, time
torch.set_num_threads(2); torch.manual_seed(0); R = np.random.default_rng(0); K = 3 * E
def pick(i, n): X, Y = xy(i); ok = np.isfinite(Y[:, [v * E + k for v in range(3) for k in range(12)]]).all(1); j = np.flatnonzero(ok); j = np.sort(R.permutation(j)[:n]); return i[j], X[j], Y[j]
itr, Xa, Ya = pick(np.flatnonzero(M["grp"] == 1), 60000); ite, Xb, Yb = pick(np.flatnonzero((M["grp"] == 3) & (M["yr"] >= 2022) & (M["yr"] <= 2023)), 24000)
KL = [v * E + k for v in range(3) for k in range(E) if 24000 <= EXT_M[k] <= 32000]
def z_(X, Y): mu, sd = EXT.predict(X); return mu, sd, (Y - mu) / sd, np.log(sd[:, KL]).mean(1)
ma, sa, za, aa = z_(Xa, Ya); mb, sb, zb, ab = z_(Xb, Yb); la, lb = np.abs(M["lat"][itr]), np.abs(M["lat"][ite]); print("fit", len(za), "judge", len(zb), flush=True)
def corr(Z):
    Z = np.clip(Z, -4, 4); C = np.eye(K)
    for i in range(K):
        for j in range(i): m = np.isfinite(Z[:, i]) & np.isfinite(Z[:, j]); C[i, j] = C[j, i] = np.corrcoef(Z[m, i], Z[m, j])[0, 1]
    w, V = np.linalg.eigh(C); C = (V * np.maximum(w, 1e-3)) @ V.T; q = np.sqrt(np.diag(C)); return C / np.outer(q, q)
e3 = np.quantile(aa, [1 / 3, 2 / 3]); b4 = [15, 35, 55]; g4a, g4b = np.digitize(la, b4), np.digitize(lb, b4); med = np.array([np.median(aa[g4a == b]) for b in range(4)])
CL = {"ship": (np.zeros(len(za), int), np.zeros(len(zb), int)), "sd3": (np.digitize(aa, e3), np.digitize(ab, e3)), "lat4": (g4a, g4b), "lat4sd2": (2 * g4a + (aa > med[g4a]), 2 * g4b + (ab > med[g4b]))}
COV = {}
for n, (a, b) in CL.items(): Cs = np.stack([EXT.L @ EXT.L.T] if n == "ship" else [corr(za[a == c]) for c in range(a.max() + 1)]); COV[n] = (lambda Cs, b: (lambda j: Cs[b[j]]))(Cs.astype("f4"), b)
xm, xs = Xa.mean(0), Xa.std(0); f = lambda X, s: torch.tensor(np.c_[(X - xm) / xs, np.log(s)[:, KL[::4]] - np.log(sa)[:, KL[::4]].mean(0)].astype("f4")); Fa, Fb = f(Xa, sa), f(Xb, sb); km = torch.tensor(np.tile(EXT_M / 1000, 3).astype("f4")); vi = torch.arange(3).repeat_interleave(E)
class Wave(torch.nn.Module):
    lam = torch.tensor([2.2, 3, 4, 5.5, 8, 12, 20, 40.0])
    def __init__(s): super().__init__(); s.n = torch.nn.Sequential(torch.nn.Linear(Fa.shape[1], 32), torch.nn.SiLU(), torch.nn.Linear(32, 3 * 9 + 8 * 3)); d = km[:, None] - km[None]; s.c = torch.cos(2 * np.pi * d[..., None] / s.lam); s.s = torch.sin(2 * np.pi * d[..., None] / s.lam)
    def forward(s, x):
        o = s.n(x); p = torch.softmax(o[:, :27].view(-1, 3, 9), -1); a = torch.sqrt(p[:, vi, :8]); co = torch.tanh(o[:, 27:].view(-1, 8, 3)) * .57   # in-phase uv, vT and quadrature uT coherence
        G = torch.zeros(len(x), 3, 3, 8); Q = torch.zeros(len(x), 3, 3, 8); 
        for v in range(3): G[:, v, v] = 1
        G[:, 0, 1] = G[:, 1, 0] = co[:, :, 0]; G[:, 1, 2] = G[:, 2, 1] = co[:, :, 1]; Q[:, 0, 2] = co[:, :, 2]; Q[:, 2, 0] = -co[:, :, 2]
        A = a[:, :, None] * a[:, None]; return (A * (G[:, vi][:, :, vi] * s.c + Q[:, vi][:, :, vi] * s.s)).sum(-1) + torch.diag_embed(p[:, vi, 8] + .003)
class Factor(torch.nn.Module):
    def __init__(s, q=10): super().__init__(); s.q = q; s.n = torch.nn.Sequential(torch.nn.Linear(Fa.shape[1], 64), torch.nn.SiLU(), torch.nn.Linear(64, K * q)); w, V = np.linalg.eigh(corr(za)); s.L0 = torch.nn.Parameter(torch.tensor((V[:, -q:] * np.sqrt(w[-q:])).astype("f4"))); s.d = torch.nn.Parameter(torch.full((K,), -2.0)); s.n[-1].weight.data *= .1
    def forward(s, x): L = s.L0 + s.n(x).view(-1, K, s.q); C = L @ L.transpose(1, 2) + torch.diag(torch.exp(s.d) + .003); q = torch.sqrt(torch.diagonal(C, dim1=1, dim2=2)); return C / (q[:, :, None] * q[:, None])
def nll(C, z):
    m = torch.isfinite(z); z = torch.nan_to_num(z).clamp(-6, 6); mm = m.float(); C = C * mm[:, :, None] * mm[:, None] + torch.diag_embed(1 - mm + 1e-4); L = torch.linalg.cholesky(C); y = torch.linalg.solve_triangular(L, z[..., None], upper=False)[..., 0]; return .5 * (y ** 2).sum(1) + torch.log(torch.diagonal(L, dim1=1, dim2=2)).sum(1)
Za, Zb = torch.tensor(za.astype("f4")), torch.tensor(zb.astype("f4"))
for n, net, lr in ():
    t0 = time.time(); S = 700; opt = torch.optim.AdamW(net.parameters(), lr=lr, weight_decay=1e-3); sch = torch.optim.lr_scheduler.OneCycleLR(opt, lr, total_steps=S)
    for s in range(S): j = torch.randint(len(Za), (384,)); opt.zero_grad(); l = nll(net(Fa[j]), Za[j]).mean(); l.backward(); torch.nn.utils.clip_grad_norm_(net.parameters(), 5.); opt.step(); sch.step()
    COV[n] = (lambda net: (lambda j: net(Fb[j]).detach().numpy()))(net); print(n, "fit", f"{time.time()-t0:.0f}s", flush=True)
top = {v: get(v, ite, [IC[2]])[:, 0] for v in VARS}; PR = [(v, k) for v in range(3) for k in range(0, 10, 1)]; I0 = [v * E + k for v, k in PR]; I1 = [v * E + k + 2 for v, k in PR]; W = R.standard_normal(zb.shape).astype("f4"); res = {}
with torch.no_grad():
    for n, fc in COV.items():
        N, ST, DR = [], [], []
        for a in range(0, len(zb), 1000):
            j = np.arange(a, min(a + 1000, len(zb))); C = fc(j); N.append(nll(torch.tensor(C), Zb[j]).numpy()); rho = C[:, I0, I1]; s0, s1 = sb[j][:, I0], sb[j][:, I1]
            ST.append(crps_g(Yb[j][:, I1] - Yb[j][:, I0], mb[j][:, I1] - mb[j][:, I0], np.sqrt(np.maximum(s0**2 + s1**2 - 2 * rho * s0 * s1, 1e-4)))); L = np.linalg.cholesky(C + 1e-4 * np.eye(K)); DR.append(mb[j] + sb[j] * np.einsum("nij,nj->ni", L, W[j]))
        res[n] = (np.concatenate(N), np.concatenate(ST), np.concatenate(DR))
blk = M["st"][ite].astype(int) * 100 + M["yr"][ite] - 1990; BN = ["<15", "15-35", "35-55", ">55"]; fm = lambda t: f"{t[0]:+.2f} [{t[1]:+.2f},{t[2]:+.2f}]"
print("\njoint log score, nats per profile, minus sd3 (negative = better)"); [print(f"  {n:8s} all {fm(boot(r[0] - res['sd3'][0], blk))}  " + "  ".join(f"{BN[b]} {fm(boot((r[0] - res['sd3'][0])[g4b == b], blk[g4b == b]))}" for b in range(4))) for n, r in res.items()]
print("\n2 km step CRPS vs sd3, %")
for vn, cc in (("u", range(10)), ("v", range(10, 20)), ("T", range(20, 30)), ("mean", range(30))):
    cc = list(cc); w = 1 / np.nanmean(res["sd3"][1], 0)
    for n, r in res.items(): d = ((r[1] - res["sd3"][1]) * w)[:, cc].mean(1); e = (res["sd3"][1] * w)[:, cc].mean(1); print(f"  {vn:4s} {n:8s} all {fm(boot(d, blk, e))}  " + "  ".join(f"{BN[b]} {fm(boot(d[g4b == b], blk[g4b == b], e[g4b == b]))}" for b in range(4)))
def pf(Q, v): a = v * E; return np.c_[np.zeros(len(Q)), Q[:, a:a + 12]] + top[VARS[v]][:, None]
def mets(Q):
    p = [pf(Q, v) for v in range(3)]; o = {}
    for b in range(4):
        q = g4b == b; dT = np.diff(p[2][q]); sh = np.hypot(np.diff(p[0][q]), np.diff(p[1][q])); o[BN[b]] = [np.diff(p[0][q][:, 6:], 2).std(), np.diff(p[2][q][:, 6:], 2).std(), np.quantile(sh, .99), np.quantile(dT, .01), 100 * (dT < -9.8).mean(), 100 * ((9.81 / p[2][q][:, 1:] * (dT / 1000 + .0098)) / (sh / 1000 + 1e-6) ** 2 < 1).mean()]
    return o
B = mets(Yb); print("\nmembers / balloons: rough u 24-30, rough T 24-30, shear 99 %, dT/dz 1 %; then layers < -9.8 K/km % and Ri<1 % (balloon value in brackets)")
for n, r in res.items():
    o = mets(r[2]); print(f"  {n:8s}", " | ".join(f"{b} " + " ".join(f"{o[b][k]/B[b][k]:.2f}" for k in range(4)) + f" ; {o[b][4]:.3f} ({B[b][4]:.3f}) {o[b][5]:.2f} ({B[b][5]:.2f})" for b in BN))
np.savez(os.path.join(os.environ["S34"], "s34_e1b.npz"), ite=ite, **{f"nll_{n}": r[0] for n, r in res.items()})
