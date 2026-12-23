"""0s3 sweep: run api.runtime_check on default + realism="flight" columns at several sites / DEV 2022-23 times (0-80 km)."""
import json, sys
import numpy as np
from tempest_arknet import api

SITES = [("ksc", 28.5, -80.6, 3.0), ("wsmr", 32.4, -106.5, 1200.0), ("kiruna", 67.9, 21.1, 330.0), ("kourou", 5.2, -52.8, 10.0),
         ("mcmurdo", -77.8, 166.7, 20.0), ("denver", 39.7, -105.0, 1609.0)]
TIMES = ["2022-01-15 06:00", "2022-07-15 18:00", "2023-04-10 12:00", "2023-10-20 00:00"]
out = []
for name, la, lo, el in SITES:
    s = api.LaunchSite(name, la, lo, el)
    for t in TIMES:
        for real in ("tables", "flight"):
            try:
                tt, alt, cols, info = api._sample(s, t, "UTC", 30, 7, 80000.0, 250, dict(realism=real))
                bad = api.runtime_check(cols, alt)
            except Exception as e:   # noqa: BLE001
                bad = [f"error {type(e).__name__}: {e}"[:200]]
            out.append(dict(site=name, t=t, realism=real, bad=bad)); print(name, t, real, bad or "ok", flush=True)
n_bad = sum(bool(o["bad"]) for o in out)
print(f"{n_bad}/{len(out)} with problems")
json.dump(out, open(sys.argv[1], "w"), indent=1)
