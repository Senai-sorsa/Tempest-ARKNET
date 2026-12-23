"""Replay sensitivity: prior width tau estimated from all same-seed training rows (not only the replicated ones), and the PASS rows that lose their PASS."""
import numpy as np, contextlib, io
with contextlib.redirect_stdout(io.StringIO()):
    import replay as Y
from varcomp import *
from simulate import S_e, S_l, G
m = np.array([np.mean([arr(r)[0] for r in v.values()], 0) for v in Y.fam.values()]); n = np.array([len(v) for v in Y.fam.values()])[:, None]
s2 = np.array([(S_l if k[1].startswith("gxs_lr4nf") else S_e) ** 2 for k in Y.fam]) / n
tau = np.sqrt(np.maximum((m ** 2 - s2).mean(0), .01))
print("tau replicated / all rows:"); [print(f"  {CELLS[i]:20s} {Y.tau[i]:.2f} {tau[i]:.2f}") for i in G]
res = []
for (k, v), mm, s in zip(Y.fam.items(), m, s2):
    w = tau ** 2 / (tau ** 2 + s); p = [1 - Y.Phi((.5 - w[i] * mm[i]) / np.sqrt(w[i] * s[i])) for i in G]; j = int(np.argmax(p))
    old = [int(Y.gate(arr(r)[0][None], arr(r)[1])[0]) for r in v.values()]
    if -1 in old: res.append((p[j], k, sorted(v), old, CELLS[G[j]], mm[G[j]], w[G[j]] * mm[G[j]]))
print("FAIL rows, P(a gated cell is truly > 0.5 worse), lowest first")
for r in sorted(res)[:22]: print(f"  {r[0]:.2f} {r[1][0]} vs {r[1][1]} {r[2]} {r[3]} {r[4]} {r[5]:+.2f}->{r[6]:+.2f}")
print("all PASS before, not PASS now:"); [print("  ", o[1], o[2], o[3], o[5], o[6], round(o[7], 2), "|", o[9], round(o[10], 2)) for o in Y.out if all(x == 1 for x in o[4]) and o[5] != "PASS"]
print([ (r["base"], r["kind"], r["gate"] and r["gate"]["verdict"]) for r in L if r["variant"] == "gxs_ema_s100"], [(r["base"], r["kind"]) for r in L if r["variant"] == "gxs_soupA50_s200"])
