"""Replay of past training verdicts under the seed-aware rule, and shrunk (empirical-Bayes) harm for each FAIL. Run from the repo root."""
import numpy as np
from math import erf, sqrt
from varcomp import *
from simulate import S_e, S_l, B_e, B_l, G, T, C, R, aware, gate
import simulate as M
Phi = lambda x: .5 * (1 + erf(x / sqrt(2)))
means = np.array([np.mean([arr(r)[0] for r in v.values()], 0) for v in train.values()]); ns = np.array([len(v) for v in train.values()])
S2 = np.array([(S_l if k[1].startswith("gxs_lr4nf") else S_e) ** 2 for k in train])
tau = np.sqrt(np.maximum((means ** 2 - S2 / ns[:, None]).mean(0), .1 ** 2))   # sd of true effects over levers
def post(m, n, S):
    v = S ** 2 / n; w = tau ** 2 / (tau ** 2 + v); return w * m, np.sqrt(w * v)
NAME = {-1: "FAIL", 0: "TIE/more seeds", 1: "PASS"}
rows = [r for r in L if r["kind"] in ("training", "arch", "multi") and r["base"].startswith(("gx22le", "gxs_")) and np.isfinite(arr(r)[0]).all()]
fam = collections.defaultdict(dict)
for r in rows:
    (a, s), (b, t) = key(r["variant"]), key(r["base"])
    if s == t and s and a != b: fam[a, b][s] = r
print("tau median gated", np.median(tau[G]).round(2)); tab = collections.Counter(); out = []
for (a, b), v in fam.items():
    S = S_l if b.startswith("gxs_lr4nf") else S_e
    x = np.array([arr(r)[0] for _, r in sorted(v.items())]); bs = np.mean([arr(r)[1] for r in v.values()], 0); n = len(x)
    new, _ = aware(x[None], bs, S, final=n); old = [int(gate(y[None], arr(r)[1])[0]) for y, (_, r) in zip(x, sorted(v.items()))]
    m, sd = post(x.mean(0), n, S); p = np.array([1 - Phi((.5 - m[i]) / sd[i]) for i in G]); q = 1 - np.prod(1 - p) if n else 0
    i = G[int(np.argmax(x.mean(0)[G]))]; j = int(np.argmax(p)); g = T[int(np.argmin(m[T]))]
    tab[NAME[1 if all(o == 1 for o in old) else -1 if -1 in old else 0], NAME[int(new[0])]] += 1
    out.append((p[j], a, b, sorted(v), old, NAME[int(new[0])], CELLS[i], x.mean(0)[i], m[i], CELLS[g], x.mean(0)[g], m[g], x.mean(0)[M.CR].mean()))
print("old (any seed FAIL -> FAIL, all PASS -> PASS) x new:"); [print("  ", k, c) for k, c in sorted(tab.items())]
print("arm | base | seeds | old per seed | new | worst gated cell raw->shrunk | best target raw->shrunk | mean crps | P(largest harm > 0.5)")
for o in sorted(out):
    if -1 in o[4] or o[5] == "FAIL":
        print(f"{o[1]:17s}|{o[2]:13s}|{','.join(o[3]):11s}|{str(o[4]):11s}|{o[5]:14s}|{o[6]:19s} {o[7]:+.2f}->{o[8]:+.2f}|{o[9]:16s} {o[10]:+.2f}->{o[11]:+.2f}|{o[12]:+.2f}|{o[0]:.2f}")
