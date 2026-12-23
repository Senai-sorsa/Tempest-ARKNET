"""Ground values of the served global set against the balloon's surface entry, 2022-23 (look only): T, pressure, relative humidity, density.
Bias, share of truth inside the 5-95 % range, error of the mean. Usage: python r12_ground.py <part> <parts> <stations>"""
import sys, os, glob
import numpy as np, pandas as pd
sys.path[:0] = [os.getcwd()]
from tempest.output.global_atmosphere import GlobalAtmosphere as GA
from tempest.geo.holdout import locked_mask
part, parts, ns = map(int, sys.argv[1:4]); fs = sorted(glob.glob("data/igra_heights/*.npz")); rng = np.random.default_rng(4); fs = [fs[i] for i in rng.permutation(len(fs))[:ns * 3]][part::parts]
ga = GA(threads=2); out = []
def rho(T, p, rh): es = 611.2 * np.exp(17.67 * (T - 273.15) / (T - 29.65)); e = np.clip(rh, 0, 100) / 100 * es; return (p - .378 * e) / (287.05 * T)
for f in fs:
    try: d = dict(np.load(f, allow_pickle=False))
    except Exception: continue
    if not len(np.ravel(d["lat"])): continue
    la, lo, el = (float(np.ravel(d[k])[0]) for k in ("lat", "lon", "elev"))
    if locked_mask(np.array([la]), np.array([lo]))[0]: continue
    t = pd.to_datetime(d["time"]); s = np.asarray(d["sfc"], float); k = np.flatnonzero((t.year >= 2022) & (t.year <= 2023) & np.isfinite(s).all(1))
    if len(k) < 100: continue
    for i in rng.choice(k, 6, replace=False):
        x = np.asarray(ga.sample(la, lo, t[i], 64, int(i) % 9999, elevation=el)[0], float); T, p, r = x[:, 176], x[:, 177], x[:, 178]
        To, po, ro = s[i]; po = po * 100 if po < 2000 else po; ro = ro * 100 if ro <= 1.01 and r.max() > 2 else ro
        for n, m, o in (("T", T, To), ("p", p, po), ("rh", r, ro), ("rho", 100 * np.log(rho(T, p, r)), 100 * np.log(rho(To, po, ro)))):
            q = np.quantile(m, (.05, .95)); out.append((os.path.basename(f)[:11], la, el, t[i].hour, n, m.mean() - o, m.std(), float(q[0] <= o <= q[1])))
pd.DataFrame(out, columns="id lat el hr var err sd inside".split()).to_csv(sys.argv[4], index=False); print(part, len(out))
