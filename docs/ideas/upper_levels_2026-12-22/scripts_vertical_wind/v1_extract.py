"""Balloon rise rate 0-34 km (truth for vertical wind) from the raw 1-2 s BUFR archives, to a scratch folder.
Usage: v1_extract.py <outdir> <tar...>. Station and year rules are those of data/kit/rebuild/gx21_raw_refit.py extract (its code runs);
only the grid (50 m) differs, and the T slot holds the time since launch (s). Output X = (n, [u, v, time], 681)."""
import argparse, os, sys
R = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *[".."] * 4))
sys.path.insert(0, os.path.join(R, "data", "kit", "rebuild"))
import numpy as np
import eccodes as ec
import gx21_raw_refit as g
import bufr_to_heights as bh
get = ec.codes_get_array
def trimmed(h, key, *a, **k):   # the wind-shear block at the end of a message repeats timePeriod once
    x = get(h, key, *a, **k)
    return x[:len(get(h, key.replace("timePeriod", "airTemperature")))] if key.endswith("timePeriod") else x
ec.codes_get_array = trimmed
bh.KEYS = tuple("timePeriod" if k == "airTemperature" else k for k in bh.KEYS)
g.gx.FINE = np.arange(0., 34001., 50.); g.gx.NF = len(g.gx.FINE); g.OUT = os.path.join(sys.argv[1], "rise")
p = lambda *a: os.path.join(R, *a)
g.extract(argparse.Namespace(tars=sys.argv[2:], points=p("data", "raw", "era5_global", "points.npz"), holdout=p("configs", "global_holdout.toml"),
          igra_list=p("data", "raw", "igra_list", "igra2-station-list.txt"), min_levels=1000, max_dz=15., per_tar=400, per_station=5, with_t=True))
