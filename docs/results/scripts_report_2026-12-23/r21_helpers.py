"""Flight helpers on real runs. step: what the default 250 m table loses near the ground against the same runs at 10 m steps;
ell: share of landing points inside the 50/90/99 % ellipses; bl: gram_output boundary layer by local hour; tab: two GRAM tables + derived."""
import sys; sys.path[:0] = ["."]
import numpy as np, warnings; warnings.filterwarnings("ignore")
from tempest_arknet import api, rocketry as R, gram_output as G
P = {"Oklahoma": (36.6, -97.5, 318., "America/Chicago"), "Lindenberg": (52.2, 14.1, 73., "Europe/Berlin"), "Florida": (28.5, -80.6, 3., "America/New_York"), "New Mexico": (32.99, -106.97, 1400., "America/Denver")}
def mc(nm, t, n, top=30000, step=250, seed=1):
    la, lo, e, tz = P[nm]; return api.monte_carlo(api.LaunchSite("x", la, lo, e), t, tz, n=n, seed=seed, top_m=top, step_m=step)
part = sys.argv[1]
if part == "step":
    for nm in [sys.argv[2]]:
        for d in ("2022-01-15", "2022-07-15"):
            for hh in ("05:00", "14:00"):
                a, b = mc(nm, f"{d} {hh}", 300, 5000), mc(nm, f"{d} {hh}", 300, 5000, 10)
                za, zb = (m.mean.alt_m.to_numpy() - P[nm][2] for m in (a, b)); o = []
                for h in (20, 50, 100, 150, 200):
                    j = int(abs(zb - h).argmin()); f = lambda c: np.array([np.interp(h, za, r) for r in a.values(c)])
                    sa, sb = np.hypot(f("u"), f("v")), np.hypot(b.values("u")[:, j], b.values("v")[:, j])
                    dv = np.hypot(f("u") - b.values("u")[:, j], f("v") - b.values("v")[:, j]); dT = f("temp") - b.values("temp")[:, j]
                    o.append(f"{h}m {sa.mean():.1f}/{sb.mean():.1f} vec {dv.mean():.1f} T {dT.mean():+.1f}")
                k = [int(abs(zb - h).argmin()) for h in (0, 100)]; tb = b.values("temp")
                inv = lambda T, z, hi: float((T[:, z <= hi].max(1) - T[:, 0]).mean())
                print(f"{nm} {d[5:]} {hh} speed table/fine: " + " | ".join(o) + f" | max shear 0-250 {np.nan_to_num((np.hypot(np.diff(a.values('u')[:, :2], axis=1), np.diff(a.values('v')[:, :2], axis=1)) / 250)).mean():.4f} vs {(np.hypot(np.diff(b.values('u')[:, :26], axis=1), np.diff(b.values('v')[:, :26], axis=1)) / 10).max(1).mean():.4f} /s | inversion 0-250 {inv(a.values('temp'), za, 250):.1f}/{inv(tb, zb, 250):.1f} K")
                if hh == "05:00":
                    for ap in (300., 1000., 3048.):
                        pa, pb = (R.landing_dispersion(m, ap, min(ap, 305.))[0] for m in (a, b)); q = np.hypot(pa.east_m - pb.east_m, pa.north_m - pb.north_m); print(f"   landing {ap:.0f} m: miss between the tables mean {q.mean():.0f} m, 95th {np.percentile(q, 95):.0f} m of mean drift {np.hypot(pb.east_m, pb.north_m).mean():.0f} m")
elif part == "ell":
    from scipy.stats import chi2
    for ap in (3048., 10000., 28000.):
        tot = {.5: [], .9: [], .99: []}
        for nm in P:
            for d in ("2022-01-15 12:00", "2022-07-15 12:00"):
                p, _ = R.landing_dispersion(mc(nm, d, 1000), ap); x = p[["east_m", "north_m"]].to_numpy()
                a, b = x[::2], x[1::2]; c = np.linalg.inv(np.cov(a.T)); y = b - a.mean(0); m = np.einsum("ij,jk,ik->i", y, c, y)
                for q in tot: tot[q].append((m <= chi2.ppf(q, 2)).mean())
        print(f"apogee {ap:.0f} m: held-out share inside", {q: f"{np.mean(v):.3f} (cells {min(v):.3f}-{max(v):.3f})" for q, v in tot.items()})
elif part == "bl":
    import re
    for nm in ("Oklahoma", "Lindenberg"):
        for d in ("2022-01-15", "2022-07-15"):
            for hh in range(1, 24, 4):
                m = mc(nm, f"{d} {hh:02d}:00", 24, 3000); g = [G.gram_output(m, run=r) for r in range(12)]
                c = [k for k in g[0].columns if re.search("bound|stab|ustar|friction|roughn|blh|SigmaW|sigmaw|VerticalWindSD|UnstableBL|Layer", k, re.I)]
                print(nm, d[5:], f"{hh:02d}h", {k: round(float(np.mean([np.asarray(x[k], float)[0] for x in g])), 2) for k in c})
else:
    m = mc("New Mexico", "2022-07-15 12:00", 24, 60000, 1000); f = m.run_profile(0); la, lo = P["New Mexico"][:2]
    a, b, d = R.gram_table(f, la, lo), G.gram_output(m, run=0), R.derived(f, la)
    print("rows", len(a), len(b)); both = [c for c in a.columns if c in b.columns]; print("gram_table only", [c for c in a.columns if c not in b.columns])
    for c in both:
        x, y = np.asarray(a[c], float), np.asarray(b[c], float); k = np.nanargmax(np.where(np.isfinite(x - y), abs(x - y), -1)); print(f"  {c}: largest gap at {f.alt_m.iloc[k]:.0f} m  {x[k]:.5g} vs {y[k]:.5g}; nan {np.isnan(x).sum()}/{np.isnan(y).sum()}")
    print("derived", list(d.columns)); print(d.iloc[[0, 5, 10, 17, 25, 40, 55]].round(5).to_string())
