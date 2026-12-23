"""Real soundings (b5 set, <= 2021) against the served ensemble: residual correlation of 5-10 km and 12.5-17 km T layer means by latitude zone, beside
the members' own. Diagnostic only (tells whether the tropical sign flip caused by the departures is right or wrong)."""
import sys; sys.path.insert(0, "docs/ideas/deep_research_2026-12-21/scripts_open_checks")
import numpy as np, oc
c, k = oc.cases("b5"); allc = oc.pd.read_csv(oc.K + "b5_cases.csv").case.astype(str).tolist()
y = oc.truth("b5", k)["T"]; z = np.load(oc.K + sys.argv[1]); assert list(z["case"]) == allc; x = z["T"][k].astype(np.float32); H = oc.H
lo, hi = (H >= 5000) & (H <= 10000), (H >= 12500) & (H <= 17000); f = lambda a: np.stack([a[..., lo].mean(-1), a[..., hi].mean(-1), a.mean(-1)], -1)
mu = x.mean(1); R, E = f(y - mu), f(x - mu[:, None]); la = c.lat.abs().to_numpy(); ok = np.isfinite(R[:, :2]).all(1); st = c.station.astype(str).to_numpy() if "station" in c else c.case.astype(str).str.split("_").str[0].to_numpy()
print("cases", len(c), "years", c.year.min(), c.year.max(), "members", x.shape[1]); g = np.random.default_rng(0)
for n, a, b in (("all", 0, 91), ("0-25", 0, 25), ("25-55", 25, 55), ("55-90", 55, 91)):
    q = ok & (la >= a) & (la < b); r = R[q]; u, i = np.unique(st[q], return_inverse=True); e = E[q].reshape(-1, 3)
    bs = [np.corrcoef(*r[np.concatenate([np.flatnonzero(i == s) for s in g.integers(0, len(u), len(u))])][:, :2].T)[0, 1] for _ in range(200)]
    fc = np.isfinite(r[:, 2]); print(f"{n:6s} n {q.sum():6d} stations {len(u):3d} | sonde {np.corrcoef(*r[:, :2].T)[0, 1]:+.3f} (se {np.std(bs):.3f}) | members {np.corrcoef(*e[:, :2].T)[0, 1]:+.3f} | var ratio lo {r[:, 0].var() / e[:, 0].var():.2f} hi {r[:, 1].var() / e[:, 1].var():.2f} col {r[fc, 2].var() / e[:, 2].var():.2f}")
