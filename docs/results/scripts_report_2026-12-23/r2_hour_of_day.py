"""Report G/B-issue: balloons fly at 00/12 UTC only. Does the served climate model have the right hour-of-day cycle near the ground?
Served global set (10 m wind speed, t2m) against airport reports 2022-23 (look only), months Jan/Apr/Jul/Oct (+-15 days), 8 local solar hours.
Cycle = value at the hour minus the mean over the 8 hours, so height/exposure offsets cancel. No fitting.
Usage: python r2_hour_of_day.py <part> <parts> <sites total>"""
import sys, os
import numpy as np, pandas as pd
sys.path[:0] = [os.getcwd()]
from tempest.output.global_atmosphere import GlobalAtmosphere as GA
from tempest.geo.holdout import locked_mask
part, parts, ns = map(int, sys.argv[1:4])
st = pd.read_csv("data/raw/asos_global/stations.csv"); st = st[~locked_mask(st.lat.to_numpy(), st.lon.to_numpy())]
st = st.sample(ns, random_state=1).iloc[part::parts]
ga = GA(threads=2); out = []
for r in st.itertuples():
    fs = [f"data/raw/asos_global/{r.id}/{y}.csv" for y in (2022, 2023)]; fs = [f for f in fs if os.path.exists(f)]
    if not fs: continue
    o = pd.concat([pd.read_csv(f, na_values=["M", "T"], usecols=["valid", "sknt", "tmpf"], low_memory=False) for f in fs])
    w = pd.to_datetime(o.valid); ws = pd.to_numeric(o.sknt, errors="coerce").to_numpy() * .514444; T = (pd.to_numeric(o.tmpf, errors="coerce").to_numpy() - 32) / 1.8 + 273.15
    sh = ((w.dt.hour + w.dt.minute / 60).to_numpy() + r.lon / 15) % 24; dy = w.dt.dayofyear.to_numpy()
    for mo in (1, 4, 7, 10):
        d0 = pd.Timestamp(2022, mo, 15); dd = np.abs(dy - d0.dayofyear); dd = np.minimum(dd, 365 - dd)
        for h in range(0, 24, 3):
            dh = np.abs(sh - h); k = (dd <= 15) & (np.minimum(dh, 24 - dh) <= .75); kw = k & np.isfinite(ws); kt = k & np.isfinite(T)
            if kw.sum() < 25 or kt.sum() < 25: continue
            x, _ = ga.sample(r.lat, r.lon, d0 + pd.Timedelta(hours=(h - r.lon / 15) % 24), 128, h + mo * 100)
            x = np.asarray(x, float); s = np.hypot(x[:, 0], x[:, 44])
            out.append((r.id, r.lat, r.lon, mo, h, ws[kw].mean(), s.mean(), (ws[kw] < 1).mean(), (s < 1).mean(), (ws[kw] > 8).mean(), (s > 8).mean(), T[kt].mean(), x[:, 176].mean(), T[kt].std(), x[:, 176].std()))
pd.DataFrame(out, columns="id lat lon mo h ws_o ws_m calm_o calm_m str_o str_m T_o T_m Tsd_o Tsd_m".split()).to_csv(sys.argv[4], index=False)
print(part, len(out))
