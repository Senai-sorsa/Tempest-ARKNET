"""Within-column correlation of the 132 pattern amplitudes (u, v, T x 44) by belt, balloons 2010-21, unlocked, departures from station x month x hour means. Usage: n3_coupling_fit.py <out.npz>"""
import sys, glob; sys.path[:0] = [".", "scripts/global"]
import numpy as np, earthgram_global as EG
from pathlib import Path
from tempest.geo.holdout import locked_mask
H = np.asarray(EG.heights(), float); M = dict(np.load(Path(__file__).with_name("m1_memory.npz"))); Z = [[], [], []]; rng = np.random.default_rng(0)
for f in sorted(glob.glob("data/igra_heights/*.npz")):
    d = dict(np.load(f))
    if len(d.get("time", [])) < 200: continue
    la, lo = float(np.ravel(d["lat"])[0]), float(np.ravel(d["lon"])[0])
    if locked_mask(np.array([la]), np.array([lo])).any(): continue
    tm = d["time"].astype("M8[h]"); y = tm.astype("M8[Y]").astype(int) + 1970; k = (y >= 2010) & (y <= 2021); ih = [int(np.argmin(abs(d["heights"] - h))) for h in H]
    x = np.stack([d[v][k][:, ih] for v in ("u", "v", "T")], 1); ok = (x > -9000).all((1, 2)); x = x[ok] / 10.; t = tm[k][ok].astype(int); g = t.astype("M8[h]").astype("M8[M]").astype(int) % 12 * 24 + t % 24; b = int(np.searchsorted(M["belts"], abs(la), "right") - 1); o = []
    for q in np.unique(g):
        j = g == q
        if j.sum() >= 30: o.append(x[j] - x[j].mean(0))
    if o: o = np.concatenate(o); o = o[rng.permutation(len(o))[:300]]; Z[b].append(np.einsum("mvh,vkh->mvk", o * M["wt"], M["E"][b]).reshape(len(o), -1).astype(np.float32))
Z = [np.concatenate(z) for z in Z]; print([len(z) for z in Z]); np.savez(sys.argv[1], C=np.stack([np.corrcoef(z.T) for z in Z]), sd=np.stack([z.std(0) for z in Z]))
