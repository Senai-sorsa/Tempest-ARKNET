"""Round 6: rare-load tool (certify). (a) same load from the plain sampler and from FrozenMap.heads: mean, sd, 95 / 99 % levels;
(b) the load at a high site when V(h) uses height above the ground (as coded) or above the sea; (c) at which height the peak sits,
and how often the peak below 2 km (not searched) is higher. Ratios between our own runs only."""
import sys
import numpy as np
sys.path.insert(0, ".")
from tempest.output.global_atmosphere import GlobalAtmosphere
from tempest_arknet import certify as C
from tempest.scoring.score import HEIGHTS
name, la, lo, t = {"fl": ("Florida Feb", 28.5, -80.6, "2022-02-10 12:00"), "ki": ("Kiruna Jan", 67.89, 21.1, "2022-01-15 12:00"), "xi": ("Xichang Jan", 28.25, 102.03, "2022-01-15 12:00"), "fj": ("Florida Jul", 28.5, -80.6, "2022-07-15 12:00")}[sys.argv[1]]
g = GlobalAtmosphere(); H = HEIGHTS.astype(float); rng = np.random.default_rng(1)
P = np.concatenate([g.sample(la, lo, t, C_ := 480, s)[0] for s in range(100, 108)])
q = lambda x: (x.mean(), x.std(), *np.percentile(x, [95, 99, 99.7]))
a, ha = C.qalpha(P)
print(name, "plain sampler, 8 seeds x 480:   mean %.0f sd %.0f p95 %.0f p99 %.0f p99.7 %.0f" % q(a), "| peak height p5/50/95", np.percentile(ha, [5, 50, 95]).tolist(), flush=True)
ps = [np.percentile(a[i * 480:(i + 1) * 480], 99) for i in range(8)]; print("   p99 of the 8 single seeds", np.round(ps).tolist())
for s in (0, 1, 2):
    fm = C.FrozenMap(g, la, lo, t, seed=s); n = 3840 // g.K
    b = C.qalpha(fm.heads(rng.standard_normal((n, fm.d))).reshape(-1, 179))[0]
    c = C.qalpha(fm(rng.standard_normal((3840, fm.d))))[0]
    print(f"   frozen map, reference {s}, heads():     mean %.0f sd %.0f p95 %.0f p99 %.0f p99.7 %.0f" % q(b), f"| P(load > plain p99) {(b > np.percentile(a, 99)).mean()*100:.2f} % (should be 1)", flush=True)
    print(f"   frozen map, reference {s}, all inputs:  mean %.0f sd %.0f p95 %.0f p99 %.0f p99.7 %.0f" % q(c), f"| {(c > np.percentile(a, 99)).mean()*100:.2f} %", flush=True)
low, _ = C.qalpha(P, band=(0.0, 1999.0)); print("   peak below 2 km higher than the searched one in %.1f %% of members" % (100 * (low > a).mean()))
gm = float(g.sample(la, lo, t, 2, 0)[1]["ground_m"])
u, v, T, sp = P[:, :44], P[:, 44:88], P[:, 88:132], P[:, 177]; z = np.r_[0.0, H]; Tz = np.column_stack([P[:, 176], T])
rho = np.exp(np.log(sp)[:, None] - np.cumsum(C.G0 * np.diff(z) / (C.R_D * .5 * (Tz[:, 1:] + Tz[:, :-1])), 1)) / (C.R_D * T); k = (H >= 2000) & (H <= 18000)
f = lambda hh: (.5 * rho * (V := C.V_MAXQ * (hh / C.H_MAXQ) ** C.SPEED_EXP) ** 2 * np.degrees(np.arctan(np.hypot(u, v) / V)) / 1000)[:, k].max(1)
print("   grid ground %.0f m; V by sea-level height instead of above-ground: load x %.3f" % (gm, (f(H + gm) / f(H)).mean()))
