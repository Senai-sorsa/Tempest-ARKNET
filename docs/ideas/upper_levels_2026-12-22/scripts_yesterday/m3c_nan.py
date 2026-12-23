"""Which arrays of the s1.173 rows are NaN, by latitude belt and lead. Usage: m3c_nan.py <g24 dir>"""
import sys, glob, numpy as np
for ld in (24, 120):
    R = [dict(np.load(f)) for f in sorted(glob.glob(f"{sys.argv[1]}/r_????????_{ld}.npz"))]; d = {k: np.concatenate([r[k] for r in R]) for k in ("lat", "lon", "kind", "y", "m_chain", "s_chain", "m_gfs", "m_gfs34", "s_gfs34")}
    print("lead", ld, "files", len(R)); la = d["lat"]
    for kd, nm in ((0, "MLS"), (1, "SABER"), (2, "balloon")):
        for lo, hi in ((-90, -50), (-50, -25), (-25, 0), (0, 25), (25, 50), (50, 90)):
            k = (d["kind"] == kd) & (la >= lo) & (la < hi)
            print(f"  {nm:8s}{lo:4d}..{hi:3d} n {k.sum():5d} finite T at 24/34/46/60 km:", " ".join(f"{a} " + "/".join(f"{np.isfinite(d[a][k][:, 0, z]).mean():.2f}" for z in (3, 8, 14, 21)) for a in ("y", "m_chain", "s_chain", "m_gfs", "m_gfs34", "s_gfs34")))
