"""Why are the served summer easterlies at 62-76 km too strong at 15-62 deg? Usage: sumu.py <rocket_served2.npz>
Obs minus served u by local solar hour, and after adding the MERRA-2 daily tide. RULE (before the run): the tide explains it if adding it takes away >= half of the summer mean gap
at 66-74 km; if not, look at decade trend inside 1969-88 and at the F1a and balance halves apart."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts_physics_instr"))
import numpy as np, warnings; warnings.simplefilter("ignore")
from rk import *
d = np.load(sys.argv[1]); H = np.arange(36, 77, 2.); u = d["Y"][:, 0].astype(float); la, lo, mo, yr = d["lat"].astype(float), d["lon"].astype(float), d["month"].astype(int) + 1, d["year"]
lst = (d["hour"] + lo / 15) % 24; zM = uf.geometric(uf.Z) / 1e3; _, A = tide("U"); A = np.nan_to_num(A)
with np.load("data/kit/v3/d6/merra2_clim.npz", allow_pickle=False) as b: lt = b["lat"]
T = np.zeros(u.shape)
for j in range(len(lt)):
    for m in range(12):
        i = np.where((np.argmin(abs(la[:, None] - lt), 1) == j) & (mo == m + 1))[0]
        if len(i): a, c = (np.interp(H, zM, A[m, :, j, k]) for k in (0, 1)); w = 2 * np.pi * lst[i] / 24; T[i] = np.cos(w)[:, None] * a + np.sin(w)[:, None] * c
ks = [13, 14, 15, 16, 17, 18, 19]; sm = ((mo + 6 * (la < 0) - 1) % 12 + 1); F = lambda x: " ".join("%6.1f" % v for v in np.atleast_1d(x))
print("km", H[ks]); base = .5 * (d["u"][0] + d["u"][1]).astype(float)
for zn, (a, b) in {"15-45": (15, 45), "45-80": (45, 80)}.items():
    for sn, ms in (("summer MJJA", (5, 6, 7, 8)), ("winter NDJF", (11, 12, 1, 2)), ("Mar-Apr", (3, 4)), ("Sep-Oct", (9, 10))):
        q = (abs(la) >= a) & (abs(la) < b) & np.isin(sm, ms); g = lambda X, k=q: np.nanmean((u - X)[k], 0)[ks]
        print(f"\n{zn} {sn}: n", np.isfinite(u[q]).sum(0)[ks]); print("  served      ", F(g(base))); print("  balance half", F(g(d['u'][0]))); print("  F1a half    ", F(g(d['u'][1]))); print("  + tide      ", F(g(base + T)))
        for h0, h1 in ((0, 8), (8, 12), (12, 16), (16, 24)):
            k = q & (lst >= h0) & (lst < h1)
            if np.isfinite(u[k][:, 16]).sum() > 25: print(f"  hour {h0:2d}-{h1:2d} n {np.isfinite(u[k][:, 16]).sum():4d}", F(g(base, k)), "| tide", F(np.nanmean(np.where(np.isfinite(u[k]), T[k], np.nan), 0)[ks]))
        for y0, y1 in ((1969, 1974), (1975, 1980), (1981, 1988)):
            k = q & (yr >= y0) & (yr <= y1)
            if np.isfinite(u[k][:, 16]).sum() > 25: print(f"  {y0}-{y1} n {np.isfinite(u[k][:, 16]).sum():4d}", F(g(base, k)))
