"""Step 1a of s1.171. RULE (row, before the run): the new 12 h table removes >= 20 % (rms) of the radiometer's steady 12 h part (v), 40-66 km, at both
sites; kill under 10 % at either. Steady part = harmonic fit over all values of a month. Noise share of it from two halves (odd / even days). Args: rockets(not read) table"""
import sys; sys.argv.insert(1, "x")
import os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts_physics_instr"))
from rk import *
T = np.load(sys.argv[2]); w = np.load("data/raw/wira_d32.npz"); t = w["time"].astype("M8[s]"); zM = uf.geometric(uf.Z) / 1e3; H = np.arange(40, 67, 2.0); assert (T["z"] == uf.Z).all()
la, lo = T["lat"], T["lon"]; pc = lambda a, b: 100 * np.sqrt(a / b) - 100
for c in "vu":
    old = np.nan_to_num(tide(c.upper())[1]); ci = "uv".index(c)
    for s in ("MAIDO", "ALOMAR"):
        g = w["site"] == s; tt = t[g]; lon = float(w["lon"][g][0]); L = ((tt - tt.astype("M8[D]")).astype(float) / 3600 + lon / 15) % 24; mo = tt.astype("M8[M]").astype(int) % 12; dy = tt.astype("M8[D]").astype(int)
        j = int(np.argmin(abs(la - float(w["lat"][g][0])))); k0 = int(np.argmin(abs(lo - lon))); z, x = w["z_" + c][g] / 1e3, w[c][g].astype(float); X = np.full((g.sum(), H.size), np.nan)
        for i in range(len(X)):
            k = np.isfinite(x[i])
            if k.sum() > 2: X[i] = np.interp(H, z[i][k], x[i][k], left=np.nan, right=np.nan)
        G = np.stack([np.ones(len(L))] + [f(2 * np.pi * h * L / 24) for h in (1, 2) for f in (np.cos, np.sin)], 1)
        def fit(r):
            R = np.full((H.size, 4), np.nan)
            for n in range(H.size):
                k = r & np.isfinite(X[:, n])
                if k.sum() > 30: R[n] = np.linalg.lstsq(G[k], X[k, n], rcond=None)[0][1:]
            return R
        ms = np.unique(mo); R = np.array([fit(mo == m) for m in ms]); R1, R2 = (np.array([fit((mo == m) & (dy // 12 % 2 == e)) for m in ms]) for e in (0, 1))
        P = {"old 24 h": np.array([np.concatenate([[np.interp(H, zM, old[m, :, j, i]) for i in (0, 1)], np.zeros((2, H.size))]).T for m in ms])}
        P["new sun-following"] = np.array([np.stack([np.interp(H, zM, T["M"][m, ci, :, j, i]) for i in range(4)], 1) for m in ms]); P["new local"] = np.array([np.stack([np.interp(H, zM, T["C"][m, ci, :, j, k0, i]) for i in range(4)], 1) for m in ms])
        print(f"\n{c} {s} months {ms + 1} | rms left of the steady part, %")
        for nm, p in P.items():
            o = []
            for q in (slice(0, 2), slice(2, 4)):
                a = R[..., q]; k = np.isfinite(a); b = p[..., q]; o.append("%.0f (slope %.2f, r %.2f)" % (pc((a - b)[k] @ (a - b)[k], a[k] @ a[k]), a[k] @ b[k] / max(b[k] @ b[k], 1e-9), a[k] @ b[k] / max(np.sqrt((a[k] @ a[k]) * (b[k] @ b[k])), 1e-9)))
            print(f"  {nm:18s} 24 h {o[0]} | 12 h {o[1]}")
        for nm, q in (("24 h", slice(0, 2)), ("12 h", slice(2, 4))):
            k = np.isfinite(R1[..., q]) & np.isfinite(R2[..., q]); a, b = R1[..., q][k], R2[..., q][k]; print(f"  {nm} correlation between alternate 12-day blocks {a @ b / np.sqrt((a @ a) * (b @ b)):.2f}; size {np.sqrt(2 * np.nanmean(R[..., q] ** 2)):.1f} m/s")
