"""1 km rocket columns in the row order of rock.npz. usage: s0_prep.py <rocket.npz> <gs dir> <out dir>. Same row mask as rocket_wind.rockets()."""
import sys, os; A = [os.path.abspath(a) for a in sys.argv[1:4]]; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts_geometry_stats"))
from gs import *
r = dict(np.load(A[0], allow_pickle=False)); k = np.load(os.path.join(A[1], "rock.npz")); zq = uf.geometric(uf.Z); zz = r["Z"] * 1000.
at = lambda v, z: np.array([np.interp(z, zz, a.astype(float)) for a in v])
u, v = at(r["U"], zq), at(r["V"], zq); O = uf.OUT_K
ok = np.isfinite(u[:, uf.K34]) & np.isfinite(v[:, uf.K34]) & np.isfinite(u[:, O][:, :6]).all(1)
assert ok.sum() == len(k["lat"]), (ok.sum(), len(k["lat"])); a, b = u[ok][:, O].astype("f4"), k["Y"][:, 0]; assert np.array_equal(np.isfinite(a), np.isfinite(b)) and np.nanmax(np.abs(a - b)) < 1e-3
P = np.stack([r[c][ok] for c in "UVT"], 1).astype("f4")
np.savez(os.path.join(A[2], "prof.npz"), P=P, Z=r["Z"], t=r["t"][ok], tsen=r["tsen"][ok], tcor=r["tcor"][ok], wsen=r["wsen"][ok])
print("rows", ok.sum(), "| finite U V T at 20 25 30 35 40 50 60 70 km"); [print(c, [int(np.isfinite(P[:, i, z - 20]).sum()) for z in (20, 25, 30, 35, 40, 50, 60, 70)]) for i, c in enumerate("UVT")]
