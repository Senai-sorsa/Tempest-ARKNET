"""Which step of the served global set flattens the daily wind cycle: spread calibration or climatology blend? Land sites of r5.
Usage: python r6_which_step.py <part> <parts> <out.csv> <r3 csv> <r2 part csvs...>"""
import sys, os
import numpy as np, pandas as pd
sys.path[:0] = [os.getcwd()]
from tempest.output.global_atmosphere import GlobalAtmosphere as GA
part, parts = map(int, sys.argv[1:3])
r = pd.concat([pd.read_csv(f) for f in sys.argv[5:]]); r = r[r.groupby(["id", "mo"]).h.transform("size") == 8]
e = pd.read_csv(sys.argv[4]); r = r[r.id.isin(e.id[e.lsm_pt >= .5])].iloc[part::parts]
nocal, noblend, full = GA(threads=3), GA(threads=3), GA(threads=3)
nocal.cal = None; noblend.floor, noblend.end = np.zeros_like(noblend.floor), np.full_like(noblend.end, 1e9)
o = []
for q in r.itertuples():
    row = [q.id, q.mo, q.h]
    for g in (nocal, noblend, full):
        x = np.asarray(g.sample(q.lat, q.lon, pd.Timestamp(2022, q.mo, 15) + pd.Timedelta(hours=(q.h - q.lon / 15) % 24), 128, q.h + q.mo * 100)[0], float)
        row += [np.hypot(x[:, 0], x[:, 44]).mean()]
    o.append(row)
pd.DataFrame(o, columns="id mo h nocal noblend full".split()).to_csv(sys.argv[3], index=False); print(part, len(o), nocal.floor[:3])
