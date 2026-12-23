"""Peak loads 0-18 km on the DEV balloons (2022-23, look only): per run the largest wind change over ~250 m (0-3 km), 1 km and 2 km, strongest wind, its height, strongest wind below 3 km,
load index max of exp(-z/8 km) V_wind * V_vehicle shape (z exp(-z/8 km) weight), lowest / highest T departure is left out. CRPS as a ratio to the first arm, share of balloons below / above the runs' 5-95 %.
Earth-GRAM only as a ratio."""
import sys, os; sys.path[:0] = [".", "scripts/global"]
exec(open(os.path.join(os.path.dirname(__file__), "f1_landing.py"), encoding="utf8").read().split("arms = sys.argv")[0].split('sys.path[:0] = [".", "scripts/global"]')[1])
have = np.isfinite(Y).all(-1); full = have.all(1); us = np.unique(st); rng = np.random.default_rng(0); print("full balloons", full.sum())
lad = {d: [(i, int(np.argmin(abs(H - H[i] - d)))) for i in range(len(H)) if H[i] + d <= H[-1] and abs(H[int(np.argmin(abs(H - H[i] - d)))] - H[i] - d) < .1 * d] for d in (250, 500, 1000, 2000)}
def sh(q, d, lo, hi):
    p = [(i, j) for i, j in lad[d] if H[i] >= lo and H[j] <= hi]; i, j = map(np.array, zip(*p)); return (np.hypot(*np.moveaxis(q[..., j, :] - q[..., i, :], -1, 0)) / (H[j] - H[i]) * 1e3).max(-1)
sp = lambda q: np.hypot(q[..., 0], q[..., 1]); Wq = H * np.exp(-H / 8000.)
F = {"shear 250 m, 0-3 km": lambda q: sh(q, 250, 0, 3000), "shear 500 m, 0-5 km": lambda q: sh(q, 500, 0, 5000), "shear 1 km, 0-18": lambda q: sh(q, 1000, 0, 18001), "shear 1 km, 8-18": lambda q: sh(q, 1000, 8000, 18001), "shear 2 km, 0-18": lambda q: sh(q, 2000, 0, 18001),
     "top wind 0-3": lambda q: sp(q)[..., H <= 3000].max(-1), "top wind 0-18": lambda q: sp(q).max(-1), "height of top wind": lambda q: H[sp(q).argmax(-1)] / 1e3, "load index": lambda q: (Wq * sp(q)).max(-1) / Wq.max()}
S = {}
for a in sys.argv[1:]:
    z = np.load(f"data/kit/rebuild/{a}.npz"); assert list(z["case"]) == c.case.tolist(); x = np.stack([z["u"][dev], z["v"][dev]], -1).astype(float); g = full & np.isfinite(x).all((1, 2, 3)); print(a, "n", g.sum())
    for m, f in F.items():
        p, t = f(x[g]), f(Y[g]); v = np.full(len(g), np.nan); v[g] = EG.crps(p[..., None], t[:, None])[:, 0]; S[a, m] = v; r = ((p < t[:, None]).mean(1) + (p <= t[:, None]).mean(1)) / 2; gram = "gram" in a
        line = f"  {m:20s} " + ("" if gram else f"balloon {t.mean():6.2f} runs {p.mean():6.2f} ") + f"| below 5 % {np.mean(r < .05):.3f} above 95 % {np.mean(r > .95):.3f}"
        if a != sys.argv[1]:
            b = S[sys.argv[1], m]; q = np.isfinite(v) & np.isfinite(b); A = np.array([v[q & (st == s)].sum() for s in us]); B = np.array([b[q & (st == s)].sum() for s in us]); r = rng.integers(0, len(us), (2000, len(us))); h = 100 * (A[r].sum(1) / B[r].sum(1) - 1)
            line += f" | score vs first {100 * (A.sum() / B.sum() - 1):+.1f} % [{np.quantile(h, .025):+.1f},{np.quantile(h, .975):+.1f}]"
        print(line, flush=True)
