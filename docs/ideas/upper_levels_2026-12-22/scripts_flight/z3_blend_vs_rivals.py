"""After z2: (A) blended recipe against the rivals of z1 at 10 m, 2022-23; (B) same weights with the airport's own reports (2016-21) as the past instead of balloons, judged on airport reports.
Weights fixed from z2_site_blend.log (10 m), nothing fitted here. Rules, set first: (A) no range above 0 against the bench climatology for speed, u, v, T; both Earth-GRAM versions beaten (range below 0) on speed and T.
(B) speed coverage back to at least .86 and speed, u, v, T not worse than the recipe. Few sites (about 9): B can only point a direction.
Usage: python z3_blend_vs_rivals.py <recipe name>"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
src1 = open(os.path.join(HERE, "z1_low_evidence.py"), encoding="utf8").read().split('print(f"{len(idx)} launches')[0]
exec(src1)
air_past, one = airport(), crps
src2 = open(os.path.join(HERE, "z2_site_blend.py"), encoding="utf8").read().split("b = pd.read_csv(")[0]
z2 = {"__name__": "z2"}
exec(src2, z2)
W = {"u": np.array([.86]), "v": np.array([.80]), "T": np.array([.70]), "speed": np.array([.64])}
P = {v: q[..., :1] for v, q in z2["past"](idx, 2021).items()}
x = {v: q[..., None] for v, q in rec.items()}
N = {v: q[..., 0] for v, q in z2["apply"](x, P, W).items()}


def pct(a, b, y, k):
    fa, fb = one(a, y), one(b, y)
    k = k & np.isfinite(fa) & np.isfinite(fb)
    q = 100 * np.array(boot((fa - fb)[k], g[k], np.random.default_rng(1), 1000)) / fb[k].mean()
    return f"n{k.sum()} {q[0]:+.1f} [{q[1]:+.1f},{q[2]:+.1f}]"


print("A. blended (balloon past) minus rival, CRPS %, below 0 = blended better")
for tn, y in (("airport", air), ("balloon", bal)):
    for v in ("speed", "u", "v", "T"):
        for rn in list(riv)[:3]:
            print(f"  {tn} {v:6s} vs {rn:16s}" + "".join(f" | {bn} {pct(N[v], riv[rn][v], y[v], w)}" for bn, w in belts.items()))
lev = (np.arange(100) + .5) / 100
Q = {v: np.full((len(idx), 100, 1), np.nan) for v in air_past}
for v, a in air_past.items():
    k = np.isfinite(a).all(1)
    Q[v][k, :, 0] = np.quantile(a[k], lev, axis=1).T
M = {v: q[..., 0] for v, q in z2["apply"](x, Q, W).items()}
has = np.isfinite(Q["speed"][:, 0, 0]) & np.isfinite(P["speed"][:, 0, 0])
print(f"\nB. airport truth, {has.sum()} cases, {len(set(g[has]))} sites with both kinds of past; change against the recipe, CRPS %")
for v in ("speed", "u", "v", "T"):
    s = f"  {v:6s} airport past {pct(M[v], rec[v], air[v], has)} | balloon past {pct(N[v], rec[v], air[v], has)} | airport-past blend vs airport's pure past {pct(M[v], air_past[v], air[v], has)} | coverage recipe/airport past/balloon past"
    k = has & np.isfinite(air[v])
    for e in (rec, M, N):
        lo, hi = np.percentile(e[v][k], [5, 95], axis=1)
        s += f" {np.mean((air[v][k] >= lo) & (air[v][k] <= hi)):.2f}"
    print(s)
k = has & np.isfinite(air["speed"])
print("  share under 2 m/s observed/recipe/airport past/balloon past " + "/".join(f"{np.mean(q < 2):.2f}" for q in (air["speed"][k], rec["speed"][k], M["speed"][k], N["speed"][k])))
