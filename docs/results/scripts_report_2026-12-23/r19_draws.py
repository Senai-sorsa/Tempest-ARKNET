"""Random draws of the served model: are seeds independent, are dates with one seed tied, do large runs repeat themselves?
part a: links of member i between seeds / dates / places; part b: large run."""
import sys; sys.path[:0] = ["."]
import numpy as np
from tempest_arknet import api
part = sys.argv[1]; P = [(47., 8., 500.), (28.5, -80.6, 3.), (-23., 133., 550.)]; hs = (10, 3000, 10000, 16000, 25000, 45000, 60000)
def mc(p, t, seed, n): return api.monte_carlo(api.LaunchSite("x", *p), t, "UTC", n=n, seed=seed, top_m=70000, step_m=1000)
def at(m, c, h): z = m.mean.alt_m.to_numpy(); return m.values(c)[:, int(abs(z - h).argmin())]
if part == "a":
    A = {(i, t, s): mc(p, t, s, 200) for i, p in enumerate(P) for t, s in (("2022-03-10 12:00", 1), ("2022-03-10 12:00", 2), ("2022-03-24 12:00", 1), ("2022-09-10 12:00", 1))}
    k = "2022-03-10 12:00"
    for c in ("u", "temp"):
        print(c, "correlation over 200 members (noise about .07), mean of 3 places; heights", hs)
        f = lambda a, b: [round(float(np.mean([np.corrcoef(at(A[i, *a], c, h), at(A[i, *b], c, h))[0, 1] for i in range(3)])), 2) for h in hs]
        print("  two seeds, same hour   ", f((k, 1), (k, 2))); print("  one seed, 14 days apart", f((k, 1), ("2022-03-24 12:00", 1))); print("  one seed, 6 months     ", f((k, 1), ("2022-09-10 12:00", 1)))
        print("  one seed, two far places", [round(float(np.corrcoef(at(A[0, k, 1], c, h), at(A[2, k, 1], c, h))[0, 1]), 2) for h in hs])
else:
    p = P[int(part)]; a = mc(p, "2022-03-10 12:00", 1, 2000); b = mc(p, "2022-03-10 12:00", 1, 200)
    print(p, "first 200 of 2000 equal the run of 200:", [bool(np.allclose(at(a, "u", h)[:200], at(b, "u", h), atol=1e-3)) for h in hs])
    for c in ("u", "temp"):
        for h in hs:
            x = at(a, c, h); s = np.sort(x); lag = {L: round(float(np.corrcoef(x[:-L], x[L:])[0, 1]), 2) for L in (32, 64, 128, 200, 400, 500, 1000)}
            z = (x - x.mean()) / x.std(); print(f"  {c:4s} {h:6d} m distinct {len(np.unique(x.round(4)))} max z {z.max():.2f} min z {z.min():.2f}  repeats at lag {lag}")
