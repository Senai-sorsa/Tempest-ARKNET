"""Look only at the layout of the WIRA-C wind file and the TIDI month table (years, sites, hours)."""
import os, numpy as np
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
for p in ("data/raw/wira_d32.npz", "data/kit/v3/e12/e12b_tidi_v1_clim.npz", "models/global/upper_wind_v1/upper_wind.npz"):
    if not os.path.exists(p): print("no", p); continue
    b = np.load(p, allow_pickle=False); print(p)
    for k in b.files:
        a = b[k]; print("  ", k, a.shape, a.dtype, a.ravel()[:4], a.ravel()[-2:])
