"""Cache small wind arrays (1-12 km, rows <= 2021 only) in the scratch folder given as argv[1]:
st44.npz: every sounding of the 44 benchmark stations; pairs_*.npy: balloon and ERA5 u, v of balloon_pairs.npz (one hour per day, all training stations)."""
import sys, os, numpy as np, pandas as pd
sys.path[:0] = [".", "scripts/global"]
import earthgram_global as EG
from tempest.generator.train import _load
from tempest.geo import global_store as gs
from tempest.geo.holdout import locked_mask
O = sys.argv[1]; H = EG.heights(); J = np.flatnonzero((H >= 1000) & (H < 12000)); print("heights", len(J), H[J][[0, -1]])
st = pd.read_csv("data/kit/global_stations.csv").station.tolist(); X, T, S = [], [], []
for i, s in enumerate(st):
    t, la, lo, el, p = EG.load_station(f"data/igra_heights/{s}.npz"); k = np.asarray(t.year <= 2021)
    x = np.stack([p[v][k][:, J] for v in "uv"], 1).astype(np.float32); q = np.isfinite(x).mean((1, 2)) > .5
    X.append(x[q]); T.append(np.asarray(t[k][q], "datetime64[h]")); S.append(np.full(q.sum(), i, np.int16))
np.savez(f"{O}/st44.npz", x=np.concatenate(X), t=np.concatenate(T), s=np.concatenate(S), names=np.array(st)); print("st44", sum(map(len, X)), "soundings, last", max(t.max() for t in T))
X = None
d = _load("data/train/balloon_pairs.npz"); t = np.asarray(d["time"]); k = t < np.datetime64("2022-01-01T00"); n = int(k.sum()); pt = np.asarray(d["point"]); p = gs.points()
up = np.unique(pt); print("pairs", n, "points", len(up), "locked points", int(locked_mask(p["lat"][up], p["lon"][up]).sum()))
for nm in ("obs", "era"):
    out = np.lib.format.open_memmap(f"{O}/pairs_{nm}.npy", "w+", np.float32, (n, 2, len(J))); a = 0
    for i in range(0, len(t), 20000):
        z = np.array(d[nm][i:i + 20000][:, :2][:, :, J])[k[i:i + 20000]]; out[a:a + len(z)] = z; a += len(z)
    out.flush(); assert a == n
np.savez(f"{O}/pairs_meta.npz", t=t[k], point=pt[k], lat=p["lat"][pt[k]], lon=p["lon"][pt[k]], h=H[J])
print("bench stations among pair points", len(set(st) & set(p["igra"][up].tolist())))
