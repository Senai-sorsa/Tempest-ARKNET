"""Daily cycle of 10 m wind and near-ground T: the regional launch-site model and the served global set against airport reports 2022-23 inside the box.
Usage: python r7_regional_cycle.py <airport> <lat> <lon> <elev m> <out.csv>"""
import sys, os, glob
import numpy as np, pandas as pd
sys.path[:0] = [os.getcwd()]
import tempest_weather.api as tw
from tempest.output.global_atmosphere import GlobalAtmosphere as GA
s, la, lo, el = sys.argv[1], *map(float, sys.argv[2:5]); ga = GA(threads=3)
fs = [f for y in (2022, 2023) for f in glob.glob(f"data/raw/asos/{s}/{y}*.csv")]
o = pd.concat([pd.read_csv(f, na_values=["M", "T"], usecols=["valid", "sknt", "tmpf"], low_memory=False) for f in fs]); w = pd.to_datetime(o.valid)
ws = pd.to_numeric(o.sknt, errors="coerce").to_numpy() * .514444; T = (pd.to_numeric(o.tmpf, errors="coerce").to_numpy() - 32) / 1.8 + 273.15
sh = ((w.dt.hour + w.dt.minute / 60).to_numpy() + lo / 15) % 24; dy = w.dt.dayofyear.to_numpy(); out = []
for mo in (1, 4, 7, 10):
    d0 = pd.Timestamp(2022, mo, 15); dd = np.abs(dy - d0.dayofyear); dd = np.minimum(dd, 365 - dd)
    for h in range(0, 24, 3):
        dh = np.abs(sh - h); k = (dd <= 15) & (np.minimum(dh, 24 - dh) <= .75); t = d0 + pd.Timedelta(minutes=round(((h - lo / 15) % 24) * 60))
        a, i = tw.atmosphere_set(la, lo, t.tz_localize("UTC").to_pydatetime(), n=128, seed=h + mo * 100, elevation=el, mode="ai")
        g = np.asarray(ga.sample(la, lo, t, 128, h + mo * 100, elevation=el)[0], float); u, v, Tr = (np.asarray(a[c], float) for c in "uvT")
        sr, sg = np.hypot(u[:, 0], v[:, 0]), np.hypot(g[:, 0], g[:, 44])
        out.append((s, mo, h, np.nanmean(ws[k]), sr.mean(), sg.mean(), np.nanmean(T[k]), Tr[:, 0].mean(), g[:, 176].mean(), np.nanmean(np.where(np.isfinite(ws[k]), ws[k] < 1, np.nan)), (sr < 1).mean(), (sg < 1).mean()))
pd.DataFrame(out, columns="id mo h ws_o ws_r ws_g T_o T_r T_g calm_o calm_r calm_g".split()).to_csv(sys.argv[5], index=False); print(s, len(out), i["source"])
