"""Shared: rows, spreads, wave generators. Levels 36..76 km, 2 km step. h = (z - 55) / 20."""
import contextlib, io, os, sys, zlib
GS, SW = [os.path.abspath(a) for a in sys.argv[1:3]]; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts_geometry_stats"))
from gs import *
from scipy.optimize import minimize
with contextlib.redirect_stdout(io.StringIO()):
    import g1_spread as g1
f, e = g1.f, g1.e; h = (ZO / 1e3 - 55) / 20; zk = ZO / 1e3; DZ = np.abs(zk[:, None] - zk[None])
r = {k: v.astype(float) if v.dtype.kind == "f" else v for k, v in np.load(os.path.join(GS, "rock.npz")).items()}
st = r["st"].astype(str); clu = np.unique(np.char.add(np.char.add(st, "_"), (r["year"] * 12 + r["month"]).astype(str)), return_inverse=True)[1]
al = np.abs(r["lat"]); names = sorted(set(st), key=lambda s: zlib.crc32(s.encode())); half = np.isin(st, names[::2]); old = r["year"] <= 1978
mean = lambda d, i, w=.5: w * d["F"][:, i] + (1 - w) * d["L"][:, i - 1]
NOISE = 1.5 * np.exp(.027 * (zk - 40))          # s1b_noise.log: 1.5 2.0 2.6 3.4 m/s at 40 50 60 70 km, no link between levels 2 km apart
B5, S5r, S5e, S5f, RS = {}, {}, {}, {}, {}
R6 = np.exp(-.5 * (DZ / 6) ** 2) + 1e-9 * np.eye(21)
def shape(a, L): return a + (1 - a) * np.exp(-.5 * (DZ / L) ** 2) + 1e-9 * np.eye(21)
for i in (1, 2):                                 # smooth part: five numbers and its height correlation (2 numbers), both from MERRA-2 2016-21
    x = f["Y"][:, i - 1] - mean(f, i); B5[i] = g1.fit(g1.feat(f, i), x); S5r[i], S5e[i], S5f[i] = [g1.sdv(g1.feat(d, i), B5[i]) for d in (r, e, f)]
    x = x / S5f[i]; x = x[np.isfinite(x).all(1)][:, :18]; C = np.corrcoef(x.T)
    p = minimize(lambda p: ((shape(p[0], abs(p[1]) + .5)[:18, :18] - C) ** 2).mean(), [.2, 8.], method="Nelder-Mead").x; RS[i] = (p[0], abs(p[1]) + .5, C)
WL = np.geomspace(3, 45, 36); mm = 2 * np.pi / (WL * 1e3); dm = np.abs(np.gradient(mm)); N2 = 3.6e-4
def gw_amp(p, alpha=1 / 12.):
    """amplitude a(z, m) per wind component: spectrum A (m/m*) / (1 + (m/m*)^4), short-wave end fixed at alpha N2 / m^3, m* from the total size sigma(z)."""
    s = np.exp(p[0] + p[1] * h); ms = np.sqrt(alpha * N2 * np.pi / 4) / s; x = mm[None] / ms[:, None]; F = alpha * N2 / ms[:, None] ** 3 * x / (1 + x ** 4); return np.sqrt(F * dm)
cs = np.cos(mm[None, None] * (zk[:, None, None] - zk[None, :, None]) * 1e3)
def W_gw(p): a = gw_amp(p, np.exp(p[2]) / 12 if len(p) > 2 else 1 / 12.); return np.einsum("im,jm,ijm->ij", a, a, cs)
def W_ar(p): s = np.exp(p[0] + p[1] * h); return s[:, None] * s[None] * np.exp(-DZ / np.exp(p[2]))
def W_wh(p): return np.diag(np.exp(2 * (p[0] + p[1] * h)))
W0 = lambda p: np.zeros((21, 21))
LAG = (0, 1, 2, 4)                                # level, 2 km, 4 km, 8 km differences
def dvar(s5, R, W, l, obs=True):
    """variance of the value (l = 0) or of the difference over l levels, per row, noise of the rocket included if obs."""
    n = NOISE ** 2 * obs; C = np.diag(W)
    if l == 0: return s5 ** 2 + C + n
    a, b = s5[:, :-l], s5[:, l:]; return a * a + b * b - 2 * np.diag(R, l) * a * b + C[:-l] + C[l:] - 2 * np.diag(W, l) + n[:-l] + n[l:]
df = lambda x, l: x if l == 0 else x[:, l:] - x[:, :-l]
def crps(x, s): return np.where(np.isfinite(x), crps_g(np.nan_to_num(x), 0., s), np.nan)
KM = 18                                           # 36-70 km
def fitw(fun, x0, E, s5, R, lags=LAG):
    E, s5 = E[:, :KM], s5[:, :KM]; R = R[:KM, :KM]; base = [np.nanmean(np.abs(df(E, l))) for l in lags]
    def g(p):
        W = fun(p)[:KM, :KM]; n = NOISE[:KM]; o = 0
        for l, b in zip(lags, base):
            C = np.diag(W); v = s5 ** 2 + C + n ** 2 if l == 0 else s5[:, :-l] ** 2 + s5[:, l:] ** 2 - 2 * np.diag(R, l) * s5[:, :-l] * s5[:, l:] + C[:-l] + C[l:] - 2 * np.diag(W, l) + n[:-l] ** 2 + n[l:] ** 2
            o += np.nanmean(crps(df(E, l), np.sqrt(np.maximum(v, 1e-3)))) / b
        return o
    return minimize(g, x0, method="Nelder-Mead", options=dict(maxiter=90, xatol=.01, fatol=1e-5)).x
