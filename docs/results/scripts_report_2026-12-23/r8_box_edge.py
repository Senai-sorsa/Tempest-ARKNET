"""Step when a launch point crosses the edge of a regional box: mean of 128 members 0.05 deg inside against 0.05 deg outside, and the same
0.1 deg move wholly inside and wholly outside as the natural size. Usage: python r8_box_edge.py <out.csv>"""
import sys, os
import numpy as np, pandas as pd
sys.path[:0] = [os.getcwd()]
import tempest_weather.api as tw
from tempest.output.global_atmosphere import GlobalAtmosphere as GA
ga = GA(threads=3); H = tw._core.HEIGHTS if hasattr(tw._core, "HEIGHTS") else None; out = []
def reg(la, lo, t, s): a, _ = tw.atmosphere_set(la, lo, t.tz_localize("UTC").to_pydatetime(), n=128, seed=s, elevation=900., mode="ai"); return [np.asarray(a[c], float) for c in "uvT"]
def glo(la, lo, t, s): g = np.asarray(ga.sample(la, lo, t, 128, s, elevation=900.)[0], float); return [g[:, 0:44], g[:, 44:88], g[:, 88:132]]
for la in (31.5, 32.5, 33.5):
    for mo in (1, 4, 7, 10):
        for h in (0, 6, 12, 18):
            t = pd.Timestamp(2022, mo, 15, h); s = mo * 100 + h
            p = dict(i2=reg(la, -101.15, t, s), i1=reg(la, -101.05, t, s), o1=glo(la, -100.95, t, s), o2=glo(la, -100.85, t, s))
            for q, n in enumerate("uvT"):
                m = {k: x[q].mean(0) for k, x in p.items()}; sd = {k: x[q].std(0) for k, x in p.items()}
                for j in (0, 4, 8, 14, 26, 38): out.append((la, mo, h, n, j, m["o1"][j] - m["i1"][j], m["i1"][j] - m["i2"][j], m["o2"][j] - m["o1"][j], sd["o1"][j] / sd["i1"][j]))
d = pd.DataFrame(out, columns="lat mo h var lev edge inside outside sdratio".split()); d.to_csv(sys.argv[1], index=False)
r = lambda x: float(np.sqrt(np.mean(x ** 2)))
print("rms step of the ensemble mean: across the edge, the same move inside, outside; median sd ratio outside/inside")
for (n, j), g in d.groupby(["var", "lev"]): print(f"{n} level {j:2d}  edge {r(g.edge):5.2f}  inside {r(g.inside):5.2f}  outside {r(g.outside):5.2f}  sd ratio {g.sdratio.median():.2f}")
