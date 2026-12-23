"""mast: mean wind speed at the Lindenberg mast (2010-2020) against the same served runs at the default 250 m step and at 10 m steps.
nm: gram_output boundary-layer depth, New Mexico desert, July by hour, and how often it sits on the 1500 m cap. w: vertical wind by height."""
import sys, io, zipfile; sys.path[:0] = ["."]
import numpy as np
from tempest_arknet import api, gram_output as G
from tempest.geo.holdout import locked_mask
part = sys.argv[1]
if part == "mast":
    import h5py
    mon = int(sys.argv[2]); Z = (40, 60, 80, 98); assert not np.any(locked_mask(np.array([52.17]), np.array([14.12])))
    zf = zipfile.ZipFile("data/raw/tall_towers/lindenberg.zip"); T = []
    for q in Z:
        r = []
        for y in range(2010, 2021):
            n = [i for i in zf.namelist() if f"/windagl{q}S1/" in i and i.endswith(f"_{y}{mon:02d}.nc")]
            if n:
                s = h5py.File(io.BytesIO(zf.read(n[0])))[f"windagl{q}S1"][:].astype(float); s[(s < 0) | (s > 60)] = np.nan; r.append(np.nanmean(s))
        T.append((np.mean(r), np.std(r, ddof=1) / len(r) ** .5))
    S = {250: [], 10: []}
    for d in (3, 10, 17, 24):
        for h in ("00:00", "06:00", "12:00", "18:00"):
            for st in S:
                m = api.monte_carlo(api.LaunchSite("x", 52.17, 14.12, 73.), f"2019-{mon:02d}-{d:02d} {h}", "UTC", n=100, seed=d, top_m=2000, step_m=st)
                z = m.mean.alt_m.to_numpy() - 73.; f = lambda c: np.stack([[np.interp(q, z, r) for q in Z] for r in m.values(c)]); S[st].append(np.hypot(f("u"), f("v")).mean(0))
    a, b = np.mean(S[250], 0), np.mean(S[10], 0)
    for i, q in enumerate(Z): print(f"month {mon} {q:3d} m  mast {T[i][0]:.2f} +- {T[i][1]:.2f}  default table {a[i]:.2f} ({100*(a[i]/T[i][0]-1):+.0f} %)  10 m table {b[i]:.2f} ({100*(b[i]/T[i][0]-1):+.0f} %)")
elif part == "nm":
    for hh in (8, 11, 14, 17, 20, 23):
        m = api.monte_carlo(api.LaunchSite("x", 32.99, -106.97, 1400.), f"2022-07-15 {hh:02d}:00", "America/Denver", n=60, seed=1, top_m=5000)
        d = np.array([float(G.gram_output(m, run=r)["BoundaryLayerDepth_m"].iloc[0]) for r in range(60)]); print(f"{hh:02d}h local depth mean {d.mean():.0f} m, share at 1500 m cap {(d >= 1499.9).mean():.2f}")
else:
    m = api.monte_carlo(api.LaunchSite("x", 36.6, -97.5, 318.), "2022-01-15 12:00", "UTC", n=200, seed=1, top_m=80000, step_m=1000)
    w = m.values("w"); z = m.mean.alt_m.to_numpy()
    for h in (0, 1000, 5000, 10000, 15000, 18000, 19000, 25000, 40000, 60000, 79000): j = int(abs(z - 318 - h).argmin()); print(f"{h} m sd w {w[:, j].std():.4f} m/s; link with 18 km {np.corrcoef(w[:, j], w[:, 18])[0, 1]:.2f}")
