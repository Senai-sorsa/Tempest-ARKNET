"""Does ERA5 (the training data of the base stage) hold the daily 10 m wind cycle at the r2 airport sites? Nearest store point,
2002-2021, Jan/Apr/Jul/Oct (one UTC hour per day, cycling), 8 local solar hours, all days of the month pooled over years.
Usage: python r3_era5_cycle.py <out.csv> <r2 part csvs...>"""
import sys, os
import numpy as np, pandas as pd
sys.path[:0] = [os.getcwd()]
from tempest.geo import global_store as gs
from tempest.geo.statics import statics
from tempest.ingest.fetch_global import CODE
r = pd.concat([pd.read_csv(f) for f in sys.argv[2:]]); st = r.drop_duplicates("id")[["id", "lat", "lon"]].reset_index(drop=True)
p = gs.points(); R = np.pi / 180
d = np.array([np.arccos(np.clip(np.sin(a * R) * np.sin(p["lat"] * R) + np.cos(a * R) * np.cos(p["lat"] * R) * np.cos((p["lon"] - o) * R), -1, 1)) * 6371 for a, o in zip(st.lat, st.lon)])
ix = d.argmin(1); km = d.min(1); s0 = statics(st.lat.to_numpy(), st.lon.to_numpy()); s1 = statics(p["lat"][ix], p["lon"][ix])
st["km"] = km; st["lsm_site"] = s0["lsm"]; st["lsm_pt"] = s1["lsm"]; st["coast_km"] = s0["coast_km"]
dec = lambda z, k: z[k][:, ix].astype(float) * CODE[k][0] + CODE[k][1]
rows = []
for mo in (1, 4, 7, 10):
    W, W100, T, H = [], [], [], []
    for y in range(2002, 2022):
        with np.load(f"{gs.STORE}/{y}-{mo:02d}.npz") as z:
            W.append(np.hypot(dec(z, "u10"), dec(z, "v10"))); W100.append(np.hypot(dec(z, "u100"), dec(z, "v100"))); T.append(dec(z, "t2m"))
            hr = z["valid_time"].astype("datetime64[h]").astype(int) % 24; H.append((hr[:, None] + st.lon.to_numpy() / 15) % 24)
    W, W100, T, H = map(np.concatenate, (W, W100, T, H))
    for h in range(0, 24, 3):
        dh = np.abs(H - h); k = np.minimum(dh, 24 - dh) <= 1.5
        m = lambda x: np.where(k, x, 0).sum(0) / k.sum(0)
        a, b, c, n, cm = m(W), m(W100), m(T), k.sum(0), m(W < 1)
        for j in range(len(st)): rows.append((st.id[j], mo, h, n[j], a[j], b[j], c[j], cm[j]))
o = pd.DataFrame(rows, columns="id mo h n ws_e w100_e T_e calm_e".split()).merge(st, on="id"); o.to_csv(sys.argv[1], index=False); print(len(o), o.n.min(), st.describe().round(2).to_string())
