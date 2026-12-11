"""Reference outputs before any site-elevation change (global mode F iteration 1): runtime + API at fixed queries, for the bit-identity check at the end."""
import sys, json, numpy as np
from tempest.output.global_atmosphere import GlobalAtmosphere
out = sys.argv[1]
ga = GlobalAtmosphere("models/global/bundle_v3")
res = {}
for k, (la, lo, w, n, s) in enumerate([(28.32, -16.38, "2024-03-01 12:00", 199, 3), (40.0, -105.0, "2025-07-15 00:00", 250, 0), (-75, 0, "2027-01-15 12:00", 50, 7)]):
    x, info = ga.sample(la, lo, w, n, s)
    res[f"x{k}"] = x; res[f"info{k}"] = json.dumps(info)
from tempest_arknet.api import global_atmosphere
df, info = global_atmosphere(28.32, -16.38, "2024-03-01 12:00", tz="UTC", n=30, seed=5)
res["api"] = df.to_numpy(); res["api_cols"] = np.array(df.columns.astype(str)); res["api_info"] = json.dumps(info, default=str)
np.savez(out, **res)
print("wrote", out, {k: v.shape for k, v in res.items() if hasattr(v, "shape")})
