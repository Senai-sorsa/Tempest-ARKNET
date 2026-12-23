"""How far real sites are from the model ground, and the wind error it makes. For balloon sites: site height minus the served model ground.
Then the wind at fixed height above sea level: served with the pad's height against served with the model ground, both read at the same height
above sea level, error against the balloon (2022-23, look only). Usage: python r16_pad_offset.py <part> <parts> <out.csv>"""
import sys, os, glob
import numpy as np, pandas as pd
sys.path[:0] = [os.getcwd()]
from tempest.output.global_atmosphere import GlobalAtmosphere as GA
from tempest.geo.holdout import locked_mask
from tempest.profiles.to_heights import HEIGHTS as H
part, parts = int(sys.argv[1]), int(sys.argv[2]); fs = sorted(glob.glob("data/igra_heights/*.npz")); rng = np.random.default_rng(9); ga = GA(threads=2); H = np.asarray(H, float); out = []; dz = []
M = np.array([4000, 6000, 8000, 10000, 12000, 14000, 16000.])
for f in [fs[i] for i in rng.permutation(len(fs))][part::parts]:
    try:
        with np.load(f, allow_pickle=False) as q: la, lo, el = (np.ravel(q[k]) for k in ("lat", "lon", "elev"))
    except Exception: continue
    if not len(la): continue
    la, lo, el = float(la[-1]), float(lo[-1]), float(el[-1])
    if locked_mask(np.array([la]), np.array([lo]))[0]: continue
    if len(dz) >= int(sys.argv[4]): break
    g = float(ga.sample(la, lo, pd.Timestamp("2022-01-15"), 2, 1)[1]["ground_m"]); dz.append(el - g)
    if abs(el - g) < 200: continue
    d = dict(np.load(f, allow_pickle=False)); t = pd.to_datetime(d["time"]); k = np.flatnonzero((t.year >= 2022) & (t.year <= 2023))
    if len(k) < 100: continue
    zb = np.asarray(d["heights"], float) + el
    for i in rng.choice(k, 12, replace=False):
        a = [np.asarray(ga.sample(la, lo, t[i], 48, 3, elevation=e)[0], float) for e in (el, g)]
        for c, s0 in (("u", 0), ("v", 44)):
            b = d[c][i].astype(float); ok = b > -9000
            if ok.sum() < 20: continue
            o = np.interp(M, zb[ok], b[ok] / 10, left=np.nan, right=np.nan)
            for z, y, x1, x2 in zip(M, o, np.interp(M, H + el, a[0][:, s0:s0 + 44].mean(0)), np.interp(M, H + g, a[1][:, s0:s0 + 44].mean(0))):
                out.append((os.path.basename(f)[:11], el - g, c, z, y, x1, x2))
pd.DataFrame(out, columns="id dz var z obs pad ground".split()).to_csv(sys.argv[3], index=False); np.savetxt(sys.argv[3] + ".dz", dz); print(part, len(dz), len(out))
