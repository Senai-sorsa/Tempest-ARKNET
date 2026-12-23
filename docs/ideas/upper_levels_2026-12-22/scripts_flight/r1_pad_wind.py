"""Winds near the pad on the DEV balloons (2022-23, look only): speed at 10 m, 50 m, 100 m, 300 m, 1 km, the speed gain from 10 m to 100 / 300 m, and the turning 10 m to 1 km.
Per arm: mean speed, share of balloons below 1 m/s against the runs, share below 5 % / above 95 % of the runs, score against the first arm with station bootstrap. Earth-GRAM not used."""
import sys, os; sys.path[:0] = [".", "scripts/global"]
exec(open(os.path.join(os.path.dirname(__file__), "f1_landing.py"), encoding="utf8").read().split("arms = sys.argv")[0].split('sys.path[:0] = [".", "scripts/global"]')[1])
us = np.unique(st); rng = np.random.default_rng(0); sp = lambda q: np.hypot(q[..., 0], q[..., 1]); ix = lambda h: int(np.argmin(abs(H - h)))
def turn(q):
    a, b = q[..., ix(10), :], q[..., ix(1000), :]; return np.degrees(np.abs(np.arctan2(a[..., 0] * b[..., 1] - a[..., 1] * b[..., 0], (a * b).sum(-1))))
F = {f"speed {h} m": (lambda q, h=h: sp(q[..., ix(h), :])) for h in (10, 50, 100, 300, 1000)}
F.update({f"gain 10-{h} m": (lambda q, h=h: sp(q[..., ix(h), :]) - sp(q[..., ix(10), :])) for h in (50, 100, 300)}); F["turning 10 m-1 km"] = turn; S = {}
for a in sys.argv[1:]:
    z = np.load(f"data/kit/rebuild/{a}.npz"); assert list(z["case"]) == c.case.tolist(); x = np.stack([z["u"][dev], z["v"][dev]], -1).astype(float); print(a)
    for m, f in F.items():
        with np.errstate(invalid="ignore"): p, t = f(x), f(Y)
        g = np.isfinite(t) & np.isfinite(p).all(1); p, t = p[g], t[g]; v = np.full(len(g), np.nan); v[g] = EG.crps(p[..., None], t[:, None])[:, 0]; S[a, m] = v
        r = ((p < t[:, None]).mean(1) + (p <= t[:, None]).mean(1)) / 2
        line = f"  {m:18s} n {g.sum():4d} balloon mean {t.mean():6.2f} sd {t.std():5.2f} | runs {p.mean():6.2f} sd {p.std():5.2f} | under 1 m/s {np.mean(t < 1):.3f} / {np.mean(p < 1):.3f} | below 5 % {np.mean(r < .05):.3f} above 95 % {np.mean(r > .95):.3f}"
        if a != sys.argv[1]:
            b = S[sys.argv[1], m]; q = np.isfinite(v) & np.isfinite(b); A = np.array([v[q & (st == s)].sum() for s in us]); B = np.array([b[q & (st == s)].sum() for s in us]); k = rng.integers(0, len(us), (2000, len(us))); h = 100 * (A[k].sum(1) / B[k].sum(1) - 1)
            line += f" | score vs first {100 * (A.sum() / B.sum() - 1):+.1f} % [{np.quantile(h, .025):+.1f},{np.quantile(h, .975):+.1f}]"
        print(line, flush=True)
