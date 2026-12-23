"""Nonlinear version of the same question, mode O (true 9-18 km given): small nets of equal size (2 x 256, SiLU, AdamW 1e-3, batch 1024),
fit 2005-2019, epoch chosen on 2020-21, DEV 2022-23 only looked at, day bootstrap. All get place, season, solar hour, QBO30/50, ENSO.
 chain   16-18 -> 20-34 -> 36-74 (mean + sd per height, one residual correlation matrix per link), as served
 skip    same two nets, but they also see 9-18 and 9-34
 direct  ONE net 9-18 -> 20-74 at once (mean + sd, one residual correlation matrix)
 height  ONE net with height as an input, 9-18 + height -> T, U, V at that height (mean + sd, same kind of correlation matrix)
 gen     ONE generative net, 9-18 + 24 random numbers -> whole 20-74 column, trained on the 2-member CRPS + energy score of the column
PASS RULE (before running): a one-model form is worth a full run if it beats 'chain' by >= 2 % CRPS in any band or >= 5 % on a joint measure,
interval below 0, nothing worse by > 1 %."""
from om import *
import torch, time
torch.set_num_threads(2); torch.manual_seed(int(sys.argv[1]) if len(sys.argv) > 1 else 0); SEED = torch.initial_seed(); M = 50; t0 = time.time()
tr, te = load(2005, 2021), load(2022, 2023); q = np.load(C + "/anom.npz"); D = 3 * NZ; yr = tr["day"].astype("datetime64[D]").astype("datetime64[Y]").astype(int) + 1970
def cond(d): return np.c_[leg(d["lat"], 4)[:, 1:], np.cos(np.radians(d["lat"])), seas(d["doy"], 2)[:, 1:], seas(d["doy"], 1)[:, 1:] * np.sin(np.radians(d["lat"]))[:, None],
                                np.cos(2 * np.pi * (d["hour"] / 24 + d["lon"] / 360)), np.sin(2 * np.pi * (d["hour"] / 24 + d["lon"] / 360)), np.cos(np.radians(d["lon"])), np.sin(np.radians(d["lon"])), d["slow"][:, :3]].astype("f4")
R = q["R"]; mu, sd = R.mean(0), R.std(0); T = lambda a: torch.from_numpy(np.ascontiguousarray(a, "f4")); ctr, cte = cond(tr), cond(te)[::2]; cm, cs = ctr.mean(0), ctr.std(0); X = T((R - mu) / sd); Ct = T((ctr - cm) / cs)
Xe, Ce = T((q["Rt"][::2] - mu) / sd), T((cte - cm) / cs); day, n = te["day"][::2], len(Xe); fit, val = np.flatnonzero(yr <= 2019), np.flatnonzero(yr >= 2020); R = None
def net(i, o): return torch.nn.Sequential(torch.nn.Linear(i, 256), torch.nn.SiLU(), torch.nn.Linear(256, 256), torch.nn.SiLU(), torch.nn.Linear(256, o))
def cg(y, m, s): z = (y - m) / s; return s * (z * torch.erf(z / 2 ** .5) + 2 * torch.exp(-z * z / 2) / (2 * np.pi) ** .5 - 1 / np.pi ** .5)
def ms(o): m, s = o.chunk(2, -1); return m, torch.nn.functional.softplus(s) + .03
def train(nt, loss, ep=14):
    op = torch.optim.AdamW(nt.parameters(), 1e-3, weight_decay=1e-2); sc = torch.optim.lr_scheduler.OneCycleLR(op, 2e-3, total_steps=ep * (len(fit) // 1024)); best = (9e9, None); g = np.random.default_rng(SEED)
    for e in range(ep):
        p = g.permutation(fit)
        for k in range(len(fit) // 1024): l = loss(p[k * 1024:(k + 1) * 1024]); op.zero_grad(); l.backward(); op.step(); sc.step()
        with torch.no_grad(): v = float(np.mean([loss(val[k:k + 2048]).item() for k in range(0, len(val), 2048)]))
        if v < best[0]: best = (v, {a: b.clone() for a, b in nt.state_dict().items()}, e)
    nt.load_state_dict(best[1]); print("  best epoch", best[2], "val %.4f" % best[0], round(time.time() - t0), "s", flush=True); return nt
def link(I, O):
    nt = net(len(I) + Ct.shape[1], 2 * len(O)); train(nt, lambda r: cg(X[r][:, O], *ms(nt(torch.cat([X[r][:, I], Ct[r]], 1)))).mean())
    with torch.no_grad(): m, s = ms(nt(torch.cat([X[val][:, I], Ct[val]], 1))); K = torch.linalg.cholesky(torch.corrcoef(((X[val][:, O] - m) / s).T) + 1e-4 * torch.eye(len(O)))
    return nt, I, O, K
def draw(links):
    g = torch.Generator().manual_seed(7); o = Xe[:, None].expand(-1, M, -1).clone(); o[:, :, ix(np.arange(10, NZ))] = 0
    with torch.no_grad():
        for nt, I, O, K in links: m, s = ms(nt(torch.cat([o[:, :, I], Ce[:, None].expand(-1, M, -1)], 2))); o[:, :, O] = m + s * (torch.randn(m.shape, generator=g) @ K.T)
    return o.numpy()
LO, T3, MI, UPi, HI = ix(LOW), ix(TOP3), ix(MID), ix(UP), ix(np.arange(10, NZ)); M18, L34 = np.r_[ix([9]), MI], ix(np.arange(18))
def height():
    zf = T(np.c_[(Z[10:] - 47) / 16, *[f(np.pi * k * (Z[10:] - 20) / 54) for k in range(1, 7) for f in (np.sin, np.cos)]]); nz = len(zf); nt = net(30 + Ct.shape[1] + zf.shape[1], 6)
    def full(x, c): b = torch.cat([x[:, LO], c], 1); o = nt(torch.cat([b[:, None].expand(-1, nz, -1), zf[None].expand(len(b), -1, -1)], 2)); return o[..., :3].transpose(1, 2).reshape(len(b), -1), torch.nn.functional.softplus(o[..., 3:]).transpose(1, 2).reshape(len(b), -1) + .03
    def loss(r): h = np.random.default_rng(int(r[0])).integers(0, nz, len(r)); o = nt(torch.cat([X[r][:, LO], Ct[r], zf[h]], 1)); y = torch.stack([X[r, 10 + h + NZ * v] for v in range(3)], 1); return cg(y, o[:, :3], torch.nn.functional.softplus(o[:, 3:]) + .03).mean()
    train(nt, loss, 28)
    with torch.no_grad():
        m, s = full(X[val], Ct[val]); K = torch.linalg.cholesky(torch.corrcoef(((X[val][:, HI] - m) / s).T) + 1e-4 * torch.eye(len(HI))); m, s = full(Xe, Ce)
        o = Xe[:, None].expand(-1, M, -1).clone(); o[:, :, HI] = m[:, None] + s[:, None] * (torch.randn(n, M, len(HI), generator=torch.Generator().manual_seed(7)) @ K.T); return o.numpy()
def gen():
    nt = net(30 + Ct.shape[1] + 24, len(HI)); f = lambda x, c, e: nt(torch.cat([x[:, LO], c, e], 1))
    def loss(r):
        y = X[r][:, HI]; a, b = (f(X[r], Ct[r], torch.randn(len(r), 24)) for _ in range(2)); nrm = lambda d: (d ** 2).mean(1).add(1e-6).sqrt()
        return (.5 * ((a - y).abs() + (b - y).abs()) - .5 * (a - b).abs()).mean() + (.5 * (nrm(a - y) + nrm(b - y)) - .5 * nrm(a - b)).mean()
    train(nt, loss, 20)
    with torch.no_grad(): o = Xe[:, None].expand(-1, M, -1).clone(); o[:, :, HI] = torch.stack([f(Xe, Ce, torch.randn(n, 24)) for _ in range(M)], 1); return o.numpy()
Rt = q["Rt"][::2]; Tb = tr["X"][:, 0].mean(0); dz = np.gradient(Z.astype(float)); HB = {"20-26": (20, 26), "28-34": (28, 34), "36-48": (36, 48), "50-60": (50, 60), "62-74": (62, 74)}
def crps(x, y): s = np.sort(x, 1); w = (2 * np.arange(1, M + 1) - M - 1)[None, :, None]; return np.abs(x - y[:, None]).mean(1) - (s * w).sum(1) / (M * (M - 1))
FN = {}; col = lambda v, h: NZ * v + int(np.flatnonzero(Z == h)[0])
for v in (1, 0):
    for a, b in ((16, 20), (14, 24), (34, 36), (30, 40), (18, 40), (24, 60)): w = np.zeros(D, "f4"); w[col(v, b)], w[col(v, a)] = 1, -1; FN[f"{'TU'[v]}{b}-{'TU'[v]}{a}"] = w
for a, b in ((14, 24), (28, 40), (9, 34), (9, 50), (9, 70)): w = np.zeros(D, "f4"); k = np.flatnonzero((Z >= a) & (Z <= b)); w[k] = 100 * 34.16 * dz[k] / Tb[k] ** 2; FN[f"dlnp {a}-{b}"] = w
FW = np.stack(list(FN.values()), 1)
def score(o):
    o = o * sd + mu; r = {}; c = np.concatenate([crps(o[:, :, i:i + 19], Rt[:, i:i + 19]) for i in range(0, D, 19)], 1)
    for v in range(3):
        for b, (l, h) in HB.items(): r[f"{'TUV'[v]} {b}"] = c[:, NZ * v + np.flatnonzero((Z >= l) & (Z <= h))].mean(1)
    f = crps(o @ FW, Rt @ FW); r.update({k: f[:, i] for i, k in enumerate(FN)}); Y, y = o[:, :, HI] / sd[HI], Rt[:, HI] / sd[HI]; e = np.sqrt(((Y - y[:, None]) ** 2).mean(2)).mean(1)
    r["energy 20-74"] = e - .5 * np.mean([np.sqrt(((Y - np.roll(Y, k, 1)) ** 2).mean(2)).mean(1) for k in range(1, 13)], 0); return r
FM = {"chain": lambda: draw([link(T3, MI), link(M18, UPi)]), "skip": lambda: draw([link(LO, MI), link(L34, UPi)]), "direct": lambda: draw([link(LO, HI)]), "height": height, "gen": gen}
nm = sys.argv[2]                                   # one form per run (about a minute); "table" compares the saved ones
if nm != "table": print(nm); np.savez(C + f"/p3_s{SEED}_{nm}.npz", **score(FM[nm]())); sys.exit()
S = {k: dict(np.load(C + f"/p3_s{SEED}_{k}.npz")) for k in FM}
rat = dayboot(day); g = lambda r: "%+6.1f[%+5.1f,%+5.1f]" % tuple(100 * (x - 1) for x in r); O = ["skip", "direct", "height", "gen"]; print(f"seed {SEED} n {n}\n{'':24}chain, then % change:", O)
for k in S["chain"]: print(f"{k:16}{S['chain'][k].mean():7.3f}", *[g(rat(S[m][k], S["chain"][k])) for m in O])
