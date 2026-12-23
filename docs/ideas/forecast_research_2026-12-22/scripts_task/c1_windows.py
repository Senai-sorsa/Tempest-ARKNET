"""C1. Several days from one run: 'is ANY / are ALL of the next 7 days calm enough'. Real same-run series, West Texas and Denver boxes (one point per lead, the box stands for the site).
Per start: leads 24..168 h; outcome = strongest wind 0-12 km below X. Margins per region x lead x height (regression on HRES, residual sd) and the height copula per lead are fitted on 2016-2020; look 2021-2022.
Members joined over the leads in four ways: 'same seed' (what the tool gives when the default seed is used at each time: identical normals), 'independent' (a new seed each time),
'AR' (corr rho^(lag) with rho = 0.15 as measured in a1), 'half' (rho 0.5, a guess someone might make).
KILL RULE (before the run): joining matters if 'same seed' or 'independent' misstates the rate of an ANY or ALL event by > .05 on average (CI over starts), or loses > 5 % Brier score to the best way."""
import numpy as np
from tempest.profiles.to_heights import HEIGHTS as H
k12 = H <= 12000; rng = np.random.default_rng(0); LS = np.arange(24, 169, 24); N = 400; REPS = 6
def get(reg, ys):
    o = []
    for y in ys:
        a = np.load(f"data/{reg}/{y}.npz"); v = a["valid"].astype("datetime64[h]"); k = v < np.datetime64("2023-01-01"); L = a["lead_hours"]
        o.append([q[k] for q in (v - L.astype("timedelta64[h]"), L, a["hres"][:, :2][..., k12].reshape(len(v), -1), a["obs"][:, :2][..., k12].reshape(len(v), -1))])
    return [np.concatenate(q) for q in zip(*o)]
spd = lambda x: np.hypot(x[..., :k12.sum()], x[..., k12.sum():]).max(-1)
ways = {"same seed": np.ones((7, 7)), "independent": np.eye(7), "AR .15": .15 ** np.abs(np.subtract.outer(range(7), range(7))), "half": .5 ** np.abs(np.subtract.outer(range(7), range(7)))}
CW = {k: np.linalg.cholesky(v + 1e-6 * np.eye(7)) for k, v in ways.items()}; OUT = {k: [] for k in ways}; TR, ST = [], []
for reg in ("modeF_ens", "modeF_ens_denver"):
    tr, te = get(reg, range(2016, 2021)), get(reg, (2021, 2022)); par = {}
    for L in LS:
        m = tr[1] == L; x, y = tr[2][m], tr[3][m]; mx, my = x.mean(0), y.mean(0); b = ((x - mx) * (y - my)).mean(0) / ((x - mx) ** 2).mean(0); e = y - my - b * (x - mx); par[L] = mx, my, b, np.linalg.cholesky(np.cov(e.T) + 1e-4 * np.eye(e.shape[1]))
    for t in np.unique(te[0]):
        idx = [np.flatnonzero((te[0] == t) & (te[1] == L)) for L in LS]
        if min(map(len, idx)) < 1: continue
        for r in range(REPS):
            pick = [rng.choice(i) for i in idx]; zz = rng.standard_normal((N, 7, 2 * k12.sum()))
            f = [par[L][1] + par[L][2] * (te[2][i] - par[L][0]) for L, i in zip(LS, pick)]
            for w in ways:
                z = np.einsum("ab,nbk->nak", CW[w], zz); OUT[w].append(np.stack([spd(f[a] + z[:, a] @ par[L][3].T) for a, L in enumerate(LS)], 1))
            TR.append([spd(te[3][i]) for i in pick]); ST.append(str(t)[:10])
TR = np.array(TR); u, st = np.unique(ST, return_inverse=True); J = np.random.default_rng(1).integers(0, len(u), (500, len(u)))
print("starts", len(u), "series", len(TR))
bs = lambda x: np.quantile((lambda s, n: s[J].sum(1) / n[J].sum(1))(np.bincount(st, x), np.bincount(st)), [.025, .975])
for X in (25, 30, 35, 40, 50):
    for d in (3, 7):
        for nm, f in (("ANY", np.any), ("ALL", np.all)):
            o = f(TR[:, :d] < X, 1).astype(float); line = f"X {X} first {d} days {nm} calm: seen {o.mean():.2f} "; B = {}
            for w in ways:
                p = np.array([f(q[:, :d] < X, 1).mean() for q in OUT[w]]); lo, hi = bs(p - o); B[w] = ((p - o) ** 2).mean(); line += f"| {w} told {p.mean():.2f} (told-seen {p.mean()-o.mean():+.2f} [{lo:+.2f},{hi:+.2f}]) Brier {B[w]:.4f} "
            print(line + f"| same seed vs independent Brier {100*B['same seed']/B['independent']-100:+.0f} %")
