"""Fine balloons 16-34 km above ground (u, v, T on a 10 m grid) from the raw 1-2 s BUFR archives, to a scratch folder.
Usage: w1_extract.py <outdir> <tar...>. Same station and year rules as data/kit/rebuild/gx21_raw_refit.py extract (its code runs, only the grid differs).

QUESTION (short waves above 18 km): members are smooth between model levels (1 km to 34 km, 2 km above), so a simulated vehicle
feels no short waves from 18 to 80 km. Can one law, fitted on fine balloons, give them up to 80 km?
RULE (set 2026-12-23 before any number was seen). D(dz) = mean squared change over a height step; q = (D_u + D_v) / (2 N^2 dz^2).
 L1 height law inside balloons: q or D fitted on 18-26 km gives D at 28-32 km within +-15 % at 100, 300 and 1000 m (N-scaled or density-grown, best of the two chosen on 2017-18, judged on 2019).
 L2 carry to rockets: the law, times the rocket/balloon response seen where both exist (20-30 km), gives rocket D_u, D_v at 40-60 km within +-20 % at 1 and 2 km.
 L3 layer: members + detail layer have D within [0.9, 1.1] of 2019 balloons at 100, 300, 500 m, 18-32 km, and never change the values at model levels.
If L2 fails, the layer is only offered to 34 km from balloons, and above from the rockets' own amplitude.
"""
import argparse
import os
import sys

R = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *[".."] * 4))
sys.path.insert(0, os.path.join(R, "data", "kit", "rebuild"))
import numpy as np
import gx21_raw_refit as g

g.gx.FINE = np.arange(16000., 34001., 10.)
g.gx.NF = len(g.gx.FINE)
g.OUT = os.path.join(sys.argv[1], "bal")
p = lambda *a: os.path.join(R, *a)
g.extract(argparse.Namespace(tars=sys.argv[2:], points=p("data", "raw", "era5_global", "points.npz"), holdout=p("configs", "global_holdout.toml"),
          igra_list=p("data", "raw", "igra_list", "igra2-station-list.txt"), min_levels=1000, max_dz=15., per_tar=600, per_station=8, with_t=True))
