"""What is in the inputs. usage: i0_look.py <scratch dir>"""
import sys, numpy as np
S = sys.argv[1]
for p in ("rocket/rocket.npz", "gs/rock.npz", "sw/prof.npz"):
    with np.load(f"{S}/{p}") as z: print(p, {k: (z[k].shape, str(z[k].dtype)) for k in z.files})
z = np.load(f"{S}/sw/prof.npz"); r = np.load(f"{S}/gs/rock.npz"); P = z["P"]; print("Z", z["Z"][[0, 1, -1]], "t", z["t"][:3])
print("finite per level", {c: [int(np.isfinite(P[:, i, k]).sum()) for k in range(0, P.shape[2], 4)] for i, c in enumerate("UVT")})
st = r["st"].astype(str)
for s in np.unique(st):
    g = st == s; c = np.isfinite(P[g][:, :2, 20:41]).all((1, 2)); print(s, "lat %.0f" % r["lat"][g][0], "n", g.sum(), "years", r["year"][g].min(), r["year"][g].max(), "full uv 40-60 km", c.sum(), "of these 1979-88", (c & (r["year"][g] > 1978)).sum(), "sensors", np.unique(z["wsen"][g])[:6])
d = np.load("../scripts_upper_34_80/cache2/saber_2020.npz"); print({k: d[k].shape for k in d.files}); 
import glob; f = sorted(glob.glob("../../../../data/raw/sat_d8/saber/2020_*.npz")); print(len(f), [ (k, np.load(f[0])[k].shape) for k in np.load(f[0]).files]); print(np.load(f[0])["z_km"][:5], np.load(f[0])["z_km"][-2:])
