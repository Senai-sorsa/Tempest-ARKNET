"""Does MERRA-2 ozone (18-34 km, F1a input) step in 2004-10 and does it matter for F1a? Usage: o3step.py
Zonal monthly O3 on MERRA-2 days 1/11/21, 00 UTC: 1996-2003 against 2006-2013, on 18-34 km. Then F1a on SABER rows 2016-21 with O3 as is, with the live climatology, and with the climatology scaled to each era.
RULE (before the run): matters if the late-era climatology changes T CRPS on SABER 36-70 km by >= 1 % against the live climatology (ratio range below 0). Anything less: closed."""
import sys, os
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts_upper_34_80"))
from common import *
from common import load, predict, crps_g, boot_ratio, uf, np
import h5py, glob, inspect
Z9 = np.arange(18, 35, 2.) * 1e3
def one(p):
    with h5py.File(p) as f: o = f["O3"][0, :, :, ::6].astype(float); h = f["H"][0, :, :, ::6].astype(float); la = f["lat"][:]
    o[(o > 1) | (o < 0)] = np.nan; h[h > 1e6] = np.nan; o, h = np.nanmean(o, -1), np.nanmean(h, -1); s = np.argsort(h[:, 45]); h = uf.geometric(h) if hasattr(uf, "geometric") else h
    return int(os.path.basename(p)[4:6]) - 1, la, np.stack([np.interp(Z9, h[s, j], o[s, j]) for j in range(len(la))])
R = {}
for n, (a, b) in {"early": (1996, 2003), "late": (2006, 2013)}.items():
    fs = [f"data/raw/merra2_d6/{y}{m:02d}{d}.nc4" for y in range(a, b + 1) for m in range(1, 13) for d in ("01", "21")]; fs = [f for f in fs if os.path.exists(f)]
    with ThreadPoolExecutor(4) as ex: r = list(ex.map(one, fs))
    R[n] = np.stack([np.nanmean([x[2] for x in r if x[0] == m], 0) for m in range(12)]); la = r[0][1]; print(n, len(fs), "files")
q = 100 * (R["late"] / R["early"] - 1); print("late/early O3 change %, year mean, by height 18..34 km")
for a, b in ((-90, -60), (-60, -30), (-30, 0), (0, 30), (30, 60), (60, 90)): print(f"  {a:4d}..{b:3d}", np.nanmean(q[:, (la >= a) & (la <= b)], (0, 1)).round(1))
np.savez(os.path.join(sys.argv[1], "o3step.npz"), early=R["early"], late=R["late"], la=la)
