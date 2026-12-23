"""Vertical-generator diagnostic (CPU, 2019-21 B5 bench, prints only). Gain of level z on level 10.5 km (anomaly about the member mean):
members, obs residuals (all, and with each station's mean residual removed), against the anchor taper w that train.py puts into the target.
Usage: python seam_gain.py <arm>"""
import sys
import numpy as np, pandas as pd
sys.path[:0] = [".", "scripts/global"]
import rebuild_exp as RE
B = "data/kit/rebuild/"; H = np.asarray(RE.H, float)
c = pd.read_csv(B + "b5_cases.csv"); assert c.year.between(2019, 2021).all()
zt, zm = np.load(B + "b5_truth.npz"), np.load(B + f"b5_{sys.argv[1]}.npz")
assert list(zt["case"]) == c.case.tolist() == list(zm["case"])
s = int(np.flatnonzero(H < 11000)[-1]); show = [int(np.argmin(abs(H - q))) for q in (9000, 11000, 12000, 13000, 14000, 15000, 16000, 17000, 18000)]
lo = {"T 1-5": (H >= 1000) & (H < 5000), "T 5-12": (H >= 5000) & (H < 12000)}; up = (H >= 12000) & (H <= 18000)
print(sys.argv[1], "reference level", H[s], "levels", H[show])
for v in ("u", "v", "T"):
    x, y = zm[v].astype(float), zt[v].astype(float); mu = x.mean(1); r = y - mu; e = x - mu[:, None]
    ok = np.isfinite(r).all(1); st = c.station.to_numpy()[ok]; r = r[ok]; e = e[ok]
    rs = r - pd.DataFrame(r).groupby(st).transform("mean").to_numpy()
    g = lambda a: (a * a[:, s:s + 1]).sum(0) / (a[:, s] ** 2).sum()
    ea = e.reshape(-1, len(H))
    rng = np.random.default_rng(0); us, gi = np.unique(st, return_inverse=True); bs = []
    for _ in range(500):
        w = np.bincount(rng.integers(0, len(us), len(us)), minlength=len(us))[gi]; bs.append((w[:, None] * rs * rs[:, s:s + 1]).sum(0) / (w * rs[:, s] ** 2).sum())
    print(v, "n", len(r), "| member", g(ea)[show].round(2), "| obs", g(r)[show].round(2), "| obs, station mean removed", g(rs)[show].round(2), "CI lo", np.percentile(bs, 2.5, 0)[show].round(2), "hi", np.percentile(bs, 97.5, 0)[show].round(2))
    if v == "T":
        for k, m in lo.items():
            cc = lambda a: np.corrcoef(a[:, m].mean(1), a[:, up].mean(1))[0, 1]
            print("  corr", k, "x 12-18: member %.2f obs %.2f obs station mean removed %.2f" % (cc(ea), cc(r), cc(rs)))
            la = c.lat.abs().to_numpy()[ok] if "lat" in c else None
            if la is not None:
                for a, b in ((0, 30), (30, 50), (50, 91)):
                    q = (la >= a) & (la < b)
                    if q.sum() > 20: print("    |lat| %d-%d n %d: member %.2f obs (station mean removed) %.2f" % (a, b, q.sum(), cc(e[q].reshape(-1, len(H))), cc(rs[q])))
