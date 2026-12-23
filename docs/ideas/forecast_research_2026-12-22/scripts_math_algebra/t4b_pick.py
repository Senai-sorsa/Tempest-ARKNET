"""T4b (variant 2 after t4: the rank step passes the rule but doubles the shear error, because it cuts whole smooth profiles into steps).
Pick n WHOLE profiles from a pool of 400 plain draws so that they stand on evenly spaced quantiles in many features at once (swap search).
Features: every 6th column, layer means u, v, T, RH over 6 layers, wind along the two diagonals over the drift layer. The four outcomes are not features
(mean T 0-5 km and drift are close relatives of features; max wind and max shear are not).
RULE (before the run): as t4 (n = 10 beats plain n = 40 in >= 3 of 4 outcomes, CRPS surplus <= 1/3) AND no outcome worse than plain n = 10."""
import t4_members as m, time
from common import *
rng = np.random.default_rng(1); W = [layer(v, a, c) for v in VAR for a, c in ((10, 500), (501, 2000), (2001, 5000), (5001, 9000), (9001, 12000), (12001, 18000))]
W += [(layer("u", 10, 12000) + s * layer("v", 10, 12000)) for s in (1, -1)] + [layer(v, 10, 12000) for v in "uv"] + [layer("T", 10, 5000)]
G = np.concatenate([np.eye(D)[::6], np.array(W)]); G /= np.sqrt(np.einsum("ij,jk,ik->i", G, m.C, G))[:, None]


def pick(n, reps, pool=400, it=4000):
    z = rng.standard_normal((reps, pool, D)) @ m.A.T; f = z @ G.T
    q = m.norm.ppf((np.arange(n) + .5) / n)[None, :, None]; a = np.arange(reps)
    S = np.argsort(rng.random((reps, pool)), 1)[:, :n]
    cost = lambda S: ((np.sort(np.take_along_axis(f, S[..., None], 1), 1) - q) ** 2).mean((1, 2))
    c = cost(S)
    for _ in range(it):
        S2 = S.copy(); S2[a, rng.integers(0, n, reps)] = rng.integers(0, pool, reps)
        c2 = cost(S2); w = c2 < c; S[w] = S2[w]; c[w] = c2[w]
    return np.take_along_axis(z, S[..., None], 1)


for n in (10, 20):
    t0 = time.time(); z = np.concatenate([pick(n, 100) for _ in range(6)]); dt = (time.time() - t0) / 600
    B = (m.stats(m.out(m.mean + m.sd * z)) - m.R) / m.sc; q = np.sqrt((B ** 2).mean(0)); r = np.sqrt((q ** 2).mean(0))
    F = np.concatenate([(z[i:i + 20, :, ::8, None] <= m.gx).mean(1) for i in range(0, 600, 20)]); s = ((F - m.P) ** 2).sum(-1).mean() * (m.gx[1] - m.gx[0]) * np.sqrt(np.pi)
    print(f"\nPICK n = {n}: {1000 * dt:.0f} ms per ensemble, CRPS surplus {s:.4f} (plain {1 / n:.4f})")
    for j, k in enumerate(m.names):
        print(f"{k:9s} pick {r[j]:.3f} | iid same n {m.t('iid', n)[j]:.3f}, iid 40 {m.t('iid', 40)[j]:.3f}, iid 80 {m.t('iid', 80)[j]:.3f} | parts m{q[0, j]:.3f} s{q[1, j]:.3f} q{q[2, j]:.3f}; bias m{B[:, 0, j].mean():+.3f} s{B[:, 1, j].mean():+.3f} q{B[:, 2, j].mean():+.3f}")
