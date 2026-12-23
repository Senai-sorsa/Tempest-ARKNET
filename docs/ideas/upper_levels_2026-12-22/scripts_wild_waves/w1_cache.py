"""Cache for T1: ERA5 00 UTC, every 5th day 1991-2023, 6 deg latitude x 10 deg longitude, 18 levels, T u v (float16).
One GRIB message in memory at a time. 2022-23 are DEV (looked at only). Output goes to the session scratch folder (argv 1), not the repo."""
import sys, os, glob, numpy as np, eccodes as ec
OUT = sys.argv[1]; Y = range(int(sys.argv[2]), int(sys.argv[3]) + 1)
assert max(Y) <= 2023
LEV = [62, 58, 55, 50, 42, 36, 29, 26, 22, 18, 14, 11, 9, 7, 5, 4, 3, 2]
VI = {"t": 0, "u": 1, "v": 2}; LA = np.arange(0, 91, 3)[1:-1]  # rows: 84 .. -84 step 6 deg; poles left out
LO = np.arange(0, 180, 5)
for y in Y:
    o = os.path.join(OUT, f"e5_{y}.npz")
    if os.path.exists(o): continue
    D = {}
    for p in sorted(glob.glob(f"data/raw/era5_ml/{y}/{y}-??.grib")):
        with open(p, "rb") as f:
            while (g := ec.codes_grib_new_from_file(f)) is not None:
                s = ec.codes_get(g, "shortName"); l = ec.codes_get(g, "level")
                if s in VI and l in LEV and ec.codes_get(g, "dataTime") == 0:
                    d = ec.codes_get(g, "dataDate")
                    a = D.setdefault(d, np.full((3, len(LEV), len(LA), len(LO)), np.nan, np.float32))
                    a[VI[s], LEV.index(l)] = ec.codes_get_values(g).reshape(91, 180)[np.ix_(LA, LO)]
                ec.codes_release(g)
    k = sorted(D); X = np.stack([D[d] for d in k]); X[:, 0] -= 250
    np.savez(o, X=X.astype(np.float16), date=np.array(k), lev=LEV, lat=90 - 2 * LA, lon=2 * LO); print(y, X.shape, np.isnan(X).mean(), flush=True)
