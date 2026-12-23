"""Daily cycle of 2 m temperature: served global set against airports, 2022-23 (look only). January and July, 8 hours a day.
Observed: mean over all days of the month at each hour. Served: ensemble mean on the 15th. Usage: python r14_t_cycle.py <part> <parts> <out.csv>"""
import sys, os
import numpy as np, pandas as pd
sys.path[:0] = [os.getcwd()]
from tempest.output.global_atmosphere import GlobalAtmosphere as GA
from tempest.geo.holdout import locked_mask
part, parts = int(sys.argv[1]), int(sys.argv[2]); R = "data/raw/asos_global"; s = pd.read_csv(f"{R}/stations.csv"); c = {k.lower(): k for k in s.columns}
I, A, O = c["id"], c["lat"], c["lon"]   # no height in the list: the model ground is used, so only the cycle counts, not the level
s = s[~locked_mask(s[A].to_numpy(float), s[O].to_numpy(float))]; s = s.iloc[np.random.default_rng(2).permutation(len(s))[:72]].iloc[part::parts]; ga = GA(threads=2); out = []
for _, q in s.iterrows():
    try: d = pd.concat([pd.read_csv(f"{R}/{q[I]}/{y}.csv", usecols=["valid", "tmpf"], na_values=["M", "T"]) for y in (2022, 2023)])
    except (FileNotFoundError, ValueError): continue
    t = pd.to_datetime(d.valid).dt.round("h"); T = (pd.to_numeric(d.tmpf, errors="coerce") - 32) / 1.8 + 273.15
    for m in (1, 7):
        for h in range(0, 24, 3):
            o = T[(t.dt.month == m) & (t.dt.hour == h)].dropna()
            if len(o) < 40: continue
            x = np.mean([np.asarray(ga.sample(q[A], q[O], pd.Timestamp(y, m, 15, h), 24, 7)[0], float)[:, 176].mean() for y in (2022, 2023)])
            out.append((q[I], q[A], m, h, (h + q[O] / 15) % 24, o.mean(), x))
pd.DataFrame(out, columns="id lat month utc lst obs served".split()).to_csv(sys.argv[3], index=False); print(part, len(out))
