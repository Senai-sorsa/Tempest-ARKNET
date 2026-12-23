"""D5: (a) does the served RA28 table fit the current generator? turning before/after. (b) can sign(lat) be read off the current inputs?
ridge probe, held out by 30-degree longitude block. The input table is streamed in chunks (every 15th row kept, about 30 MB)."""
import sys, os, contextlib, io, zipfile
sys.path[:0] = [os.getcwd(), "scripts/global", "docs/ideas/deep_research_2026-12-21/scripts_symmetry_frames"]
import numpy as np
with contextlib.redirect_stdout(io.StringIO()):
    from d3_frames import G, H
from tempest.output.stack_atmosphere import ra28
def veer(z, k): return np.degrees(np.angle(z[..., 0] * z[..., k].conj()))   # + = clockwise with height
assert veer(np.array([1j, 1 + 0j]), 1) > 0                                   # south wind turning to west wind = veering
for tag in ("b5", "dev"):
    c, y, X = G[tag]; lat = c.lat.to_numpy()
    for hem in (1, -1):
        s = (np.sign(lat) == hem) & (abs(lat) > 15)
        for z in (1000, 1500):
            k = int(np.argmin(abs(H - z))); r = []
            for x in X:
                Q = dict(u=x.real.astype(np.float32), v=x.imag.astype(np.float32), T=np.zeros((1, 1, 1), np.float32)); o = ra28(Q, lat, H); w = o["u"] + 1j * o["v"]
                r.append([np.nanmedian(veer(q[s], k)) for q in (y, x, w, np.nanmean(x, 1))])
            print(tag, "NH" if hem > 0 else "SH", z, "median veer 10 m->z: balloons %.1f members %.1f after served RA28 %.1f ens mean %.1f" % tuple(np.mean(r, 0)))
P = "data/train/rebuild_balloon_ft_uvrhT1kdb_ee_tfs_tfd25_ple16_ix_tle.npz"
n = [str(a) for a in np.load(P, allow_pickle=True)["cond_names"]]
with zipfile.ZipFile(P).open("cond.npy") as f:
    v = np.lib.format.read_magic(f); shp, fo, dt = np.lib.format.read_array_header_1_0(f); assert not fo and shp[1] == len(n), (shp, fo)
    B = 15 * 500; C = []
    for i in range(0, shp[0], B): m = min(B, shp[0] - i); C.append(np.frombuffer(f.read(m * shp[1] * dt.itemsize), dt).reshape(m, -1)[::15].astype(np.float32))
C = np.concatenate(C); lat, lon = C[:, n.index("lat")], C[:, n.index("lon")]
F = np.delete(C, [n.index("lat"), n.index("lon")], 1); F = np.nan_to_num((F - np.nanmean(F, 0)) / (np.nanstd(F, 0) + 1e-6)).astype(float)
fold = ((lon % 360) // 30).astype(int) % 5; p = np.zeros(len(F))
for k in range(5):
    a = fold != k; A = np.c_[F[a], np.ones(a.sum())]; W = np.where(lat[a] < 0, .5 / np.mean(lat[a] < 0), .5 / np.mean(lat[a] >= 0))[:, None]   # balanced classes
    w = np.linalg.solve(A.T @ (A * W) + 10 * np.eye(A.shape[1]), (A * W).T @ np.sign(lat[a])); p[~a] = np.c_[F[~a], np.ones((~a).sum())] @ w
print("rows", len(F), "SH share %.3f" % np.mean(lat < 0))
for lo, hi in ((0, 15), (15, 30), (30, 60), (60, 91)):
    s = (abs(lat) >= lo) & (abs(lat) < hi); print(f"|lat| {lo}-{hi}: hemisphere probe accuracy NH, SH", [round(float(np.mean(np.sign(p[s & (np.sign(lat) == h)]) == h)), 3) for h in (1, -1)], "n", s.sum())
