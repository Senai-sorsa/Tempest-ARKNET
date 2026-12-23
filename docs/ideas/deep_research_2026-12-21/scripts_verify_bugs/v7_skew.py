"""Item 6: the fine-tune rows carry inputs at the 0.25 degree store point; the bench and runtime build them at the station. Same rows, both ways.
Table rows <= 2021 (1991-2021). Terrain is read from the existing caches only (nothing written)."""
import os, sys, json
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import numpy as np, pandas as pd, torch
import earthgram_global as EG, add_ple_feature as PLE
from build_balloon_ft import st_elev
from add_terrain_fine_feature import station_coords, TF_NAMES, TFD_NAMES, TFD25_NAMES
from tempest.generator.train import _load
from tempest.generator.sample import Sampler
from tempest.generator.build_global import CLIM_INPUTS, SFC_INPUTS, STATICS, sfc_inputs, sp0_grid
from tempest.geo import global_store as gs
from tempest.geo.clim_global import inputs
from tempest.geo.statics import statics
from tempest.geo.tropo_clim import lookup
torch.set_num_threads(4); rng = np.random.default_rng(0)
D = _load("data/train/rebuild_balloon_ft_uvrhT1kdb_ee_tfs_tfd25_ple16_ix_tle.npz"); n = [str(x) for x in D["cond_names"]]
yr = np.asarray(D["year"]); assert yr.max() <= 2021
s = np.sort(rng.choice(len(yr), 6000, replace=False)); C = np.array(D["cond"][s], np.float32); rp = np.asarray(D["row_point"])[s]; tm = np.asarray(D["row_time"])[s]
la, lo = C[:, 0].astype(float), C[:, 1].astype(float); a, b = station_coords(rp, la, lo)
km = np.hypot((a - la) * 111.2, (((b - lo) + 180) % 360 - 180) * 111.2 * np.cos(np.radians(la)))
pts = gs.points(); up = np.unique(rp); o = statics(pts["lat"], pts["lon"])["oro_m"]; dz = (st_elev(pts, up) - o)
print(f"rows {len(s)}, stations {len(up)}; distance store point - station km: median {np.median(km):.1f}, 95 % {np.percentile(km, 95):.1f}, max {km.max():.1f}")
print(f"dz = station elevation - grid orography (m): median {np.median(dz[up]):+.0f}, 5/25/75/95 % {np.percentile(dz[up], [5, 25, 75, 95]).round(0)}, |dz| > 100 m {np.mean(abs(dz[up]) > 100):.2f}, > 300 m {np.mean(abs(dz[up]) > 300):.2f}")
def build(la, lo, ct, zt, sp0):
    X = C.copy(); X[:, 0], X[:, 1] = la, lo; t = pd.DatetimeIndex(tm); st = statics(la, lo)
    sh = 2 * np.pi * ((t.hour.to_numpy() + lo / 15) % 24) / 24; X[:, n.index("hour_sin")], X[:, n.index("hour_cos")] = np.sin(sh), np.cos(sh)
    for k in STATICS: X[:, n.index(k)] = st[k]
    X[:, n.index("elev_site")] = X[:, n.index("elev_grid")] = st["oro_m"]; X[:, n.index("ztrop_clim")] = lookup(zt, la, lo, t.month.to_numpy())
    X[:, [n.index(k) for k in CLIM_INPUTS]] = inputs(ct, la, lo, tm); X[:, [n.index(k) for k in SFC_INPUTS]] = sfc_inputs(ct, la, lo, tm, st["oro_m"], sp0)
    return X
B = "models/global/bundle_v3/"; ct = dict(np.load(B + "clim_2deg.npz")); zt = dict(np.load("data/kit/rebuild/aud105/tropo_clim_v1_le2021.npz")); sp0 = sp0_grid(ct, pts["lat"], pts["lon"], o)
smp = Sampler("models/rebuild/gxs_lr4nf4k_s100.pt", device="cpu"); assert smp.cond_names == n
ed = json.loads(smp.ple_edges); pj = [i for i, x in enumerate(n) if x.startswith("ple_")]
G = build(la, lo, ct, zt, sp0); G[:, pj] = PLE.from_cond(G, n, ed); S = build(a, b, ct, zt, sp0); S[:, pj] = PLE.from_cond(S, n, ed)
sd = C.std(0) + 1e-9; e = abs(G - C) / sd; print("self-check, rebuilt at the store point against the table: max |diff| in sd", f"{e.max():.4f} at {n[int(e.max(0).argmax())]}; columns above 0.01:", [n[i] for i in np.flatnonzero(e.max(0) > .01)])
r = np.sqrt(((S - G) ** 2).mean(0)) / sd; print("station minus store point, rms in training sd, largest:", ", ".join(f"{n[i]} {r[i]:.3f}" for i in np.argsort(-r)[:16])); print("rows where any static differs:", f"{np.mean(np.any(S[:, [n.index(k) for k in STATICS]] != G[:, [n.index(k) for k in STATICS]], 1)):.3f}")
for nm, cols, f in (("tf", TF_NAMES, "terrain_fine_cache"), ("tfd8", TFD_NAMES, "terrain_dir_cache"), ("tfd25", TFD25_NAMES, "terrain_dir25_cache")):
    with np.load(f"models/global/{f}.npz") as z: kn = {(p, q): v for (p, q), v in zip(map(tuple, z["keys"]), z["vals"])}
    if not set(cols) <= set(n): print(nm, "columns not in the table"); continue
    T = C[:, [n.index(x) for x in cols]]
    for lab, x, y in (("store point", la, lo), ("station", a, b)):
        v = [kn.get((p, q)) for p, q in zip(np.round(x, 4), np.round(y, 4))]; k = np.array([q is not None for q in v]); w = np.array([q for q in v if q is not None])
        print(f"  {nm} table values against {lab} values: found {k.mean():.2f}, equal {np.mean(np.abs(T[k] - w).max(1) < 1e-3) if k.any() else float('nan'):.3f}")
M, nh = 40, 44; Y = np.array(D["target"][s], np.float64); lv = lambda y, v: np.cumsum(y[..., v * nh:(v + 1) * nh], -1)
def run(X):
    out = np.empty((len(X), M, 3, nh), np.float32)
    for i in range(0, len(X), 500):
        torch.manual_seed(i); q = smp(np.repeat(X[i:i + 500], M, 0)).reshape(-1, M, 179); out[i:i + 500] = np.stack([lv(q, v) for v in range(3)], 2)
    return out
g, t_ = run(G), run(S); H = np.asarray(EG.heights()); st = rp.astype(str)
print("model output, same noise: rms change of the ensemble mean / member sd, and CRPS at the station inputs minus CRPS at the store-point inputs (table target; T only to 1 km)")
for v, nm in enumerate("uvT"):
    for lab, lo_, hi in (("0-1 km", 0, 1000), ("1-10 km", 1001, 10000), ("10-18 km", 10001, 18000)):
        L = np.flatnonzero((H >= lo_) & (H <= hi)); y = lv(Y, v)[:, L]; A, Q = g[:, :, v][..., L], t_[:, :, v][..., L]
        ch = np.sqrt(((A.mean(1) - Q.mean(1)) ** 2).mean() / A.var(1).mean()); ca, cq = EG.crps(A, y).mean(1), EG.crps(Q, y).mean(1)
        bt = EG.boot(cq - ca, st, np.random.default_rng(3)); far = np.abs(dz[rp]) > 100
        print(f"  {nm} {lab:9s} mean change {ch:.3f} sd | CRPS " + "{:+.2%} [{:+.2%}, {:+.2%}]".format(*(x / ca.mean() for x in bt)) + f" | rows farther than 10 km {((cq - ca)[km > 10].mean() / ca[km > 10].mean()):+.2%}, |dz| > 100 m {((cq - ca)[far].mean() / ca[far].mean()):+.2%}")
print("\nb5 T bias against dz (model of record, runtime shift applied); slope K/km over station means")
c = pd.read_csv("data/kit/rebuild/b5_cases.csv"); assert c.year.max() <= 2021
dzb = c.elev.to_numpy() - statics(c.lat.to_numpy(), c.lon.to_numpy())["oro_m"]; X = np.load("data/kit/rebuild/b5_lr4nf4k_msw3a.npz")["T"].astype(float).mean(1) - np.load("data/kit/rebuild/b5_truth.npz")["T"]
q = pd.DataFrame(X).groupby(c.station).mean(); z = pd.Series(dzb).groupby(c.station).mean(); print("  station dz m: min/median/max", z.min().round(0), z.median().round(0), z.max().round(0))
for h in (10, 100, 500, 1000, 3000, 5000, 10000):
    l = int(np.argmin(abs(H - h))); bs = [np.polyfit(z.iloc[w] / 1000, q[l].iloc[w], 1)[0] for w in (rng.integers(0, len(z), len(z)) for _ in range(500))]; print(f"  {h:6d} m slope {np.polyfit(z / 1000, q[l], 1)[0]:+.2f} [{np.percentile(bs, 2.5):+.2f}, {np.percentile(bs, 97.5):+.2f}] K/km, rms station bias {np.sqrt((q[l] ** 2).mean()):.2f} K, |dz| > 100: {np.abs(q[l][z.abs() > 100]).mean():.2f}, else {np.abs(q[l][z.abs() <= 100]).mean():.2f}")
