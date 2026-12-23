"""Q3: is the 16-18 km u-v-T structure of members like the balloons', and what does the difference cost at 19-34 km? Usage: structure.py a|b|c
Part 1: correlations of standardised deviations, 9 numbers (u, v, T at 16, 17, 18 km): members about their mean vs balloon minus ensemble mean. In a calibrated ensemble the two matrices agree.
Part 2: arms that keep every level's 100 values and only change which member holds which value:
  model     as is
  balloon9  9 x 9 dependence moved to that of the b5 2019-21 balloon residuals (closest linear map, own station left out, |lat| kernel 15 deg)
  within    the same map, but the 18 km values stay fixed and only 16-17 km re-ordered (what the extension reads beyond the 18 km value)
  climrank  order copied from 50 real climatology soundings of the station (members 0-49 only, scored against model members 0-49)
  shuffled  no dependence at all: every level and variable shuffled by itself (how much the score can react to structure)
Same extension noise in all arms, 2 seeds. b5 result = out of station; DEV = look."""
from ua import *
s = sys.argv[1]; NM = [f"{v}{z}" for v in VARS for z in (16, 17, 18)]
def get(nm):
    c, ix, ot, oe, ck = rows(nm); X = members(nm, s, ix); t = np.concatenate([X[v][:, :, IC] for v in VARS], 2); y = np.concatenate([ot[v] for v in VARS], 1); k = np.concatenate([ck[v] for v in VARS], 2); return c, t, y, oe, k
D = {nm: get(nm) for nm in ("b5", "dev")}
def cor(E, r, w):
    wm = np.repeat(w, E.shape[1]); a = np.cov(E.reshape(-1, 9).T, aweights=wm); b = np.cov(r.T, aweights=w); n = lambda S: S / np.sqrt(np.outer(np.diag(S), np.diag(S))); return n(a), n(b)
def dev(nm): c, t, y, _, _ = D[nm]; return PS.std(t), (y - t.mean(1)) / t.std(1, ddof=1)
PAIR = [(0, 1), (1, 2), (0, 2), (3, 4), (4, 5), (3, 5), (6, 7), (7, 8), (6, 8), (2, 8), (5, 8), (2, 5), (0, 8), (3, 8)]
for nm in D:
    E, r = dev(nm); st = D[nm][0].station.to_numpy(); i = np.arange(len(r)); f = lambda i: np.array([np.corrcoef(r[i].T)[p] for p in PAIR]); a, b = cor(E, r, np.ones(len(r))); lo, hi = bootci(f, st, 300)
    print(f"{nm} msw3{s}: {len(r)} cases. pair: members | balloon residuals [station bootstrap]"); print("  " + "\n  ".join(f"{NM[p]}-{NM[q]}: {a[p, q]:+.2f} | {b[p, q]:+.2f} [{lo[j]:+.2f},{hi[j]:+.2f}]" + ("  OUTSIDE" if not lo[j] <= a[p, q] <= hi[j] else "") for j, (p, q) in enumerate(PAIR)), flush=True)
root = lambda S, p: (lambda v, Q: (Q * np.clip(v, 1e-6, None) ** p) @ Q.T)(*np.linalg.eigh(S)); srt = lambda x, k: np.take_along_axis(np.sort(x, 1), k.argsort(1).argsort(1), 1); Ef, rf = dev("b5"); cf = D["b5"][0]
def moved(c, E):
    out = np.empty_like(E); st = c.station.to_numpy(); la = c.lat.abs().to_numpy(); lf = cf.lat.abs().to_numpy()
    for q in np.unique(st):
        m = st == q; w = np.exp(-.5 * ((lf - la[m][0]) / 15) ** 2) * (cf.station.to_numpy() != q); a, b = cor(Ef, rf, w); h, hi = root(a, .5), root(a, -.5); out[m] = E[m] @ (hi @ root(h @ b @ h, .5) @ hi)
    return out
def score(c, t, oe, M):
    o = {}
    for seed in (11, 12):
        e = ext(c, {v: t[:, :M, 3 * i:3 * i + 3] for i, v in enumerate(VARS)}, seed)
        for v in VARS:
            q = cr(e[v], oe[v])
            for b in BD: o[f"{v} {b}"] = o.get(f"{v} {b}", 0) + band(q, b) / 2
    return o
for nm in D:
    c, t, y, oe, k = D[nm]; E, _ = dev(nm); K = moved(c, E); a = srt(t, K); w = a.copy()
    for v in range(3):      # keep the pairing of the 18 km values: shift 16-17 km by the change relative to the 18 km level only
        for j in (0, 1): w[:, :, 3 * v + j] = srt(t[:, :, 3 * v + j:3 * v + j + 1], (K - K[:, :, [3 * v + 2]] + E[:, :, [3 * v + 2]])[:, :, 3 * v + j:3 * v + j + 1])[:, :, 0]
    A = {"balloon9": (a, 100, slice(None)), "within": (w, 100, slice(None)), "shuffled": (np.random.default_rng(4).permuted(t, axis=1), 100, slice(None))}; ok = np.isfinite(k).all((1, 2)); h = t[:, :50]; A["climrank"] = (srt(h[ok], k[ok]), 50, ok)
    ref = score(c, t, oe, 100); r5 = score(c[ok].reset_index(drop=True), h[ok], {v: oe[v][ok] for v in VARS}, 50); print(f"\n{nm} msw3{s}: CRPS change vs the model's own order, % (climrank n {ok.sum()})")
    R = {}
    for g, (x, M, i) in A.items(): R[g] = score(c[i].reset_index(drop=True), x, {v: oe[v][i] for v in VARS}, M)
    ch, c5 = PS.boots(c.station.to_numpy()), PS.boots(c.station.to_numpy()[ok])
    for q in ref: print(f"{q:8s} " + "  ".join(f"{g} {(c5 if g == 'climrank' else ch)(R[g][q], (r5 if g == 'climrank' else ref)[q])}" for g in A), flush=True)
