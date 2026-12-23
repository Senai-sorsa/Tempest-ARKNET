"""One height-to-height link matrix for the whole globe (strat_v2_fit2021) against links by place. Means and spreads of the net stay untouched.
Rule set before: links by belt x spread class PASS if, against the three-matrix opt-in (s1.138), the 2 km step CRPS is lower with CI below 0 for u, v and T at 24-34 km,
the whole-profile log score is better in every belt, and the step size ratio (predicted / seen) is inside .90-1.10 in every belt for u, v, T.
Fit: 2012-2019, stations of even number; judge: 2020-2021, stations of odd number (the net itself saw all years <= 2021, all arms alike). CPU, closed forms, no draws.
Repair (one, set after the belt tables missed u at 30-34 km and T poleward of 50 deg): a learned smooth mix of K matrices, same rule.
Usage: x3_mix.py   (cwd = repo root)"""
import sys, os, numpy as np, pandas as pd
sys.path.insert(0, os.getcwd())
from tempest.output import strat_ext as se
from tempest.ingest import indices
from scipy.stats import norm
tab = indices.load("data/raw/indices"); tab.index = pd.to_datetime(tab.index.astype(str))
key = {(i.year, i.month): (r.qbo30, r.qbo50) for i, r in tab.iterrows()}
ext = se.StratExt("models/global/strat_v2_fit2021"); e3 = se.StratExt("models/global/strat_v2_fit2021_sd3"); E = se.EXT_M; ne = len(E)
d = np.load("data/train/strat_rows.npz"); H = d["heights"]; t = d["time"]; yr = t.astype("datetime64[Y]").astype(int) + 1970; st = d["st"]; rng = np.random.default_rng(0)
hz = np.array([16e3, 17e3, 18e3, *E]); hj = [int(np.flatnonzero(H == h)[0]) for h in hz]
full = {v: d[v] for v in "uvT"}
def rows(y0, y1, odd, n):
    c = np.flatnonzero((yr >= y0) & (yr <= y1) & (st % 2 == odd)); la = abs(d["lat"][c].astype(float)); k = []
    for a, b in ((0, 25), (25, 50), (50, 91)): q = c[(la >= a) & (la < b)]; k.append(rng.choice(q, min(n, len(q)), replace=False))
    k = np.sort(np.concatenate(k)); Y = np.stack([full[v][k][:, hj].astype(float) for v in "uvT"], 1); Y[Y < -9000] = np.nan; Y /= 10
    w = pd.DatetimeIndex(t[k]); q = np.array([key.get((x.year, x.month), (np.nan,) * 2) for x in w], float)
    ok = np.isfinite(Y[:, :, :3]).all((1, 2)) & np.isfinite(q).all(1) & np.isfinite(Y[:, 0, 3 + 7]); Y, k, q = Y[ok], k[ok], q[ok]
    lat = d["lat"][k].astype(float); X = se.features(lat, d["lon"][k].astype(float), t[k].astype("datetime64[m]"), d["elev"][k].astype(float), {v: Y[:, i, :3] for i, v in enumerate("uvT")}, q)
    mu, sd = ext.predict(X); R = (Y[:, :, 3:] - Y[:, :, 2:3]).reshape(len(Y), -1) - mu
    return dict(X=X, z=R / sd, sd=sd, R=R, lat=lat, st=st[k], doy=w.dayofyear.to_numpy())
def corr(z):  # pairwise-complete second moment -> correlation, nearest positive
    m = np.isfinite(z); z0 = np.where(m, z, 0); C = z0.T @ z0 / np.maximum(m.T.astype(float) @ m, 1); s = np.sqrt(np.diag(C)); C = C / s / s[:, None]
    w, V = np.linalg.eigh(C); C = (V * np.maximum(w, 1e-3)) @ V.T; s = np.sqrt(np.diag(C)); return C / s / s[:, None]
A, B = rows(2012, 2019, 0, 40000), rows(*((2022, 2023) if os.environ.get("DEV") else (2020, 2021)), 1, 20000)  # DEV=1: years the net never saw (look only)
assert t[yr <= 2023].size
belt = lambda r: np.digitize(abs(r["lat"]), [25, 50]); cl = lambda r: se.sd3_class(r["sd"], e3.sd3[0])
def cells(kind, r):
    if kind == "belt x spread": return belt(r) * 3 + cl(r)
    if kind == "belt": return belt(r)
    if kind == "own spread": return cl(r)
    s = np.log(r["sd"].reshape(-1, 3, ne)[:, :, (E >= 24e3) & (E <= 32e3)]).mean((1, 2)); return belt(r) * 6 + np.digitize(s, np.quantile(SQ, [1/6, 2/6, 3/6, 4/6, 5/6]))
SQ = np.log(A["sd"].reshape(-1, 3, ne)[:, :, (E >= 24e3) & (E <= 32e3)]).mean((1, 2))
C0 = ext.L @ ext.L.T; arms = {"one (served)": (np.zeros(len(B["z"]), int), [C0]), "three (s1.138)": (cl(B), [c @ c.T for c in e3.sd3[1]])}
glob_ = corr(A["z"])
for kd in ("own spread", "belt", "belt x spread", "belt x 6 spreads"):
    a, b = cells(kd, A), cells(kd, B); M = []
    for g in range(max(a.max(), b.max()) + 1):
        n = (a == g).sum(); w = n / (n + 1000.); M.append(w * corr(A["z"][a == g]) + (1 - w) * glob_ if n > 200 else glob_)
    arms[kd] = (b, M); print(kd, "cell sizes", np.bincount(a).tolist())
import torch  # learned mix: C(x) = sum_k w_k(x) C_k, w from a small net on the sampler's own inputs and spreads; pairwise likelihood, so profiles that stop early count too
torch.set_num_threads(4); torch.manual_seed(0); K = int(os.environ.get("K", 6)); P2 = np.triu_indices(3 * ne, 1)
feat = lambda r: np.c_[r["X"], np.log(r["sd"].reshape(-1, 3, ne)[:, :, [2, 7, ne - 1]]).reshape(len(r["sd"]), -1)]
FA, FB = feat(A), feat(B); fm, fs = FA.mean(0), FA.std(0) + 1e-6; TA, TB = (torch.tensor((f - fm) / fs, dtype=torch.float32) for f in (FA, FB))
gate = torch.nn.Sequential(torch.nn.Linear(TA.shape[1], 32), torch.nn.SiLU(), torch.nn.Dropout(.1), torch.nn.Linear(32, K))
L0 = np.linalg.cholesky(glob_); Lk = torch.nn.Parameter(torch.tensor(np.stack([L0 + .05 * np.tril(np.random.default_rng(k).standard_normal(L0.shape)) for k in range(K)]), dtype=torch.float32))
def mats(): l = torch.tril(Lk); l = l / l.norm(dim=2, keepdim=True); return l @ l.transpose(1, 2)
ZA = torch.tensor(np.nan_to_num(A["z"]).clip(-6, 6), dtype=torch.float32); MA = torch.tensor(np.isfinite(A["z"])); opt = torch.optim.AdamW([{"params": gate.parameters(), "weight_decay": 1e-2}, {"params": [Lk], "weight_decay": 0}], 3e-3); i0, i1 = map(torch.tensor, P2); st_ = 1500; sch = torch.optim.lr_scheduler.CosineAnnealingLR(opt, st_)
for it in range(st_):
    b = torch.randint(0, len(ZA), (1024,)); c = (torch.softmax(gate(TA[b]), 1) @ mats()[:, i0, i1]).clamp(-.995, .995); x, y = ZA[b][:, i0], ZA[b][:, i1]; m = MA[b][:, i0] & MA[b][:, i1]
    q = 1 - c**2; l = .5 * torch.log(q) + .5 * (x**2 + y**2 - 2 * c * x * y) / q; l = (l * m).sum() / m.sum(); opt.zero_grad(); l.backward(); opt.step(); sch.step()
    if it % 300 == 299: print("mix fit", it + 1, round(float(l), 4), flush=True)
gate.eval()
with torch.no_grad(): WB = torch.softmax(gate(TB), 1).double(); CK = mats().double() ; CB = torch.einsum("nk,kij->nij", WB, CK).numpy()
if os.environ.get("SAVE"): np.savez(os.environ["SAVE"], fm=fm, fs=fs, W0=gate[0].weight.detach().numpy(), b0=gate[0].bias.detach().numpy(), W1=gate[3].weight.detach().numpy(), b1=gate[3].bias.detach().numpy(), C=CK.numpy())
print("mean use of each matrix", WB.mean(0).numpy().round(2)); arms["learned mix"] = (np.arange(len(CB)), CB)
def crps(m, s, y): q = (y - m) / s; return s * (q * (2 * norm.cdf(q) - 1) + 2 * norm.pdf(q) - 1 / np.sqrt(np.pi))
full_ok = np.isfinite(B["z"]).all(1); bb = belt(B); print("fit", len(A["z"]), "judge", len(bb), np.bincount(bb), "full to 34 km", full_ok.sum(), np.bincount(bb[full_ok]))
S, NL = {}, {}
for nm, (g, M) in arms.items():
    M = np.array(M); o = np.full((len(bb), 3, ne, 2), np.nan)
    for i in range(3):
        for j in range(ne):
            for q, L in enumerate((1000, 2000)):
                h = np.flatnonzero(E == E[j] + L)
                if not len(h): continue
                p0, p1 = i * ne + j, i * ne + h[0]; s0, s1 = B["sd"][:, p0], B["sd"][:, p1]; s = np.sqrt(s0**2 + s1**2 - 2 * M[g, p0, p1] * s0 * s1); y = B["R"][:, p1] - B["R"][:, p0]
                o[:, i, j, q] = crps(0, s, y); S[(nm, i, j, q)] = (s, y)
    S[nm] = o; l = np.full(len(bb), np.nan); Ci = np.linalg.inv(M); ld = np.linalg.slogdet(M)[1]; z = B["z"]
    l[full_ok] = .5 * (ld[g[full_ok]] + np.einsum("nj,njk,nk->n", z[full_ok], Ci[g[full_ok]], z[full_ok])); NL[nm] = l
stn = np.unique(B["st"], return_inverse=True)[1]; W = np.random.default_rng(1).multinomial(stn.max() + 1, np.ones(stn.max() + 1) / (stn.max() + 1), 500).astype(float)
def ci(x, r):  # station bootstrap of the ratio of sums
    ok = np.isfinite(x) & np.isfinite(r); f = lambda v: np.bincount(stn[ok], v[ok], stn.max() + 1); a, b = f(x), f(r); q = 100 * (W @ a / (W @ b) - 1); return f"{100*(a.sum()/b.sum()-1):+.1f} [{np.quantile(q,.025):+.1f},{np.quantile(q,.975):+.1f}]"
bands = (("18-24", 19e3, 23e3), ("24-30", 24e3, 28e3), ("30-34", 30e3, 32e3))
for ref in ("one (served)", "three (s1.138)"):
    print(f"== 2 km step CRPS, % against {ref}")
    for nm in arms:
        if nm == ref: continue
        for bn, a, b in bands:
            k = (E >= a) & (E <= b); mean = lambda n, i: np.nanmean(S[n][:, i, k, 1], 1)
            print(f"{nm:17s} {bn}: " + " | ".join(f"{v} {ci(mean(nm, i), mean(ref, i))}" for i, v in enumerate("uvT")))
print("== step size predicted / seen, 2 km steps: belts <25 | 25-50 | >50, at 18-24, 24-30, 30-34 km")
for nm in arms:
    for i, v in enumerate("uvT"):
        s = []
        for g in range(3):
            for bn, a, b in bands:
                P = [S[(nm, i, j, 1)] for j in range(ne) if a <= E[j] <= b and (nm, i, j, 1) in S]; p = np.concatenate([x[0][bb == g] for x in P]); y = np.concatenate([x[1][bb == g] for x in P]); ok = np.isfinite(y); s.append(f"{np.sqrt((p[ok]**2).mean() / (y[ok]**2).mean()):.2f}")
        print(f"{nm:17s} {v}: " + " | ".join(" ".join(s[3 * g:3 * g + 3]) for g in range(3)))
print("== whole-profile log score per profile, gain against served (higher is better), belts"); [print(f"{nm:17s}", [round(float((NL['one (served)'] - NL[nm])[(bb == g) & full_ok].mean()), 2) for g in range(3)]) for nm in arms]
