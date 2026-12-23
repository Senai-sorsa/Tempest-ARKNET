"""T1b. What the lost sign costs a user: two things happening together, 2022, copulas from 2021 (saved by t1). Each layer mean is judged against its own
forecast (z = error of the layer mean / forecast sd of the layer mean), event = both z above the 80 % point (z > .8416), so only the TIE between the two is
tested, not each margin. Events are the four corners, pooled per hemisphere side: 'together' = poleward wind error with warm (moist) error, or equatorward
with cold (dry); 'opposite' = the other two.
KILL RULE (before the run): real fault for users only if for days 7-10 the seen rate of 'together' is >= 1.3 x the served rate in both hemispheres (CI > 1.15),
and the mirrored zone copula brings the ratio within .85-1.15."""
from scipy.stats import multivariate_normal as mvn
from common import *
K = np.load("docs/ideas/forecast_research_2026-12-22/scripts_math_algebra/work_copulas.npz"); lat = load(2022, [1])["lat"]; s = mirror(lat); q0 = .8416
zq = np.digitize(np.abs(lat), [20, 45]) if K["MZ"].shape[1] == 3 else np.zeros(400, int)
PAIR = {"v 0-2 km with T 0-2 km": (("v", 10, 2000), ("T", 10, 2000)), "v 5-9 km with RH 2-5 km": (("v", 5000, 9000), ("RH", 2000, 5000)), "u 0-2 km with T 0-2 km": (("u", 10, 2000), ("T", 10, 2000))}
def both(r):   # P(both above) + P(both below), P(opposite corners)
    f = lambda c: 2 * mvn.cdf([-q0, -q0], cov=[[1, c], [c, 1]]); return f(r), f(-r)
TG = np.linspace(-.8, .8, 65); TT = np.array([both(c) for c in TG])
TL = {}
for mo in range(1, 13):                                   # month by month: under 200 MB
  d = resid(2022, [mo])
  for n, (a, b) in PAIR.items():
      fa, fb = layer(*a), layer(*b)
      for B in (1, 2, 3):
          L = np.flatnonzero(LB == B); ok = d["ok"][:, L]; R = np.nan_to_num(d["r"][:, L]); S = np.nan_to_num(d["sd"][:, L], nan=1.)
          pr = {}; za = {}
          for k in ("served", "mirrored"):
              c = np.zeros(ok.shape); va = np.zeros(ok.shape); vb = np.zeros(ok.shape)
              for z in np.unique(zq):
                  i = zq == z; C = CS[B] if k == "served" else .5 * K["M"][B - 1] + .5 * K["MZ"][B - 1][z]
                  A_, B_ = S[:, :, i] * fa, S[:, :, i] * fb; g = s[i] if k == "mirrored" else np.ones((i.sum(), D))
                  A_, B_ = A_ * g, B_ * g; va[:, :, i] = ((A_ @ C) * A_).sum(-1); vb[:, :, i] = ((B_ @ C) * B_).sum(-1); c[:, :, i] = ((A_ @ C) * B_).sum(-1)
              c /= np.sqrt(va * vb); pr[k] = np.interp(c, TG, TT[:, 0]), np.interp(c, TG, TT[:, 1]); za[k] = (R @ fa) / np.sqrt(va), (R @ fb) / np.sqrt(vb)
          for h, m in (("N", lat > 20), ("S", lat < -20)):
              sg = 1 if (h == "N" or a[0] != "v") else -1; o = ok & m; 
              for k in pr:
                  x, y = za[k]; x = x * sg; tog = ((x > q0) & (y > q0)) | ((x < -q0) & (y < -q0)); opp = ((x > q0) & (y < -q0)) | ((x < -q0) & (y > q0))
                  p = pr[k] if sg == 1 else pr[k][::-1]; w = np.where
                  TL.setdefault((n, BN[B], h, k), []).append(np.stack([w(o, q, 0.).sum((1, 2)) for q in (tog, p[0], opp, p[1])], 1))

for (n, B, h, k), x in TL.items():
    x = np.concatenate(x); print(f"{n:26s}{B:6s}{h} {k:9s} together: seen/told %.2f [%.2f, %.2f]  opposite: %.2f [%.2f, %.2f]" % (*boot(x[:, [0]], x[:, [1]]), *boot(x[:, [2]], x[:, [3]])))
