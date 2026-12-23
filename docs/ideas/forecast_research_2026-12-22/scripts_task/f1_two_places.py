"""F1. Two places at one time (route, launch site and recovery site). Members of the served net at both places, noise tied three ways:
same = one seed at both places (what the default seed gives), indep = two seeds, field = one number per lead and distance bin (correlation of standardised served residuals of u, v, T, 2021).
Scores 2022, all pairs of the 400 points closer than 600 km: CRPS of (a) the DIFFERENCE and (b) the MEAN between the places for strongest wind 0-12 km, balloon drift east 0-18 km, density 5 km;
(c) calm at both places (wind 0-12 km < 30): told, seen, Brier.
RULE (before the run): worth building if field beats BOTH others by >= 5 % (range below 0) on the difference of at least 2 of 3 outcomes at < 300 km, for at least 2 of 3 leads. One variant. 60 members."""
import numpy as np
from fclib import load, boot
from common_b import *
D = np.array([0, 150, 300, 600]); LI = [0, 4, 9]; N = 60; OI = [2, 0, 7]; ON = ["max wind", "drift east", "density"]; num, den, Q = {}, {}, {}; rng = np.random.default_rng(3)
for y in (2021, 2022):
    for mo in range(1, 13):
        d = load(y, [mo])
        if mo == 1:
            la, lo = np.radians(d["lat"]), np.radians(d["lon"]); g = np.arccos(np.clip(np.sin(la)[:, None] * np.sin(la) + np.cos(la)[:, None] * np.cos(la) * np.cos(lo[:, None] - lo), -1, 1)) * 6371
            I, J = np.triu_indices(400, 1); q = g[I, J] < 600; I, J = I[q], J[q]; B = np.digitize(g[I, J], D) - 1
        for l in LI:
            ob = d["obs"]; mu, sd = d["mu"][:, l], d["sd"][:, l]; z = (d["err"][:, l] + mu) / sd
            if y == 2021:
                a, b = z[:, I, :132], z[:, J, :132]; ok = np.isfinite(a) & np.isfinite(b)
                for m in range(3):
                    k = B == m; w = ok[:, k]; p, r = np.where(w, a[:, k], 0), np.where(w, b[:, k], 0); num[l, m] = num.get((l, m), 0) + (p * r).sum(); den[l, m] = den.get((l, m), 0) + .5 * ((p ** 2).sum() + (r ** 2).sum())
                continue
            fc = ob + d["err"][:, l] + mu; ok = np.isfinite(fc).all(-1) & np.isfinite(sd).all(-1) & np.isfinite(ob).all(-1); t, p = np.nonzero(ok[:, I] & ok[:, J]); C = CH[LB[l]]["S"]
            for s in range(0, len(t), 400):
                tt, i, j, bb = t[s:s + 400], I[p[s:s + 400]], J[p[s:s + 400]], B[p[s:s + 400]]; n = len(tt); G, G2 = rng.standard_normal((2, n, N, 176), dtype=np.float32)
                def mem(pt, e):
                    x = fc[tt, pt][:, None] + sd[tt, pt][:, None] * (e @ C.T); x[..., 132:] = np.clip(x[..., 132:], 0, 100); return outcomes(x, d["oro"][pt])[..., OI]
                rr = np.array([num[l, m] / den[l, m] for m in range(3)], np.float32)[bb][:, None, None]
                A = mem(i, G); E = {"same": mem(j, G), "indep": mem(j, G2), "field": mem(j, rr * G + np.sqrt(1 - rr ** 2) * G2)}
                oa, obb = (outcomes(ob[tt, q_][:, None], d["oro"][q_])[:, 0][:, OI] for q_ in (i, j)); row = [tt + 10 * mo, bb]
                for k in ("same", "indep", "field"):
                    for f in (lambda a, b: b - a, lambda a, b: .5 * (a + b)): row += [ecrps(f(A, E[k])[..., o], f(oa, obb)[:, o]) for o in range(3)]
                    row.append(((A[..., 0] < 30) & (E[k][..., 0] < 30)).mean(1))
                row.append((oa[:, 0] < 30) & (obb[:, 0] < 30)); Q.setdefault(l, []).append(np.stack([np.asarray(r, float) for r in row]))
for l in LI:
    q = np.concatenate(Q[l], 1)
    for m, nm in enumerate(("0-150", "150-300", "300-600")):
        k = q[1] == m; v = q[0][k].astype(int); s = q[:, k]; print(f"\nday {l+1} {nm} km, {(B == m).sum()} pairs, noise correlation {num[l, m] / den[l, m]:.2f}")
        for a, kind in ((0, "difference"), (3, "mean")):
            for o in range(3):
                S, In, F = (s[2 + 7 * c + a + o] for c in range(3)); f = lambda x: "{:+.1f} [{:+.1f},{:+.1f}]".format(*(100 * np.array(boot(bysum(F, v), bysum(x, v))) - 100))
                print(f"  {kind:10s} {ON[o]:10s} field against same {f(S)} | against indep {f(In)} %")
        seen = s[-1]; print("  calm at both: seen {:.3f} | ".format(seen.mean()) + " | ".join(f"{n_} told {s[8 + 7 * c].mean():.3f} Brier {((s[8 + 7 * c] - seen) ** 2).mean():.4f}" for c, n_ in enumerate(("same", "indep", "field"))))
