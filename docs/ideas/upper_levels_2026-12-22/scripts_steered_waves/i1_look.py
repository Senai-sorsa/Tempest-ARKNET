"""input look: MERRA-2 daily file layout, cache2 fields, SABER file"""
import numpy as np, netCDF4, glob
p = sorted(glob.glob("../../../../data/raw/merra2_d6/2016*.nc4"))[0]
with netCDF4.Dataset(p) as d:
    for k, v in d.variables.items(): print(k, v.dimensions, v.shape, getattr(v, "units", ""))
    print(d["time"][:] if "time" in d.variables else "", d["lev"][:], d["lat"][:3], d["lon"][:3])
with np.load("../scripts_upper_34_80/cache2/saber_2016.npz") as z:
    for k in z.files: print(k, z[k].shape, z[k].dtype, z[k].ravel()[:3])
with np.load("../../../../data/raw/sat_d8/saber/2016_010.npz" if glob.glob("../../../../data/raw/sat_d8/saber/2016_010.npz") else sorted(glob.glob("../../../../data/raw/sat_d8/saber/2016_*.npz"))[0]) as z:
    for k in z.files: print(k, z[k].shape, z[k].dtype)
