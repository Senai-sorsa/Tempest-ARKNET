"""Above 34 km: does the noise of T need links and sizes chosen by the state of the day, not only by belt x season? (the 19-34 km idea of x3_mix.py, here with the size learned too)
Residual r = (SABER T - F1a mean - s1.177 curve) / F1a sd, less the cell mean, 21 levels. Arms: KC = s1.179 (six cells), MIX = sum_k w_k(x) S_k with S_k free covariances, w from a small net on
latitude, season, local time, F1a's own mean and sd, and its input column; MIX0 = same net without the input column and without F1a's mean.
RULE (before the run), MIX against KC, true input column: whole-profile log score better in each belt with the CI above 0; CRPS of the 2 km step and of T 36-70 km lower with the CI below 0; T CRPS gain >= 1 % or step gain >= 1 %;
sizes seen / drawn (sd of standardized error) .90-1.10 in every belt x half-year cell. Fit 2016-19, stop by 2020; judge 2021. Years 2022-23 only as a last look (DEV=1). CPU, closed forms.
Usage: l1_t_cov.py   (env K, DEV)"""
import os, sys
D_ = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(D_, "..", "scripts_any_date"), os.path.join(D_, "..", "scripts_upper_34_80")]
from a5_learned_shape import *
import torch
from scipy.stats import norm
torch.set_num_threads(6); torch.manual_seed(0); K = int(os.environ.get("K", 6)); H = 10800
def get(a, b):
    s = load("saber", a, b); _, m, sd = predict(s); y = ok(s["y"]); r = (y - m[:, 0] - CR) / sd[:, 0]; w = 2 * np.pi * np.asarray(s["doy"], float) / 365.25; h = 2 * np.pi * np.asarray(s["hour"], float) / 24; la = np.radians(s["lat"].astype(float)); sg = np.sign(la)
    g = np.c_[np.sin(la), np.sin(la)**2, np.sin(la)**3, np.cos(w), np.sin(w), np.cos(w) * np.sin(la), np.sin(w) * np.sin(la), np.cos(2*w), np.sin(2*w), np.cos(h), np.sin(h), np.cos(2*h), np.sin(2*h), np.log(sd[:, 0])]
    X = np.nan_to_num(s["X"][:, :, :9].astype(float)); f = np.c_[g, m[:, 0], X.reshape(len(X), -1)]
    return dict(r=r, sd=sd[:, 0], g=g, f=f, c=cell(s["lat"], s["month"].astype(int)), lat=s["lat"], day=s["day"])
tr, va, te = get(2016, 2019), get(2020, 2020), get(*((2022, 2023) if os.environ.get("DEV") else (2021, 2021)))
mm = np.stack([np.nanmean(tr["r"][tr["c"] == q], 0) for q in range(6)])
for d in (tr, va, te): d["r"] = d["r"] - mm[d["c"]]; d["full"] = np.isfinite(d["r"]).all(1)
print("rows", {n: (len(d["r"]), int(d["full"].sum()), len(np.unique(d["day"]))) for n, d in (("fit", tr), ("stop", va), ("judge", te))}, flush=True)
KG = cov(tr["r"]); KC = np.stack([.8 * cov(tr["r"][tr["c"] == q]) + .2 * KG for q in range(6)]); KC = np.stack([(lambda L: L @ L.T)(chol(k)) for k in KC])
def fit(key):
    fm, fs = tr[key].mean(0), tr[key].std(0) + 1e-6; T = {n: torch.tensor(((d[key] - fm) / fs).clip(-5, 5), dtype=torch.float32) for n, d in (("tr", tr), ("va", va), ("te", te))}
    Z = {n: torch.tensor(d["r"][d["full"]].clip(-6, 6), dtype=torch.float32) for n, d in (("tr", tr), ("va", va))}; F = {"tr": T["tr"][tr["full"]], "va": T["va"][va["full"]]}
    net = torch.nn.Sequential(torch.nn.Linear(len(fm), 32), torch.nn.SiLU(), torch.nn.Dropout(.2), torch.nn.Linear(32, K)); L0 = np.linalg.cholesky(KG)
    Lk = torch.nn.Parameter(torch.tensor(np.stack([L0 * (.7 + .6 * k / max(K - 1, 1)) + .03 * np.tril(np.random.default_rng(k).standard_normal(L0.shape)) for k in range(K)]), dtype=torch.float32))
    S = lambda: (lambda l: l @ l.transpose(1, 2) + 1e-3 * torch.eye(21))(torch.tril(Lk)); opt = torch.optim.AdamW([{"params": net.parameters(), "weight_decay": 3e-2}, {"params": [Lk], "weight_decay": 0}], 2e-3)
    def nll(f, z):
        C = torch.einsum("nk,kij->nij", torch.softmax(net(f), 1), S()); L = torch.linalg.cholesky(C); u = torch.linalg.solve_triangular(L, z[..., None], upper=False)[..., 0]; return torch.log(torch.diagonal(L, dim1=1, dim2=2)).sum(1) + .5 * (u**2).sum(1)
    best = (9e9, None)
    for it in range(3000):
        b = torch.randint(0, len(Z["tr"]), (512,)); l = nll(F["tr"][b], Z["tr"][b]).mean(); opt.zero_grad(); l.backward(); opt.step()
        if it % 200 == 199:
            net.eval()
            with torch.no_grad(): v = float(nll(F["va"], Z["va"]).mean()); C = torch.einsum("nk,kij->nij", torch.softmax(net(T["te"]), 1).double(), S().double()).numpy()
            net.train(); best = min(best, (v, it + 1, C), key=lambda x: x[0])
    print(key, "stop score", round(best[0], 3), "at step", best[1], flush=True); return best[2]
arms = {"KC": KC[te["c"]], "MIX0": fit("g"), "MIX": fit("f")}
r, sd, day, be = te["r"], te["sd"], te["day"], np.digitize(abs(te["lat"]), [25, 50]); G = te["full"]; ds, di = np.unique(day, return_inverse=True); W = np.random.default_rng(0).multinomial(len(ds), np.ones(len(ds)) / len(ds), 1000)
def cr(s, y): q = y / s; return s * (q * (2 * norm.cdf(q) - 1) + 2 * norm.pdf(q) - 1 / np.sqrt(np.pi))
def rel(a, b): k = np.isfinite(a) & np.isfinite(b); A, B = (np.bincount(di[k], v[k], len(ds)) for v in (a, b)); q = 100 * (W @ A / (W @ B) - 1); return f"{100*(A.sum()/B.sum()-1):+.2f} [{np.quantile(q,.025):+.2f},{np.quantile(q,.975):+.2f}]"
def dif(a, k): A, n = np.bincount(di[k], a[k], len(ds)), np.bincount(di[k], minlength=len(ds)); q = (W @ A) / np.maximum(W @ n, 1); return f"{A.sum()/n.sum():+.2f} [{np.quantile(q,.025):+.2f},{np.quantile(q,.975):+.2f}]"
o = {}
for nm, C in arms.items():
    v = np.sqrt(np.einsum("nii->ni", C)); q = {"T": cr(v * sd, r * sd)[:, :18].copy()}; q["T"] = np.nanmean(q["T"], 1); q["T 68-76"] = np.nanmean(cr(v * sd, r * sd)[:, 16:], 1)
    for l in (1, 2, 4): i = np.arange(21 - l); s = np.sqrt((v[:, i] * sd[:, i])**2 + (v[:, i+l] * sd[:, i+l])**2 - 2 * C[:, i, i+l] * sd[:, i] * sd[:, i+l]); y = (r * sd)[:, l:] - (r * sd)[:, :-l]; q[f"step {2*l}"] = np.nanmean(cr(s, y)[:, :18 - l], 1); q[f"q{l}"] = (s, y)
    ll = np.full(len(r), np.nan); L = np.linalg.cholesky(C[G]); u = np.linalg.solve(L, r[G][..., None])[..., 0]; ll[G] = -np.log(np.einsum("nii->ni", L)).sum(1) - .5 * (u**2).sum(1); q["ll"] = ll; q["z"] = r / v; o[nm] = q
for nm in ("MIX0", "MIX"):
    print(nm, "against KC, %:", " | ".join(f"{k} {rel(o[nm][k], o['KC'][k])}" for k in ("T", "T 68-76", "step 2", "step 4", "step 8"))); print("   log score gain per profile, belts", " | ".join(dif(o[nm]["ll"] - o["KC"]["ll"], G & (be == b)) for b in range(3)))
for nm in arms:
    f = lambda x, c: float(np.sqrt(np.nanmean(x[te["c"] == c]**2))); s, y = o[nm]["q1"]
    print(f"{nm:5s} seen/drawn size per cell (<25 other,winter | 25-50 | >50):", [round(f(o[nm]["z"][:, :18], c), 2) for c in range(6)], "2 km step", [round(f((y / s)[:, :17], c), 2) for c in range(6)], "| kurtosis of z", round(float(np.nanmean(o[nm]["z"][:, :18].clip(-8, 8)**4) / np.nanmean(o[nm]["z"][:, :18].clip(-8, 8)**2)**2), 2))
