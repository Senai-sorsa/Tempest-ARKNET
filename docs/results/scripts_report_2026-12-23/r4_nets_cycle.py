"""Daily cycle of 10 m wind speed and t2m in: the served ERA5-stage net raw (no spread calibration, no climatology blend) and the
recipe net raw (gxs_lr4nf4k_s100, balloon fine-tune), same sites, months, hours and call as r2. Year 2022 inputs; no truth read here.
Usage: python r4_nets_cycle.py <part> <parts> <out.csv> <r2 part csvs...>"""
import sys, os
import numpy as np, pandas as pd
sys.path[:0] = [os.getcwd(), os.path.join(os.getcwd(), "scripts", "global")]
import torch; torch.set_num_threads(3)
from tempest.output.global_atmosphere import GlobalAtmosphere as GA
from tempest.geo.statics import statics
import rebuild_bench as RB
part, parts = map(int, sys.argv[1:3])
r = pd.concat([pd.read_csv(f) for f in sys.argv[4:]]); n = r.groupby(["id", "mo"]).h.transform("size"); r = r[n == 8]
c = r[["id", "lat", "lon", "mo", "h"]].reset_index(drop=True).iloc[part::parts].reset_index(drop=True)
c["time_utc"] = [pd.Timestamp(2022, m, 15) + pd.Timedelta(minutes=round((h - o / 15) % 24 * 60)) for m, h, o in zip(c.mo, c.h, c.lon)]
c["station"] = "none"; c["elev"] = statics(c.lat.to_numpy(), c.lon.to_numpy())["oro_m"]
def raw(g): g.cal = None; g.floor, g.end = np.zeros_like(g.floor), np.full_like(g.end, 1e9); return g
a = raw(GA(threads=3)); b = raw(GA(threads=3)); smp, setc = RB.pt_raw(b, c, "models/rebuild/gxs_lr4nf4k_s100.pt")
out = []
for i, q in enumerate(c.itertuples()):
    row = [q.id, q.mo, q.h]
    for g in (a, b):
        if g is b: setc(i, q)
        x = np.asarray(g.sample(q.lat, q.lon, q.time_utc, 128, q.h + q.mo * 100)[0], float); s = np.hypot(x[:, 0], x[:, 44])
        row += [s.mean(), (s < 1).mean(), x[:, 176].mean(), x[:, 88].mean(), np.hypot(x[:, 6], x[:, 50]).mean()]
    out.append(row)
pd.DataFrame(out, columns="id mo h ws_a calm_a t2_a T10_a w500_a ws_b calm_b t2_b T10_b w500_b".split()).to_csv(sys.argv[3], index=False); print(part, len(out))
