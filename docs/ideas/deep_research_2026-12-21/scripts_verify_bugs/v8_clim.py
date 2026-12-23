"""Item 2: the 1991-2023 table against the 1991-2020 one at the b5 stations, mid-month 00 and 12 UTC (means and sd of the climatology; no weather data read).
The two tables also differ in grid step (2 and 1 degree), so this is an upper bound on what the extra years changed."""
import numpy as np, pandas as pd
from tempest.geo import clim_global as cg
from tempest.geo.tropo_clim import lookup
c = pd.read_csv("data/kit/rebuild/b5_cases.csv").drop_duplicates("station"); a = cg.load("models/global/bundle_v3/clim_2deg.npz"); b = cg.load("models/global/clim_1deg_le2020.npz")
print("years", int(a["first"]), int(a["last"]), "|", int(b["first"]), int(b["last"]), "| steps", a["lat"][1] - a["lat"][0], b["lat"][1] - b["lat"][0])
t = np.array([f"2001-{m:02d}-15T{h:02d}" for m in range(1, 13) for h in (0, 12)], "datetime64[h]"); la, lo, tt = np.repeat(c.lat, len(t)).to_numpy(), np.repeat(c.lon, len(t)).to_numpy(), np.tile(t, len(c))
(ma, sa), (mb, sb) = cg.predict(a, la, lo, tt), cg.predict(b, la, lo, tt); n = [str(x) for x in a["names"]]; oc = np.repeat((c.elev < 150).to_numpy(), len(t))
for v in ("u", "v", "T"):
    for h in (10, 1000, 5000, 10000, 16000):
        j = n.index(f"{v}_{h}"); d = ma[:, j] - mb[:, j]; print(f"{v} {h:6d} m: mean difference {d.mean():+.3f}, rms {np.sqrt((d ** 2).mean()):.3f} = {np.sqrt((d ** 2).mean() / (sb[:, j] ** 2).mean()):.3f} of the climate sd (stations below 150 m: {np.sqrt((d[oc] ** 2).mean() / (sb[oc, j] ** 2).mean()):.3f}); sd ratio {np.mean(sa[:, j] / sb[:, j]):.3f}")
x, y = (lookup(dict(np.load(f)), la, lo, tt.astype("datetime64[M]").astype(int) % 12 + 1) for f in ("models/global/bundle_v3/tropo_clim.npz", "data/kit/rebuild/aud105/tropo_clim_v1_le2021.npz"))
print(f"tropopause table 1991-2023 against <= 2021 at the b5 stations: differs {np.mean(x != y):.3f} of station-months, rms where different {np.sqrt(((x - y)[x != y] ** 2).mean()):.0f} m, sd over places and months {y.std():.0f} m")
