"""Do the mean-only linear drivers (vf50, QBO, ONI, ...) carry SPREAD information that the generator cannot use?
ERA5 base rows, years <= 2021 only. Fit <= 2012, test 2013-2021. Gaussian CRPS of ridge mean + log-sd models:
A log-sd from place/season only, B plus drivers and drivers x season. The mean model has the drivers in both."""
import struct, zipfile, sys, numpy as np
from math import sqrt, pi
from scipy.special import erf

def mm(path, name):
    """memmap one stored (uncompressed) .npy member of an npz"""
    zi = zipfile.ZipFile(path).getinfo(name + ".npy"); assert zi.compress_type == 0
    with open(path, "rb") as f:
        f.seek(zi.header_offset); h = f.read(30); n, e = struct.unpack("<HH", h[26:30])
        f.seek(zi.header_offset + 30 + n + e); v = np.lib.format.read_magic(f)
        shp, fo, dt = (np.lib.format.read_array_header_1_0 if v == (1, 0) else np.lib.format.read_array_header_2_0)(f); off = f.tell()
    return np.memmap(path, dt, "r", off, shp, "F" if fo else "C")

P = "data/train/rebuild_g4v3_1M_vfad_tf_ee.npz"
base = P
while "target.npy" not in zipfile.ZipFile(base).namelist():
    base = str(np.load(base, allow_pickle=False)["base_npz"])
    if not __import__("os").path.exists(base): base = "data/train/" + base.replace("\\", "/").split("/")[-1]
names = [str(x) for x in np.load(P)["cond_names"]]
C, T = mm(P, "cond"), mm(base, "target")
tn = [str(x) for x in np.load(base)["target_names"]]
assert len(C) == len(T)
rng = np.random.default_rng(0)
N = int(sys.argv[1]) if len(sys.argv) > 1 else 160000
starts = np.sort(rng.choice(len(C) // 200, N // 200, replace=False)) * 200     # blocks of rows: quick reads
idx = (starts[:, None] + np.arange(200)).ravel()
c = np.asarray(C[idx], np.float64); t = np.asarray(T[idx], np.float64)
ix = {n: i for i, n in enumerate(names)}
yr = c[:, ix["year"]]; ok = (yr <= 2021) & np.isfinite(c).all(1); c, t, yr = c[ok], t[ok], yr[ok]
print("rows", len(c), "years", yr.min(), yr.max(), "base", base)
DR = ["oni", "wwv", "qbo30", "qbo50", "vf50"]
S = [n for n in names if n.startswith("clim_") or n in ("doy_sin", "doy_cos", "hour_sin", "hour_cos", "elev_site", "lsm", "ztrop_clim")]
hs = [i for i, n in enumerate(tn) if n.startswith("T_")]
H = np.array([10 if n.endswith("sfc10") else int(n.split("_d")[1]) for n in (tn[i] for i in hs)])
prof = {v: np.cumsum(t[:, [i for i, n in enumerate(tn) if n.startswith(v + "_")]], 1) for v in ("u", "v", "T")}
bands = {"0-1": (0, 1000), "1-5": (1001, 5000), "5-12": (5001, 12000), "12-18": (12001, 18000)}
crps = lambda y, m, s: s * ((z := (y - m) / s) * erf(z / sqrt(2)) + 2 * np.exp(-z * z / 2) / sqrt(2 * pi) - 1 / sqrt(pi))
def ridge(X, Y, lam):
    A = X.T @ X; A[np.diag_indices_from(A)] += lam * len(X); return np.linalg.solve(A, X.T @ Y)
lat = c[:, 0]; tr = yr <= 2012
print(f"{'zone':10s} {'n_te':>6s} var band  dCRPS% drivers in spread [year-bootstrap 95 %]")
for zn, z in {"NH>55": lat > 55, "NH25-55": (lat > 25) & (lat <= 55), "TROP": abs(lat) <= 25, "SH25-55": (lat < -25) & (lat >= -55), "SH<-55": lat < -55}.items():
    a, b = z & tr, z & ~tr
    if a.sum() < 3000 or b.sum() < 1500: print(zn, "few rows", a.sum(), b.sum()); continue
    sc = lambda M: (M - M[a].mean(0)) / np.maximum(M[a].std(0), 1e-9)
    Sx, D = sc(c[:, [ix[n] for n in S]]), sc(c[:, [ix[n] for n in DR]])
    sea = c[:, [ix["doy_sin"], ix["doy_cos"]]]
    one = np.ones((len(c), 1)); two = np.concatenate([2 * sea[:, :1] * sea[:, 1:], 2 * sea[:, 1:] ** 2 - 1], 1)
    FA = np.concatenate([one, Sx, two], 1)
    DD = np.concatenate([D, D * sea[:, :1], D * sea[:, 1:]], 1); FB = np.concatenate([FA, DD], 1)
    for v in ("u", "v", "T"):
        Y = prof[v]; W = ridge(FB[a], Y[a], 1e-3); R = Y - FB @ W
        L = np.log(np.abs(R) + 1e-2 * R[a].std(0))
        out = {}
        for k, F in (("A", FA), ("B", FB)):
            ls = F @ ridge(F[a], L[a], 1e-2); s = np.exp(ls); s *= np.sqrt((R[a] ** 2 / s[a] ** 2).mean(0))
            out[k] = crps(R[b], 0.0, s[b])
        for bn, (lo, hi) in bands.items():
            q = (H >= lo) & (H <= hi); A_, B_ = out["A"][:, q].mean(1), out["B"][:, q].mean(1); yb = yr[b].astype(int); ys = np.unique(yb)
            sa = np.array([A_[yb == y].sum() for y in ys]); sb = np.array([B_[yb == y].sum() for y in ys])
            bs = rng.integers(0, len(ys), (2000, len(ys))); d = 100 * (sb[bs].sum(1) / sa[bs].sum(1) - 1)
            print(f"{zn:10s} {b.sum():6d} {v} {bn:6s} {100*(sb.sum()/sa.sum()-1):+.2f} [{np.percentile(d,2.5):+.2f},{np.percentile(d,97.5):+.2f}]")
