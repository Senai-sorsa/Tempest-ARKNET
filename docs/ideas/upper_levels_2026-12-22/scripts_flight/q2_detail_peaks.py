"""Repair of q1: 2-10 km, the added detail makes the largest 100 m wind change 22-50 % too big though its rms is right.
Suspects: patchiness s too large, or neighbouring segments wrongly independent. Both are measured on 2017-18 sondes as the spread and neighbour
likeness of log(segment rms of the detail), against draws with s = 0 (chance part). New s and neighbour likeness r are then fixed from 2017-18
(grid: s .1-.6, r 0-.9, smallest miss on peak mean / 95 % / 99 % at 100, 200, 500 m + log spread) and judged ONCE on 2019.
Rule, set before: 2019 peaks (mean, 95 %) at 100 and 200 m within .9-1.1 in every band changed, rms within .95-1.05 at 100-500 m."""
import glob, sys
import numpy as np
sys.path.insert(0, "scripts/global"); sys.path.insert(0, ".")
src = open("docs/ideas/upper_levels_2026-12-22/scripts_flight/q1_detail_on_recipe.py", encoding="utf8").read().split('print("PART 1')[0]; exec(src)
P = [np.load(f) for f in sorted(glob.glob("data/kit/rebuild/gx21_raw/*.npz"))]
def get(ys, cap=None):
    X, la, mo = [], [], []
    for z in P:
        A = z["X"]; ok = np.isin(z["year"], ys) & np.isfinite(A).all((1, 2)) & (z["dz"] < 12); X.append(A[ok]); la.append(z["lat"][ok]); mo.append(z["month"][ok])
    X, la, mo = map(np.concatenate, (X, la, mo))
    if cap and len(X) > cap: j = np.random.default_rng(5).permutation(len(X))[:cap]; X, la, mo = X[j], la[j], mo[j]
    trop = 17000 - 8000 * np.clip((abs(la) - 20) / 40, 0, 1); T0 = 300 - 35 * np.clip((abs(la) - 15) / 60, 0, 1)
    return X.astype(float), la, mo, T0[:, None] - .0065 * np.minimum(H[None], trop[:, None])
SR = [(p[-1]) for p in sg.PARAMS_RAW]
def mult(un, vn, Tn, la, mo, s, r, seed):
    """as cond_mult, with s and neighbour likeness r per band; the predictable part is taken from cond_mult with its random part off."""
    g = np.random.default_rng([seed, 4]); par = tuple((*p[:-1], 0.) for p in sg.PARAMS_RAW); base = sg.cond_mult(un, vn, Tn, la, mo, np.random.default_rng(0), par)
    b = sg.BAND_OF_SEG; s, r = np.array(s)[b], np.array(r)[b]; sl = np.sqrt(np.maximum(s ** 2 - np.array(sg.FR4_VAR)[b], 0)); xi = g.standard_normal(base.shape)
    for k in range(1, xi.shape[1]): xi[:, k] = r[k] * xi[:, k - 1] + np.sqrt(1 - r[k] ** 2) * xi[:, k]
    return base * np.exp(sl * xi - sl ** 2)
def srv(D, s, r, seed):
    X, la, mo, Tn = D; un, vn = X[:, 0][:, sg.NODE], X[:, 1][:, sg.NODE]; a, b = fine(un, vn); m = mult(un, vn, Tn, la, mo, s, r, seed); g = np.random.default_rng([seed, 21])
    return a + sg.draw(len(X), g, sg.PARAMS_RAW, m), b + sg.draw(len(X), g, sg.PARAMS_RAW, m)
def segl(u, v):
    q = [u - sg._node_interp(u), v - sg._node_interp(v)]; e = q[0] ** 2 + q[1] ** 2
    return np.stack([.5 * np.log(e[:, sg.SEG == k].mean(1) + 1e-6) for k in range(len(H) - 1)], 1)
def lk(l, k): K = np.where(sg.BAND_OF_SEG == k)[0]; K = K[sg.MID[K] > 500]; q = l[:, K] - l[:, K].mean(0); return q.std(), np.mean([np.corrcoef(q[:, i], q[:, i + 1])[0, 1] for i in range(len(K) - 1)])
D = get([2017, 2018], 2500); X = D[0]; print("fit sondes", len(X)); lr = segl(X[:, 0], X[:, 1])
for nm, s in (("sonde", None), ("served s", SR), ("s = 0", [0, 0, 0])):
    l = lr if s is None else segl(*srv(D, s, [0, 0, 0], 1)); print(f"  log segment size {nm:9s} spread, neighbour likeness per band:", " | ".join("%.3f %.2f" % lk(l, k) for k in range(3)), flush=True)
R0 = stats(X[:, 0], X[:, 1]); best = {}
def miss(S, R, b, dz=(100, 200, 500)):
    e = []
    for d in dz:
        a, t = S[d, b][1], R[d, b][1]; e += [np.log(a.mean() / t.mean()), np.log(np.quantile(a, .95) / np.quantile(t, .95)), .5 * np.log(np.quantile(a, .99) / np.quantile(t, .99))]
    return float(np.sqrt(np.mean(np.square(e))))
for s in (.2, .3, .4, .5, .6):
    for r in (0., .5, .8):
        S = stats(*srv(D, [s] * 3, [r] * 3, 1)); print(f"  s {s:.1f} r {r:.1f} miss " + " ".join(f"{b} {miss(S, R0, b):.3f}" for b in BAND), flush=True)
        for b in BAND:
            if b not in best or miss(S, R0, b) < best[b][0]: best[b] = (miss(S, R0, b), s, r)
print("chosen", best); D = get([2019]); X = D[0]; R0 = stats(X[:, 0], X[:, 1]); print("JUDGE 2019", len(X))
show("served", stats(*srv(D, SR, [0, 0, 0], 2)), R0); show("repair", stats(*srv(D, [best[b][1] for b in BAND], [best[b][2] for b in BAND], 2)), R0)
