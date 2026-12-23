"""S2a: SABER T profiles (1 km, 20-85 km) with the MERRA-2 column at the same place, within 3 h (00/12 UTC), 2002-2023. No fitting. usage: s2a_pairs.py <out dir>
Up to 260 profiles a day, taken as runs of 2 neighbours on the orbit so that a pair can show how much of the wave size is shared by a region."""
import sys, os, glob, numpy as np
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..")); sys.path[:0] = [os.getcwd(), "scripts/global"]
import build_d6_clim as D6
o = sys.argv[1]; Zt = np.arange(20, 86); G = {k: [] for k in "T X lat lon day hr pair".split()}; np_ = 0
for y in range(2002, 2024):
    for f in sorted(glob.glob(f"data/raw/sat_d8/saber/{y}_*.npz")):
        d = np.datetime64(f"{y}-01-01") + int(f[-7:-4]) - 1; p = "data/raw/merra2_d6/" + str(d).replace("-", "") + ".nc4"
        if not os.path.exists(p): continue
        with np.load(f) as z: T, zk, la, lo, sec, orb, yd = z["T"], z["z_km"], z["lat"], z["lon"], z["sec"] / 3600, z["orbit"], z["yyyyddd"]
        T = T[:, np.searchsorted(zk, Zt)].astype(np.float32); bad = ~((T > 120) & (T < 360)); g = (~bad).all(1) & (yd == y * 1000 + int(f[-7:-4])) & np.isfinite(la + lo) & (np.minimum(abs(sec), abs(sec - 12)) < 3)
        a = np.flatnonzero(g[:-1] & g[1:] & (orb[:-1] == orb[1:]) & (abs(sec[1:] - sec[:-1]) < 150 / 3600)); a = np.sort(np.random.default_rng(int(yd[0])).permutation(a[a % 2 == 0])[:130])
        if len(a) < 10: continue
        R, lat, lon = D6.read_day(p); i = np.stack([a, a + 1], 1).ravel(); h = (abs(sec[i] - 12) < 3).astype(int); j = abs(la[i][:, None] - lat).argmin(1); x = np.rint((((lo[i] + 180) % 360)) / 2.5).astype(int) % 144
        G["T"].append(T[i]); G["X"].append(R[h, :3, :, j * 144 + x].astype(np.float32)); G["lat"].append(la[i]); G["lon"].append(lo[i]); G["day"].append(np.full(len(i), d.astype("datetime64[D]").astype(int))); G["hr"].append(sec[i]); G["pair"].append(np_ + np.repeat(np.arange(len(a)), 2)); np_ += len(a)
    print(y, np_, "VARS", D6.VARS[:3], "Z", D6.Z[0], D6.Z[29], flush=True)
np.savez(o + "/pairs.npz", **{k: np.concatenate(v) for k, v in G.items()})
