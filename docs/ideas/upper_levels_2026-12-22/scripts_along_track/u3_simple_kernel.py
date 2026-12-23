"""ADDITION to u1 (same fit, same seeds): one plain kernel for all heights and the kernel the corridor already uses below 18 km, against the fitted fields.
Noise of T above 34 km at two places at once: how far does it reach? SABER scans of one day (successive scans some hundred km apart along the orbit, next orbit 24 deg further).
Noise = SABER T at 36-76 km minus a net's mean given the same scan's T at 18-34 km, place, day, local time (what F1a would leave with perfect input). Mean / spread net and kernels fitted 2005-2017, stopped on 2018-19, judge 2020-21 (DEV=1: 2022-23, look only).
Kernels as in c4 (fields with place-dependent weights + planetary-wave fields); served corridor = SAME noise at every distance.
RULE (before the run): PASS if at 40, 50, 60, 70 km (a) size of the T difference drawn / seen .90-1.10 in every distance bin 200-4000 km; (b) CRPS of the difference >= 5 % below both same and independent noise over 200-1000 km, no bin worse than either by > 1 %.
Time: SABER days are 10 days apart, so hours come from night-to-night lidar pairs (F1a residual with MERRA-2 input, 2019-21), see u2_lidar_nights.py.
Usage: u1_above34.py   (cwd = repo root)"""
import sys, os, glob, numpy as np, torch
from scipy.stats import norm
HERE = os.path.dirname(os.path.abspath(__file__)); torch.manual_seed(0); T = lambda x: torch.tensor(np.asarray(x), dtype=torch.float32); lo, hi = np.arange(18, 35, 2), np.arange(36, 77, 2); nz = len(hi)
def load(y0, y1):
    o = []
    for y in range(y0, y1 + 1):
        assert y <= 2023
        for f in sorted(glob.glob(f"data/raw/sat_d8/saber/{y}_*.npz")):
            d = dict(np.load(f)); z = d["z_km"].astype(int); t = d["T"].astype(np.float32); t[(t < 120) | (t > 350)] = np.nan; c = t[:, [int(np.flatnonzero(z == h)[0]) for h in (*lo, *hi)]]; ok = np.isfinite(c).all(1); doy = int(f[-7:-4])
            o.append((c[ok], d["lat"][ok], d["lon"][ok], d["sec"][ok] / 3600., np.full(ok.sum(), doy), np.full(ok.sum(), y * 1000 + doy)))
    c, lat, lon, h, doy, day = map(np.concatenate, zip(*o)); return dict(X=c[:, :len(lo)], Y=c[:, len(lo):], lat=lat.astype(float), lon=lon.astype(float), h=h.astype(float), doy=doy, day=day)
def feat(r):
    a = np.radians(r["lat"]); p = 2 * np.pi * r["doy"] / 365.25; s = 2 * np.pi * (r["h"] + r["lon"] / 15) / 24; w = np.sin(a)
    return np.c_[w, np.abs(w), np.cos(3 * a), np.cos(p) * w, np.sin(p) * w, np.cos(2 * p), np.sin(2 * p), np.cos(p), np.sin(p), np.cos(s), np.sin(s), np.cos(2 * s), np.sin(2 * s)]
A, B, C = load(2005, 2017), load(2018, 2019), load(*((2022, 2023) if os.environ.get("DEV") else (2020, 2021))); print("scans", *[len(r["lat"]) for r in (A, B, C)])
g = np.c_[feat(A), A["X"]]; m0, s0 = g.mean(0), g.std(0) + 1e-6; ym, ys = A["Y"].mean(0), A["Y"].std(0); Z = {i: T((np.c_[feat(r), r["X"]] - m0) / s0) for i, r in zip("ABC", (A, B, C))}; Q = {i: T((r["Y"] - ym) / ys) for i, r in zip("ABC", (A, B, C))}
mlp = lambda a, b, w=96: torch.nn.Sequential(torch.nn.Linear(a, w), torch.nn.SiLU(), torch.nn.Linear(w, w), torch.nn.SiLU(), torch.nn.Linear(w, b))
net = mlp(g.shape[1], 2 * nz); opt = torch.optim.AdamW(net.parameters(), 2e-3, weight_decay=1e-3); best = (9e9, None); EP = 12; sch = torch.optim.lr_scheduler.OneCycleLR(opt, 4e-3, total_steps=EP * (len(Z["A"]) // 1024 + 1))
def nl(x, y): o = net(x); s = o[:, nz:].clamp(-4, 2); return (s + .5 * ((y - o[:, :nz]) * torch.exp(-s))**2).mean()
for ep in range(EP):
    for j in torch.randperm(len(Z["A"])).split(1024): l = nl(Z["A"][j], Q["A"][j]); opt.zero_grad(); l.backward(); opt.step(); sch.step()
    with torch.no_grad(): v = float(nl(Z["B"], Q["B"]))
    if v < best[0]: best = (v, {k: x.clone() for k, x in net.state_dict().items()})
net.load_state_dict(best[1])
for i, r in zip("ABC", (A, B, C)):
    with torch.no_grad(): o = net(Z[i]).numpy()
    r["sd"] = np.exp(o[:, nz:].clip(-4, 2)) * ys; r["r"] = r["Y"] - (o[:, :nz] * ys + ym); r["z"] = (r["r"] / r["sd"]).clip(-6, 6)
print("noise sd K at 40/50/60/70 km", C["sd"][:, [2, 7, 12, 17]].mean(0).round(1), "| var z judge", (C["z"]**2).mean(0)[[2, 7, 12, 17]].round(2))
lam, V = np.linalg.eigh(np.corrcoef(A["z"].T)); lam, V = lam[::-1].copy(), V[:, ::-1].copy(); W0 = T(V**2 * lam / (V**2 * lam).sum(1, keepdims=True)); DB = np.array([0, 200, 350, 600, 1000, 1500, 2500, 4000, 7000, 20016]); NB = len(DB) - 1; names = [f"{a}-{b}" for a, b in zip(DB[:-1], DB[1:])]
def gc(a, b, c, e): a, b, c, e = map(np.radians, (a, b, c, e)); s = np.sin((c - a) / 2)**2 + np.cos(a) * np.cos(c) * np.sin((e - b) / 2)**2; return 12742 * np.arcsin(np.sqrt(s.clip(0, 1)))
def pairs(r, seed=0, cap=40):  # same day, less than 2 h apart; per day and distance bin at most cap*bin pairs
    rng = np.random.default_rng(seed); P = []
    for dy in np.unique(r["day"]):
        g = np.flatnonzero(r["day"] == dy); a, b = np.triu_indices(len(g), 1); a, b = g[a], g[b]; w = np.abs(r["h"][a] - r["h"][b]) < 2; a, b = a[w], b[w]; D = gc(r["lat"][a], r["lon"][a], r["lat"][b], r["lon"][b]); q = np.digitize(D, DB) - 1
        for k in range(NB): j = np.flatnonzero(q == k); j = rng.permutation(j)[:cap * 4]; P.append(np.c_[a[j], b[j], D[j]])
    P = np.concatenate(P); return P[:, 0].astype(int), P[:, 1].astype(int), P[:, 2]
K, M = 5, 4
class Net(torch.nn.Module):
    def __init__(s, nf):
        super().__init__(); s.f = torch.nn.Sequential(torch.nn.Linear(nf, 32), torch.nn.SiLU(), torch.nn.Linear(32, (K + M + 1) * 6)); s.g = torch.nn.Parameter(torch.randn(6, nz) * .1); s.b = torch.nn.Parameter(torch.zeros(K + M + 1, nz))
        s.L = torch.nn.Parameter(torch.log(torch.linspace(300, 4000, K))); s.M = torch.nn.Parameter(torch.log(torch.linspace(600, 6000, K))); s.p = torch.nn.Parameter(torch.zeros(K)); s.wM = torch.nn.Parameter(torch.full((M,), 7.6)); s.wL = torch.nn.Parameter(torch.full((M,), 8.5))
    def w(s, F): return torch.log_softmax(s.f(F).view(-1, K + M + 1, 6) @ s.g + s.b, 1)
    def rho(s, Fa, Fb, D, dl, dn):
        c = (12742 * torch.sin((D / 12742).clamp(max=1.5708)))[:, None].clamp(min=1e-2); dl = dl[:, None]; m = torch.arange(1, M + 1)
        k = torch.cat([torch.exp(-(c / s.L.exp())**(2 * torch.sigmoid(s.p)) - (dl / s.M.exp())**2), torch.cos(m * dn[:, None]) * torch.exp(-(dl / s.wM.exp())**2 - (c / s.wL.exp())**2)], 1); return ((.5 * (s.w(Fa) + s.w(Fb)))[:, :K + M].exp() * k[:, :, None]).sum(1) @ W0.T
fs = lambda r: np.c_[feat(r)[:, :9], np.log(r["sd"])]; fm, fv = fs(A).mean(0), fs(A).std(0) + 1e-6
def prep(r, seed=0):
    a, b, D = pairs(r, seed); F = T((fs(r) - fm) / fv); return dict(a=a, b=b, D=D, q=np.digitize(D, DB) - 1, dy=r["r"][a] - r["r"][b], sa=r["sd"][a], sb=r["sd"][b], X=[F[a], F[b], T(D), T(np.abs(r["lat"][a] - r["lat"][b]) * 111.2), T(np.radians((r["lon"][b] - r["lon"][a] + 180) % 360 - 180))], day=r["day"][a], lat=np.abs(r["lat"][a]))
P = {i: prep(r) for i, r in zip("ABC", (A, B, C))}; cal = np.sqrt((A["z"]**2).mean(0)); print("pairs", {i: np.bincount(p["q"], minlength=NB).tolist() for i, p in P.items()})
n2 = Net(P["A"]["X"][0].shape[1]); opt = torch.optim.AdamW(n2.parameters(), 3e-3, weight_decay=1e-3); EP = 8; N = len(P["A"]["D"]); best = (9e9, None); sch = torch.optim.lr_scheduler.OneCycleLR(opt, 6e-3, total_steps=EP * (N // 2048 + 1)); tt = {i: [T(p["sa"]), T(p["sb"]), T(p["dy"])] for i, p in P.items()}
def nll(i, j): sa, sb, dy = [x[j] for x in tt[i]]; v = sa**2 + sb**2 - 2 * .995 * n2.rho(*[x[j] for x in P[i]["X"]]) * sa * sb; return (.5 * (v.log() + (dy**2 / v).clamp(max=60))).mean()
for ep in range(EP):
    for j in torch.randperm(N).split(2048): l = nll("A", j); opt.zero_grad(); l.backward(); opt.step(); sch.step()
    with torch.no_grad(): v = float(np.mean([float(nll("B", j)) for j in torch.arange(len(P["B"]["D"])).split(8192)]))
    if v < best[0]: best = (v, {k: x.clone() for k, x in n2.state_dict().items()})
n2.load_state_dict(best[1]); print("held-out nll", round(best[0], 4), "| lengths km", n2.L.exp().detach().numpy().round(), "lat km", n2.M.exp().detach().numpy().round(), "waves lat km", n2.wM.exp().detach().numpy().round(), "chord", n2.wL.exp().detach().numpy().round())
if False: np.savez(os.path.join(HERE, "x.npz"), fm=fm, fv=fv, V=V, lam=lam, **{k.replace(".", "_"): x.numpy() for k, x in n2.state_dict().items()})
c = P["C"]
with torch.no_grad(): rho = torch.cat([n2.rho(*[x[j] for x in c["X"]]) for j in torch.arange(len(c["D"])).split(8192)]).numpy()
day = np.unique(c["day"], return_inverse=True)[1]; nd = day.max() + 1; near = (c["D"] >= 200) & (c["D"] < 1000); W = np.random.default_rng(1).multinomial(nd, np.ones(nd) / nd, 400).astype(float); crps = lambda s, y: s * ((y / s) * (2 * norm.cdf(y / s) - 1) + 2 * norm.pdf(y / s) - 1 / np.sqrt(np.pi)); q = c["q"]; from scipy.optimize import least_squares
pa = P["A"]; za = A["z"]; RR = np.array([[(za[pa["a"][pa["q"] == b], k] * za[pa["b"][pa["q"] == b], k]).mean() / (za[:, k]**2).mean() for b in range(NB)] for k in range(nz)]); Dq = np.array([pa["D"][pa["q"] == b].mean() for b in range(NB)]); ch = lambda D: 12742 * np.sin(D / 12742 * 1.0)
one = least_squares(lambda p: (p[0] * np.exp(-(ch(Dq) / p[1])**p[2]) - RR).ravel(), [.8, 1200, 1.], bounds=([0, 50, .3], [1, 8000, 2])).x; print("one kernel, all heights: share, km, power", one.round(3)); r1 = one[0] * np.exp(-(ch(c["D"]) / one[1])**one[2]); r985 = np.exp(-(c["D"] / 985)**2)
def ci(x, y): X_, Y_ = np.bincount(day[near], x[near], nd), np.bincount(day[near], y[near], nd); r = 100 * (W @ X_ / (W @ Y_) - 1); return f"{100*(X_.sum()/Y_.sum()-1):+.1f} [{np.quantile(r,.025):+.1f},{np.quantile(r,.975):+.1f}]"
print("bins", *names)
for h in (40, 50, 60, 70):
    k = (h - 36) // 2; dy = c["dy"][:, k]; sa, sb = c["sa"][:, k], c["sb"][:, k]; S = {n: np.sqrt(np.maximum(sa**2 + sb**2 - 2 * r * sa * sb, 1e-3)) for n, r in dict(same=1., indep=0., net=rho[:, k], one=r1, k985=r985).items()}; F = {n: crps(s, dy) for n, s in S.items()}; z = C["z"][:, k]; f = lambda n: [round(float(np.sqrt((S[n][q == b]**2).mean() / (dy[q == b]**2).mean())), 2) for b in range(NB)]
    print(f"== T {h} km | 200-1000 km: vs same {ci(F['net'], F['same'])} | vs indep {ci(F['net'], F['indep'])}\n   link seen ", [round(float((z[c['a'][q == b]] * z[c['b'][q == b]]).mean() / (z**2).mean()), 2) for b in range(NB)], "\n   size net  ", f("net"), "\n   size one   ", f("one"), "\n   size L985  ", f("k985"), "\n   CRPS one vs net", ci(F["one"], F["net"]), "| L985 (corridor kernel below 18 km) vs net", ci(F["k985"], F["net"]), "\n   size same ", f("same"), "\n   size indep", f("indep"), "\n   CRPS vs same / indep", " ".join(f"{100*(F['net'][q==b].mean()/F['same'][q==b].mean()-1):+.0f}/{100*(F['net'][q==b].mean()/F['indep'][q==b].mean()-1):+.0f}" for b in range(NB)), "| size by |lat|", " ".join(f"{a}-{e}:{np.sqrt((S['net'][g]**2).mean()/(dy[g]**2).mean()):.2f}" for a, e in ((0, 25), (25, 50), (50, 90)) for g in [near & (c['lat'] >= a) & (c['lat'] < e)]))
