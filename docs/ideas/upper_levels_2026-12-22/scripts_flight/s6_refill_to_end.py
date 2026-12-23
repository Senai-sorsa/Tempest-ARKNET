"""The one repair of s4 / s5: refill a straight row from 10 m up to the level where its line really ends (first level off the line by > .3 m/s; 500, 750, 1000 or 1250 m), all levels between, donors as in s4 but matched on that span.
Rules, set before the run: (A) real straight rows: refilled 10 -> 100 m gain within 15 % of measured rows of the same station and 3 h bin. (B) measured rows with everything between 10 m and a random end hidden (ends dealt as in the straight rows):
gain 10 -> 100 m mean and sd within 10 %, CRPS of u, v at 100 and 300 m at least 20 % below the line's error, mean speeds at 100, 200, 300, 500 m within 3 %. If (A) fails the refill arm is dropped and the mask must cover 50 m to the line's end."""
import numpy as np, pandas as pd
q = np.load("data/train/balloon_pairs.npz", allow_pickle=True); t = pd.DatetimeIndex(q["time"]); pt = q["point"]; o = q["obs"][:, :3, :10].astype("f8"); H = np.array([10, 50, 100, 150, 200, 300, 500, 750, 1000, 1250.])
w = o[:, 0] + 1j * o[:, 1]; T = o[:, 2]; s = abs(w); g = np.isfinite(o).all((1, 2)) & (s[:, 0] < 40) & ~((s[:, 0] > 25) & (s[:, 0] > 2.5 * s[:, 2]))
d = w - (w[:, :1] + (w[:, 5:6] - w[:, :1]) * (H - 10) / 290); st = np.maximum(abs(d.real), abs(d.imag))[:, :6].max(1) < .16; e = w - (w[:, :1] + (w[:, 4:5] - w[:, :1]) * (H - 10) / 190); off = (abs(e) > .3) & (H > 200)
top = np.where(off.any(1), off.argmax(1), 9); hb = t.hour.values // 3; yr = t.year.values; day = t.values.astype("datetime64[D]").astype(int); rng = np.random.default_rng(0)
def refill(i, K, c):
    f = (H - 10) / (H[K] - 10); A = w[c, K] - w[c, 0]; a = w[i, K] - w[i, 0]; j = c[np.argsort((abs(A) - abs(a)) ** 2 + (T[c, K] - T[c, 0] - T[i, K] + T[i, 0]) ** 2 + ((s[c, 0] - s[i, 0]) / 2) ** 2)[:20]]
    turn = np.exp(1j * (np.angle(a) - np.angle(w[j, K] - w[j, 0]))) if abs(a) > .3 else np.ones(20); b = w[j] - w[j, :1] - (w[j, K] - w[j, 0])[:, None] * f; b[:, K:] = 0; ln = np.where(np.arange(10) < K, w[i, 0] + a * f, w[i]); return ln + b * turn[:, None], ln
ok = g & (yr >= 2005); un, n = np.unique(pt[ok & ~st], return_counts=True); un = un[n > 600]; un = un[rng.permutation(len(un))[:200]]; P, R, D, L = [], [], [], []; allK = np.maximum(top[ok & st], 6)
for p in un:
    k = np.where(ok & (pt == p))[0]; S = k[st[k]]; M = k[~st[k]]
    for i in rng.choice(S, min(60, len(S)), False):
        c = M[hb[M] == hb[i]]
        if len(c) >= 200: z, ln = refill(i, max(top[i], 6), c); P.append((s[i, 2] - s[i, 0], (abs(z[:, 2]) - s[i, 0]).mean(), (s[c, 2] - s[c, 0]).mean(), s[i, 5], abs(z[:, 5]).mean(), s[c, 5].mean(), s[i, 9], s[c, 9].mean()))
    for i in rng.choice(M, min(60, len(M)), False):
        c = M[(hb[M] == hb[i]) & (abs(day[M] - day[i]) > 3)]
        if len(c) >= 200: z, ln = refill(i, rng.choice(allK), c); R.append(w[i]); D.append(z); L.append(ln)
print("(A) rows %d | gain 10-100 m: straight %.2f refilled %.2f measured %.2f | speed 300 m: straight %.2f refilled %.2f measured %.2f | speed 1250 m: straight rows %.2f measured rows %.2f" % (len(P), *np.mean(P, 0)))
R, D, L = map(np.array, (R, D, L)); ga = lambda x: abs(x[..., 2]) - abs(x[..., 0]); print("(B) rows %d | gain real %.2f sd %.2f | refilled %.2f %.2f | line %.2f %.2f" % (len(R), ga(R).mean(), ga(R).std(), ga(D).mean(), ga(D).std(), ga(L).mean(), ga(L).std()))
for j in (2, 5):
    for nm, part in (("u", np.real), ("v", np.imag)): x = np.sort(part(D[:, :, j]), 1); y = part(R[:, j]); c = abs(x - y[:, None]).mean(1) - ((2 * np.arange(1, 21) - 21) * x).sum(1) / 380; print(f"  {nm} {H[j]:.0f} m {100 * (c.mean() / abs(part(L[:, j]) - y).mean() - 1):+.1f} %")
for j in (2, 4, 5, 6): print("  mean speed %4d m real %.2f refilled %.2f line %.2f" % (H[j], abs(R[:, j]).mean(), abs(D[:, :, j]).mean(), abs(L[:, j]).mean()))
