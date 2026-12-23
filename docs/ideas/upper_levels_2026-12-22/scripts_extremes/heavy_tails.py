"""Reference for the calm / stormy member factor at 19-34 km (t5): y = mu + sd * scale(...) * z, z = the unchanged served noise.
scale = a(|lat|, height, variable) * exp(tau g - tau^2), one g per member from its own stream default_rng([seed, 1185]); E of the squared exp part is 1. Tables of three belts, linear in |lat| between belt middles (12.5, 37.5, 62.5 deg): no border jumps.
Along a corridor keep the same g at every anchor. Run directly: self-checks and the t5 rule again with the border-free tables.   (cwd = repo root)"""
import os, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); MID = np.array([12.5, 37.5, 62.5])
def tables(lat, t=None):
    t = t or dict(np.load(os.path.join(HERE, "tails.npz"))); x = np.clip((np.abs(np.atleast_1d(lat)) - MID[0]) / 25, 0, 2); i = np.minimum(x.astype(int), 1); w = (x - i)[:, None]
    return tuple((1 - w) * t[k][i] + w * t[k][i + 1] for k in ("a", "tau"))
def scale(lat, n, seed):
    a, tau = tables(lat); g = np.random.default_rng([seed, 1185]).standard_normal((n, 1)); return a * np.exp(tau * g - tau**2)
if __name__ == "__main__":
    m = scale(40., 200000, 1); a, tau = tables(40.); print("mean square / a^2 (want 1):", ((m**2).mean(0) / a[0]**2).min().round(3), ((m**2).mean(0) / a[0]**2).max().round(3), "| same seed same draw:", np.array_equal(scale(40., 9, 3), scale(40., 9, 3)), "| jump at 25 and 50 deg:", max(np.abs(tables(q - 1e-6)[0] - tables(q + 1e-6)[0]).max() for q in (25, 50)).round(8))
    P = os.path.dirname(HERE); s = open(os.path.join(HERE, "t5_repair.py"), encoding="utf8").read(); s = s[:s.index("np.savez(")] + s[s.index("def pin("):]
    old = "for k, a, t in ((\"served\", 1., 0.), (\"new\", A[b, j], T2[b, j])):"; assert s.count(old) == 1 and s.count("c = cut(.002, t); sh[k].append(np.abs(z) / a > c); L[k].append(pin(z, a * c, .999)); cr[k].append(crps(z, a, t))") == 1
    s = s.replace("z = R[\"z\"][g][:, j]; o =", "LA = R['lat'][g]; z = R[\"z\"][g][:, j]; o =").replace("z = z[o]\n", "z = z[o]; ta, tt = (q[:, j] for q in HT.tables(LA[o]))\n").replace(old, "for k, a, t in ((\"served\", np.ones(len(z)), np.zeros(len(z))), (\"new\", ta, tt)):")
    s = s.replace("c = cut(.002, t); ", "c = np.interp(t, TG, CG); ").replace("crps(z, a, t))", "crps(z / a, 1., float(t.mean())) * a.mean())")
    TG = np.linspace(0, .4, 41); import sys; sys.path.insert(0, HERE); import heavy_tails as HT
    s = s.replace("J = np.array([int(", "CG = np.array([cut(.002, q) for q in TG]); J = np.array([int(", 1); exec(compile(s, "t5b", "exec"))
