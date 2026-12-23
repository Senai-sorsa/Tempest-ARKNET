"""Does the fine detail of realism="flight" (100-500 m) still fit when members come from the V3 recipe or have re-dealt winds, and are its PEAKS right?
Part 1: real 2019 raw sondes (10 m grid; the detail law was fitted on 2017-18). Take the sonde's own values at the 44 model heights, add the detail
(state-conditional, as served), compare rms and the largest wind change over 100 / 200 / 500 m per height band with the sonde itself.
Part 2: DEV 2022-23 (look only): the balloons' model-height values + detail (reference) against each member set + the same detail.
A ratio of 1 = nothing counted twice, nothing missing. Set before the run: fault if a ratio is outside .9-1.1."""
import glob, sys
import numpy as np, pandas as pd
sys.path.insert(0, "scripts/global"); sys.path.insert(0, ".")
from tempest_arknet import subgrid as sg
rng = np.random.default_rng(0); H, FINE = sg.H, sg.FINE
BAND = {"0-2": (0, 2000), "2-10": (2000, 10000), "10-18": (10000, 18000)}; DZ = (100, 200, 500)
def fine(u, v): return tuple(np.stack([np.interp(FINE, H, r) for r in q]) for q in (u, v))
def served(u, v, T, lat, mon, seed):
    m = sg.cond_mult(u, v, T, lat, mon, np.random.default_rng([seed, 4])); r = np.random.default_rng([seed, 21]); a, b = fine(u, v)
    return a + sg.draw(len(u), r, sg.PARAMS_RAW, m), b + sg.draw(len(u), r, sg.PARAMS_RAW, m), m
def stats(u, v):
    o = {}
    for d in DZ:
        k = d // 10; s = np.hypot(u[:, k:] - u[:, :-k], v[:, k:] - v[:, :-k])
        for b, (lo, hi) in BAND.items():
            q = s[:, (FINE[:-k] >= lo) & (FINE[k:] <= hi)]; o[d, b] = (q ** 2).mean(1), q.max(1)
    return o
def show(name, a, b):
    for d in DZ:
        print(f"  {name:12s} {d:4d} m  " + "  ".join(f"{k}: rms {np.sqrt(np.nanmean(a[d,k][0])/np.nanmean(b[d,k][0])):.2f} peak mean {np.nanmean(a[d,k][1])/np.nanmean(b[d,k][1]):.2f} peak 95% {np.nanquantile(a[d,k][1],.95)/np.nanquantile(b[d,k][1],.95):.2f} 99% {np.nanquantile(a[d,k][1],.99)/np.nanquantile(b[d,k][1],.99):.2f}" for k in BAND), flush=True)
print("PART 1 real sondes 2019: served detail on the sonde's own model-height values / the sonde")
P = []; L = []; M = []; TT = []
for f in sorted(glob.glob("data/kit/rebuild/gx21_raw/*.npz")):
    z = np.load(f); y = z["year"]; X = z["X"]
    ok = (y == 2019) & np.isfinite(X).all((1, 2)) & (z["dz"] < 12); P.append(X[ok]); L.append(z["lat"][ok]); M.append(z["month"][ok])
X = np.concatenate(P).astype(float); lat = np.concatenate(L); mon = np.concatenate(M); print("sondes", len(X))
un, vn = X[:, 0][:, sg.NODE], X[:, 1][:, sg.NODE]
# no T in these files: standard-type profile by latitude (enters only through N2, a weak term)
trop = 17000 - 8000 * np.clip((abs(lat) - 20) / 40, 0, 1); T0 = 300 - 35 * np.clip((abs(lat) - 15) / 60, 0, 1)
Tn = T0[:, None] - .0065 * np.minimum(H[None], trop[:, None])
a, b, m = served(un, vn, Tn, lat, mon, 1); S0 = stats(X[:, 0], X[:, 1]); show("served", stats(a, b), S0)
a, b = fine(un, vn); show("no detail", stats(a, b), S0)
print("PART 2 members + detail / balloons' model-height values + detail, DEV 2022-23")
c = pd.read_csv("data/kit/rebuild/dev_cases.csv"); dev = c.year.isin([2022, 2023]).values; t = np.load("data/kit/rebuild/dev_truth.npz")
ok = dev & np.isfinite(t["u"]).all(1) & np.isfinite(t["v"]).all(1) & np.isfinite(t["T"]).all(1); lat = c.lat[ok].values; mon = pd.to_datetime(c.time_utc[ok]).dt.month.values
T = t["T"][ok].astype(float); T = T + 273.15 if np.nanmedian(T) < 150 else T; print("balloons", ok.sum())
rep = 6; ref = [served(t["u"][ok].astype(float), t["v"][ok].astype(float), T, lat, mon, 10 + k) for k in range(rep)]
B = stats(np.concatenate([r[0] for r in ref]), np.concatenate([r[1] for r in ref])); mb = np.sqrt(np.mean([np.mean(r[2] ** 2, 0) for r in ref], 0))
for k, f in dict(default="dev_model", recipe_raw="lr4nf4k_msw3a", recipe="lr4nf4k_msw3a_lqm70s50_sshigh_uv_a16blrocap", snap="lr4nf4k_msw3a_lqm70s50_sshigh_uv_a16blrocapsnap").items():
    z = np.load(f"data/kit/rebuild/{f}.npz"); u, v, Tq = (z[q][ok] for q in ("u", "v", "T")); Tq = Tq + 273.15 if np.nanmedian(Tq) < 150 else Tq
    j = rng.permutation(100)[:rep]; o = [served(u[:, i].astype(float), v[:, i].astype(float), Tq[:, i].astype(float), lat, mon, 10 + n) for n, i in enumerate(j)]
    show(k, stats(np.concatenate([r[0] for r in o]), np.concatenate([r[1] for r in o])), B); mm = np.sqrt(np.mean([np.mean(r[2] ** 2, 0) for r in o], 0)) / mb
    print("     detail size against reference by band: " + " ".join(f"{n} {mm[(sg.MID >= lo) & (sg.MID < hi)].mean():.2f}" for n, (lo, hi) in BAND.items()))
