"""Are the rocketsonde inputs to the F1a net in the units it was trained on? usage: g2_check.py <rocket.npz>"""
import os, sys
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(H, "..", "scripts_main"), os.path.join(H, "..", "scripts_upper_34_80")]
from rocket_wind import rockets
from common import *
from common import load, np, uf
import inspect
d = rockets(); s = load("saber", 2019, 2019); g = np.abs(s["lat"]) < 60
for i, k in enumerate(("T", "U", "V", "O3", "lnp")):
    print(k, "rocket 18/26/34 km med", np.nanmedian(d["X"][:, i, [0, 4, 8]], 0), "| MERRA-2", np.nanmedian(s["X"][g][:, i][:, [0, 4, 8]], 0), "| rocket min/max", np.nanmin(d["X"][:, i, :9]), np.nanmax(d["X"][:, i, :9]))
print("nan inputs", np.isnan(d["X"][:, :, :9]).sum((0, 2)))
B = uf.load(); y = d["Y"]; M = lambda x: np.round(np.nanmean(x - y, 0)[:, [2, 7, 12, 17]], 1).tolist()
base = lambda X: uf.predict(B, dict(d, X=X, month=d["month"].astype(int)))[1][:, 1:3]
print("bias u, v at 40 50 60 70 as built", M(base(d["X"])))
sm = {}
key = lambda q: list(zip(np.round(q["lat"] / 10).astype(int), q["month"].astype(int)))
for nm, i in (("lnp", 4), ("O3", 3)):
    t = {}
    for a, kk in enumerate(key(s)): t.setdefault(kk, []).append(a)
    X = d["X"].copy(); allm = np.nanmedian(s["X"][g][:, i, :9], 0)
    for a, kk in enumerate(key(d)): X[a, i, :9] = np.nanmedian(s["X"][t[kk]][:, i, :9], 0) if kk in t else allm
    print("bias with", nm, "replaced by MERRA-2 2019 medians", M(base(X))); sm[nm] = X[:, i]
X = d["X"].copy(); X[:, 4], X[:, 3] = sm["lnp"], sm["O3"]; print("both replaced", M(base(X)))
print("MERRA-2 rows bias", np.round(np.nanmean(uf.predict(B, dict(s, month=s["month"].astype(int), hour=s["hour"].astype(float)))[1][:, 1:3] - s["X"][:, 1:3, uf.OUT_K], 0)[:, [2, 7, 12, 17]], 1).tolist())
print(inspect.getsource(uf.features)); print(inspect.getsource(uf.o3_column))
