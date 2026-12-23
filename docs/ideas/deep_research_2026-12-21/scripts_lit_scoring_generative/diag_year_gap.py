"""In-years (B5, 2019-21) vs independent years (DEV, 2022-23) dispersion and dependence. Diagnostic only.
2024 rows of the DEV files are discarded while streaming and never used."""
import zipfile, sys, numpy as np, pandas as pd
from numpy.lib import format as F
R = "data/kit/rebuild/"
def stream(path, var, keep):
    with zipfile.ZipFile(path) as z, z.open(var + ".npy") as f:
        v = F.read_magic(f); shp, fo, dt = (F.read_array_header_1_0 if v == (1, 0) else F.read_array_header_2_0)(f)
        assert not fo and shp[0] == len(keep)
        n = int(np.prod(shp[1:])) * dt.itemsize; out = []
        for k in keep:
            b = f.read(n)
            if k: out.append(np.frombuffer(b, dt).reshape(shp[1:]).astype("f4"))
    return np.stack(out)
def case(path):
    with np.load(path) as z: return z["case"].astype(str)
res = {}
for tag, cs, pre, tr in (("B5", "b5_cases.csv", "b5_gxs_lr4nf4k_s%d.npz", "b5_truth.npz"), ("DEV", "dev_cases.csv", "gxs_lr4nf4k_s%d.npz", "dev_truth.npz")):
    c = pd.read_csv(R + cs); keep = (c.year <= 2023).values
    assert (case(R + tr) == c.case.values).all() and (case(R + pre % 100) == c.case.values).all()
    c = c[keep].reset_index(drop=True); assert c.year.max() <= 2023
    for var in "uvT":
        y = stream(R + tr, var, keep)
        for s in (100, 200, 300):
            x = stream(R + pre % s, var, keep); m = x.mean(1); sd2 = x.var(1, ddof=1); M = x.shape[1]
            e = y - m
            rk = (x < y[:, None]).sum(1).astype("f4"); rk[~np.isfinite(y)] = np.nan
            crps = np.abs(x - y[:, None]).mean(1) - (np.sort(x, 1) * (2 * np.arange(1, M + 1) - M - 1)[None, :, None]).sum(1) / (M * (M - 1))
            res[tag, var, s] = dict(e=e, v=sd2 * (1 + 1 / M), rk=rk, crps=crps, c=c)
        print(tag, var, len(c), sorted(set(c.year)), flush=True)
z = np.arange(44); 
np.savez_compressed(sys.argv[1], **{f"{t}_{v}_{s}_{k}": d[k] for (t, v, s), d in res.items() for k in ("e", "v", "rk", "crps")}, by=res["B5","u",100]["c"].year.values, dy=res["DEV","u",100]["c"].year.values, bs=res["B5","u",100]["c"].station.values.astype(str), ds=res["DEV","u",100]["c"].station.values.astype(str), bt=res["B5","u",100]["c"].time_utc.values.astype(str), dt=res["DEV","u",100]["c"].time_utc.values.astype(str))
