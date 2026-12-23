"""Cache of real whole balloon columns 10-34 km (u, v, T, ln p). No scoring here.
fit.npz : 1991-2018 soundings; 320 random stations away from the comparison stations (<= 700 each) + the comparison stations (<= 5000 each).
val.npz : 2019-2021 soundings of the same 320 stations (<= 60 each) -- never used in a fit.
case_b5 / case_dev : the balloon columns of the matched cases (rows_*.npz of the earlier session), with ln p.
Only stations listed in strat_rows.npz are opened (holdout stations were dropped there). Rows after 2023 are dropped before any use; rows of 2022-23 only as DEV cases.
Usage: cache.py <chunk 0-3>"""
import os, sys, numpy as np, pandas as pd
sys.path[:0] = [".", "scripts/global"]
CACHE = os.environ["CO_CACHE"]; ch = int(sys.argv[1]); out = os.path.join(CACHE, f"co_{ch}.npz"); assert not os.path.exists(out)
from tempest.ingest.igra_to_heights import MISSING
from tempest.geo import holdout
z = np.load("data/train/strat_rows.npz"); names = z["station"]; cmp_ = set(pd.read_csv("data/kit/global_stations.csv").station)
Z = np.r_[np.arange(10, 31), 32, 34] * 1000.; V = ("u", "v", "T", "lnp")
rng = np.random.default_rng(22); far = np.array([n for n in names if n not in cmp_]); far = np.sort(rng.permutation(far)[:320])
g = pd.read_csv("data/kit/global_stations.csv"); cases = {}
for nm in ("b5", "dev"):
    q = np.load(os.path.join(CACHE, f"rows_{nm}.npz")); c = pd.read_csv(f"data/kit/rebuild/{nm}_cases.csv").iloc[q["idx"]]; assert c.year.max() <= 2023
    cases[nm] = (c.station.to_numpy(), q["time"].astype("datetime64[h]"))
use = np.r_[far, np.array([n for n in names if n in cmp_])][ch::4]; acc = {k: [] for k in ("fit", "val", "b5", "dev")}
for s in use:
    d = np.load(f"data/igra_heights/{s}.npz"); t = d["time"]; yr = t.astype("datetime64[Y]").astype(int) + 1970; la, lo = float(np.median(d["lat"])), float(np.median(d["lon"]))
    assert not holdout.locked_mask(la, lo); cm = s in cmp_
    if not cm and (np.hypot(g.lat - la, (np.abs(g.lon - lo + 180) % 360 - 180) * np.cos(np.radians(la))) < 1.2).any(): continue
    ic = [int(np.flatnonzero(d["heights"] == h)[0]) for h in Z]; keep = np.flatnonzero((yr >= 1991) & (yr <= 2023)); A = np.stack([d[v][:, ic][keep] for v in V], 1); t, yr = t[keep], yr[keep]
    ok = (A[:, :3, 2:9] != MISSING).all((1, 2)) & (A[:, 0, 10] != MISSING) & (A[:, 2, 10] != MISSING)
    pick = {"fit": np.flatnonzero(ok & (yr <= 2018)), "val": np.flatnonzero(ok & (yr >= 2019) & (yr <= 2021))}
    for k, n in (("fit", 5000 if cm else 700), ("val", 0 if cm else 60)): pick[k] = np.sort(rng.permutation(pick[k])[:n])
    if cm:
        for nm, (cs, ct) in cases.items(): pick[nm] = np.flatnonzero(np.isin(t.astype("datetime64[h]"), ct[cs == s]))
    for k, i in pick.items():
        if len(i): acc[k].append((A[i], t[i], np.full(len(i), s), np.full(len(i), la), np.full(len(i), lo), d["elev"][keep][i], np.full(len(i), cm)))
r = {}
for k, a in acc.items():
    for j, nm in enumerate(("A", "t", "s", "lat", "lon", "elev", "cmp")):
        if a: r[f"{k}_{nm}"] = np.concatenate([x[j] for x in a])
np.savez(out, **r); print({k: r[k + "_A"].shape for k in acc if k + "_A" in r})
