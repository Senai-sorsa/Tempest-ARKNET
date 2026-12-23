"""Where is the weak low-level turning born? Turning product of departures from the ensemble mean, 0-1 km to 1-3 km above, over the ensemble SDs (as s5_hemisphere (2)) and
median veer lowest level - 1 km, for raw base and fine-tune benches. Usage: s5c_where.py TAG name..."""
import sys; sys.path.insert(0, "docs/ideas/deep_research_2026-12-21/scripts_open_checks")
from oc import *
tag = sys.argv[1]; c, k = cases(tag); allc = pd.read_csv(K + tag + "_cases.csv").case.astype(str).tolist(); Y = truth(tag, k); la = c.lat.to_numpy(); st = c.station.to_numpy()
P = [(i, j) for i in range(44) for j in range(44) if H[i] <= 1000 and 1000 <= H[j] - H[i] <= 3000]; i1 = int(np.argmin(abs(H - 1000)))
veer = lambda u, v: -np.degrees(np.arctan2(u[..., 0] * v[..., i1] - v[..., 0] * u[..., i1], u[..., 0] * u[..., i1] + v[..., 0] * v[..., i1]))
f = lambda u, w, a, q: np.nanmean([(u[..., i] * w[..., j] - w[..., i] * u[..., j]) / (a[..., i] * q[..., j]) for i, j in P], 0)
def ci(x, m):
    u, i = np.unique(st[m], return_inverse=True); y = x[m]; ok = np.isfinite(y); s, n = np.bincount(i[ok], y[ok], len(u)), np.bincount(i[ok], minlength=len(u)); R = np.random.default_rng(0).integers(0, len(u), (2000, len(u))); return "%+.3f [%+.3f,%+.3f]" % (s.sum() / n.sum(), *np.percentile(s[R].sum(1) / n[R].sum(1), [2.5, 97.5]))
for n in sys.argv[2:]:
    X = load(n, k, allc); mu = {v: X[v].mean(1) for v in "uv"}; s = {v: X[v].std(1) for v in "uv"}; t = f(Y["u"] - mu["u"], Y["v"] - mu["v"], s["u"], s["v"]); m_ = np.mean([f(X["u"][:, j] - mu["u"], X["v"][:, j] - mu["v"], s["u"], s["v"]) for j in range(0, X["u"].shape[1], 5)], 0); vm, vt, ve = veer(X["u"], X["v"]), veer(Y["u"], Y["v"]), veer(mu["u"], mu["v"])
    for z, m in (("NH>15", la > 15), ("SH<-15", la < -15)): print(f"{n} {z}: truth {ci(t, m)} members {ci(m_, m)} | veer truth %+.1f members %+.1f ensemble mean %+.1f" % (np.nanmedian(vt[m]), np.median(vm[m]), np.median(ve[m])), flush=True)
