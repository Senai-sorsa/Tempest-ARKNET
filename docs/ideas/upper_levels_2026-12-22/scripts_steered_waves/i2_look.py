"""input look: cache2 fields, MERRA-2 daily file, SABER file"""
import numpy as np, xarray as xr, glob
R = "../../../../data/raw/"
with xr.open_dataset(R + "merra2_d6/20160111.nc4") as d: print(d); print(d["lev"].values)
with np.load("../scripts_upper_34_80/cache2/saber_2016.npz") as z:
    for k in z.files: print(k, z[k].shape, z[k].dtype, z[k].ravel()[:3])
with np.load(R + "sat_d8/saber/2016_011.npz") as z:
    for k in z.files: print(k, z[k].shape, z[k].dtype)
