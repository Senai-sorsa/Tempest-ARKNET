"""Two places or two times at once, 19-34 km, fourth form: c3 plus planetary-wave fields. In c3 only v at 30 km stayed clearly wrong (1.13-1.18 near, .88 at 2500-4000 km): seen links of v turn NEGATIVE at 2500-4000 km, as waves do.
Added: fields with kernel cos(m * longitude difference - speed * hours) * latitude and time decay, m = 1..5 (valid covariances). c2 showed why one set of kernels misses at 30 km: where the spread is large (winter vortex) the noise also reaches much further.
Form: noise of a vertical mode = sum over K shared fields of sqrt(w_k(place, season, spread)) * field_k; correlation of two places = sum_k sqrt(w_k(a) w_k(b)) kernel_k(chord, latitude step, hours). Always a valid covariance.
Weights from a small net of latitude, season and the predicted spread; kernels and net fitted by the likelihood of the DIFFERENCE between the two profiles, all heights to 30 km. Base marginals: the served net with the s1.138 spread table (sizes at far distance then right).
Fit 2016-19, stop on 2019's even days held out, judge 2020-21 (DEV=1: 2022-23, look only). Same rule as c1:
(a) size of the difference drawn / seen .90-1.10 for u, v, T at 20, 24, 30 km in every distance bin 100-4000 km and lag 12-120 h; (b) CRPS of the difference >= 5 % below BOTH same and independent noise over 100-1000 km, no bin worse than either by > 1 %.
Note set before the run: against INDEPENDENT noise (b) has a ceiling that follows from the seen correlation (perfect kernels print as "best possible"), so (b) is also printed as the share of that ceiling.
Usage: c4_wave_kernels.py [K=5] [base model]   (cwd = repo root)"""
import sys, os, re, numpy as np, torch
HERE = os.path.dirname(os.path.abspath(__file__)); K0 = int(sys.argv[1]) if len(sys.argv) > 1 else 5; M = 5; K = K0 + M; BASE = sys.argv[2] if len(sys.argv) > 2 else "models/global/strat_v2_fit2021_sd3"
s = open(os.path.join(HERE, "c2_balloon_pairs.py"), encoding="utf8").read(); s = s[:s.index("e = np.zeros_like(A")].replace('"models/global/strat_v2_fit2021"', repr(BASE)).replace("os.path.abspath(__file__)", "HERE + '/x'"); assert BASE in s; exec(compile(s, "c2", "exec"))
torch.manual_seed(0); T = lambda x: torch.tensor(np.asarray(x), dtype=torch.float32)
lv = np.array([i * ne + j for i in range(3) for j in range(12)]); Wl = T(V[lv]**2 * lam / (V[lv]**2 * lam).sum(1, keepdims=True)); LS = {}
def prep(r):
    m = np.isfinite(r["z"][:, :12]).all(1); a, b, D, L = pairs(r, m); doy = (r["h"] / 24 % 365.2425) * 2 * np.pi / 365.2425; la = r["lat"]
    ls = np.log(r["sd"][:, lv]); F = np.c_[la / 60, np.abs(la) / 60, np.cos(np.radians(3 * la)), np.cos(doy) * np.sin(np.radians(la)), np.sin(doy) * np.sin(np.radians(la)), np.cos(2 * doy), np.sin(2 * doy), ls]
    return dict(r=r, m=m, a=a, b=b, D=D, L=L, F=F, dn=np.radians((r["lon"][b] - r["lon"][a] + 180) % 360 - 180), dl=np.abs(la[a] - la[b]) * 111.2, dy=r["r"][:, lv][a] - r["r"][:, lv][b], q=bins(D, L), day=r["h"][a] // 24)
R = prep(A); mu_, sg_ = R["F"].mean(0), R["F"].std(0) + 1e-6
class Net(torch.nn.Module):
    def __init__(s):
        super().__init__(); s.f = torch.nn.Sequential(torch.nn.Linear(R["F"].shape[1], 32), torch.nn.SiLU(), torch.nn.Linear(32, (K + 1) * 8)); s.g = torch.nn.Parameter(torch.randn(8, 3 * ne) * .1); s.b = torch.nn.Parameter(torch.zeros(K + 1, 3 * ne))
        s.L = torch.nn.Parameter(torch.log(torch.linspace(300, 3000, K0))); s.M = torch.nn.Parameter(torch.log(torch.linspace(600, 6000, K0))); s.t = torch.nn.Parameter(torch.log(torch.linspace(8, 200, K0))); s.p = torch.nn.Parameter(torch.zeros(K0)); s.r = torch.nn.Parameter(torch.zeros(K0)); s.wM = torch.nn.Parameter(torch.full((M,), 7.6)); s.wt = torch.nn.Parameter(torch.full((M,), 4.5)); s.wo = torch.nn.Parameter(torch.zeros(M)); s.wL = torch.nn.Parameter(torch.full((M,), 8.5))
    def w(s, F): return torch.log_softmax((s.f(F).view(-1, K + 1, 8) @ s.g + s.b), 1)  # last field = never shared
    def rho(s, Fa, Fb, D, dl, L, dn):
        c = (12742 * torch.sin((D / 12742).clamp(max=1.5708)))[:, None].clamp(min=1e-2); L = L[:, None].clamp(min=1e-3); dl = dl[:, None]
        k = torch.exp(-(c / s.L.exp())**(2 * torch.sigmoid(s.p)) - (dl / s.M.exp())**2 - (L / s.t.exp())**(2 * torch.sigmoid(s.r)))
        m = torch.arange(1, M + 1); k = torch.cat([k, torch.cos(m * dn[:, None] - s.wo * L / 24) * torch.exp(-(dl / s.wM.exp())**2 - (L / s.wt.exp()) - (c / s.wL.exp())**2)], 1)
        return ((.5 * (s.w(Fa) + s.w(Fb)))[:, :K].exp() * k[:, :, None]).sum(1) @ Wl.T
def tens(R): Z = (R["F"] - mu_) / sg_; return [T(x) for x in (Z[R["a"]], Z[R["b"]], R["D"], R["dl"], R["L"], R["dn"], R["r"]["sd"][:, lv][R["a"]], R["r"]["sd"][:, lv][R["b"]], R["dy"])]
def nll(n, B): Fa, Fb, D, dl, L, dn, sa, sb, dy = B; v = sa**2 + sb**2 - 2 * .995 * n.rho(Fa, Fb, D, dl, L, dn) * sa * sb; return .5 * (v.log() + (dy**2 / v).clamp(max=60)).mean(1)
X = tens(R); yrs = 1970 + R["day"] / 365.2425; va = T((yrs >= 2019) & (R["day"] // 9 % 2 == 0)).bool(); bw = T(1 / np.sqrt(np.bincount(R["q"], minlength=NB) + 1.)[R["q"]]); bw = bw / bw.mean()
net = Net(); opt = torch.optim.AdamW(net.parameters(), 3e-3, weight_decay=1e-3); tr = torch.nonzero(~va)[:, 0]; vi = torch.nonzero(va)[:, 0]; best = (9e9, None); EP = 14; sch = torch.optim.lr_scheduler.OneCycleLR(opt, 6e-3, total_steps=EP * (len(tr) // 2048 + 1))
for ep in range(EP):
    for j in torch.randperm(len(tr)).split(2048): j = tr[j]; l = (nll(net, [x[j] for x in X]) * bw[j]).mean(); opt.zero_grad(); l.backward(); opt.step(); sch.step()
    with torch.no_grad(): v = float(np.average(torch.cat([nll(net, [x[j] for x in X]) for j in vi.split(8192)]).numpy(), weights=bw[vi].numpy()))
    if v < best[0]: best = (v, {k: x.clone() for k, x in net.state_dict().items()})
net.load_state_dict(best[1]); print("pairs", len(tr), len(vi), "held-out nll", round(best[0], 4), "| lengths km", net.L.exp().detach().numpy().round(), "lat km", net.M.exp().detach().numpy().round(), "hours", net.t.exp().detach().numpy().round(1), "| waves: lat km", net.wM.exp().detach().numpy().round(), "chord km", net.wL.exp().detach().numpy().round(), "hours", net.wt.exp().detach().numpy().round(), "rad/day", net.wo.detach().numpy().round(2))
if not os.environ.get("DEV"): np.savez(os.path.join(HERE, "kernels4.npz"), mu=mu_, sg=sg_, V=V, lam=lam, **{k.replace(".", "_"): x.numpy() for k, x in net.state_dict().items()})
J = prep(rows(*((2022, 2023) if os.environ.get("DEV") else (2020, 2021)), 6)); Y = tens(J); q, L, D = J["q"], J["L"], J["D"]; day = np.unique(J["day"], return_inverse=True)[1]; nd = day.max() + 1; near = (L == 0) & (D >= 100) & (D < 1000)
with torch.no_grad(): rho = torch.cat([net.rho(*[x[j] for x in Y[:6]]) for j in torch.arange(len(q)).split(8192)]).numpy()
W = np.random.default_rng(1).multinomial(nd, np.ones(nd) / nd, 300).astype(float); crps = lambda s, y: s * ((y / s) * (2 * norm.cdf(y / s) - 1) + 2 * norm.pdf(y / s) - 1 / np.sqrt(np.pi)); miss = []
def ci(x, y, g): X_, Y_ = np.bincount(day[g], x[g], nd), np.bincount(day[g], y[g], nd); r = 100 * (W @ X_ / (W @ Y_) - 1); return f"{100*(X_.sum()/Y_.sum()-1):+.1f} [{np.quantile(r,.025):+.1f},{np.quantile(r,.975):+.1f}]"
z = J["r"]["z"][:, lv]; ab = np.abs(J["r"]["lat"][J["a"]]); print("judge pairs", len(q))
for i, v in enumerate("uvT"):
    for h, j0 in ((20, 1), (24, 5), (30, 11)):
        c = i * 12 + j0; dy = J["dy"][:, c]; sa, sb = J["r"]["sd"][J["a"], lv[c]], J["r"]["sd"][J["b"], lv[c]]; S = {k: np.sqrt(np.maximum(sa**2 + sb**2 - 2 * r * sa * sb, 1e-4)) for k, r in dict(same=1., indep=0., net=rho[:, c]).items()}; F = {k: crps(x, dy) for k, x in S.items()}
        rq = np.array([np.sqrt((S["net"][q == b]**2).mean() / (dy[q == b]**2).mean()) if (q == b).sum() > 200 else np.nan for b in range(NB)]); pv = [100 * (F["net"][q == b].mean() / F["indep"][q == b].mean() - 1) if (q == b).sum() > 200 else np.nan for b in range(NB)]
        use = [b for b in range(NB) if np.isfinite(rq[b]) and names[b] not in ("0-100", "4000-7000", "216h", "240h")]; bad = [f"{names[b]}:{rq[b]:.2f}" for b in use if not .9 <= rq[b] <= 1.1]; miss += [f"{v}{h} {x}" for x in bad]
        bt = " ".join(f"{t_}:{np.sqrt((S['net'][g]**2).mean()/(dy[g]**2).mean()):.2f}" for t_, g in (("<25", near & (ab < 25)), ("25-50", near & (ab >= 25) & (ab < 50)), (">50", near & (ab >= 50))))
        print(f"== {v} {h} km | 100-1000 km: vs same {ci(F['net'], F['same'], near)} | vs indep {ci(F['net'], F['indep'], near)} | size {np.nanmin(rq[use]):.2f}-{np.nanmax(rq[use]):.2f} out {bad} | by |lat| {bt} | worst bin vs indep {np.nanmax(pv):+.1f}\n   size", " ".join(f"{n_}:{x:.2f}" for n_, x in zip(names, rq)), "\n   vs indep", " ".join(f"{n_}:{x:+.0f}" for n_, x in zip(names, pv)))
print("sizes outside .90-1.10:", len(miss), miss)
