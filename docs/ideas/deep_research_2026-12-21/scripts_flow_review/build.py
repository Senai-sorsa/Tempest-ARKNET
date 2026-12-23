"""Independent rebuild of the inputs (own code; nothing taken from telemap.py's cache). Output in <scratch>/review:
coarse.npz: 10-degree cell means of z500, u850, u200, T850, z200 for 1991-2023, daily (hour rotates through the day); y.npy: u, v, T at 7 levels at the
44 bench stations' nearest store points and 500 random points, 1991-2021 only. Usage: python build.py <scratch>"""
import os, sys, time
sys.path[:0] = [os.getcwd()]
import numpy as np, pandas as pd
from tempest.geo import global_store as gs
from tempest.ingest.fetch_global import CODE
t0 = time.time(); O = sys.argv[1] + "/review/"; assert not os.path.exists(O + "coarse.npz"), "exists, not overwritten"
p = gs.points(); la, lo = p["lat"].astype(float), p["lon"].astype(float) % 360
c = pd.concat([pd.read_csv(f"data/kit/rebuild/{t}_cases.csv") for t in ("dev", "b5")]); c = c[c.year <= 2023]; st = c.groupby("station")[["lat", "lon"]].first()
def dist(a, b):
    a0, b0, a1, b1 = map(np.radians, (a, b, la, lo)); return 6371 * 2 * np.arcsin(np.sqrt(np.sin((a1 - a0) / 2) ** 2 + np.cos(a0) * np.cos(a1) * np.sin((b1 - b0) / 2) ** 2))
D = np.array([dist(a, b) for a, b in st.to_numpy()]); si = D.argmin(1); print("station to store point, km: median %.1f max %.1f" % (np.median(D.min(1)), D.min(1).max()), "distinct points", len(set(si)))
rng = np.random.default_rng(77); pid = np.r_[si, rng.choice(np.setdiff1d(np.arange(len(la)), si), 500, replace=False, p=None)]
box = np.minimum((la + 90) // 10, 17).astype(int) * 36 + (lo // 10).astype(int); cu, ci = np.unique(box, return_inverse=True); M = np.zeros((len(cu), len(la)), np.float32); M[ci, np.arange(len(la))] = 1; M /= M.sum(1, keepdims=True)
LEV = [850, 700, 500, 400, 300, 200, 100]; F, Y, T = [], [], []
for n in gs.months(1991, 2023):
    assert n[:4] <= "2023"
    with np.load(f"{gs.STORE}/{n}.npz") as d:
        L = list(d["pressure_level"]); V = {}; T.append(d["valid_time"].astype("datetime64[h]"))
        dec = lambda x, k: x.astype(np.float32) * CODE[k][0] + CODE[k][1]
        for k in "zutv":
            if k == "v" and n[:4] > "2021": continue
            V[k] = d[k]
        F.append(np.concatenate([dec(V[k][:, L.index(l)], k) @ M.T for k, l in (("z", 500), ("u", 850), ("u", 200), ("t", 850), ("z", 200))], 1).astype(np.float32))
        if n[:4] <= "2021": Y.append(np.concatenate([dec(V[k][:, [L.index(l) for l in LEV]][:, :, pid], k) for k in "uvt"], 1).astype(np.float32))
np.save(O + "y.npy", np.concatenate(Y)); np.savez(O + "coarse.npz", F=np.concatenate(F), T=np.concatenate(T), cell=cu, pid=pid, lat=la[pid], lon=lo[pid], st=np.array(st.index, str), LEV=LEV)
print("done", np.concatenate(F).shape, "%.0f s" % (time.time() - t0))
