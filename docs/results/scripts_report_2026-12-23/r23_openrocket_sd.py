"""What the OpenRocket wind file carries as gust strength (stddev) when the mean profile is exported: the spread between days, not turbulence."""
import sys, io, tempfile, pathlib; sys.path[:0] = ["."]
import numpy as np, pandas as pd
from tempest_arknet import api, export
for nm, p, tz in (("Oklahoma", (36.6, -97.5, 318.), "America/Chicago"), ("Florida", (28.5, -80.6, 3.), "America/New_York")):
    for d in ("2022-01-15 12:00", "2022-07-15 12:00"):
        m = api.monte_carlo(api.LaunchSite("x", *p), d, tz, n=200, seed=1, top_m=12500)
        with tempfile.TemporaryDirectory() as t:
            a = pd.read_csv(export.openrocket_wind_csv(m.mean, pathlib.Path(t) / "a.csv", "agl")); b = pd.read_csv(export.openrocket_wind_csv(m.run_profile(0), pathlib.Path(t) / "b.csv", "agl"))
        print(nm, d[5:10], "height: speed / stddev / share |", " | ".join(f"{h} m: {r.speed:.1f} / {r.stddev:.1f} / {r.stddev / r.speed:.0%}" for h in (0, 1000, 3000, 6000, 12000) for r in [a.iloc[(a.altitude - h).abs().argmin()]]), "| one member's stddev max", b.stddev.max(), "| wind heights below 250 m in file:", int((a.altitude < 250).sum()))
