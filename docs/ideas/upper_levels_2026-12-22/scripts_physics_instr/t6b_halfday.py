"""Follow-up of t6, no pass rule (a look): is the 12 h tide in WIRA-C steady (vector mean over days) or only noise, and how much of the steady
24 h part per month does the MERRA-2 tide remove? 12 h tide cannot come from 00 / 12 UTC tables."""
from rk import *
w = np.load("data/raw/wira_d32.npz", allow_pickle=False); t = w["time"].astype("M8[s]"); zM = uf.geometric(uf.Z) / 1e3; H = np.arange(40, 71, 2.0)
with np.load("data/kit/v3/d6/merra2_clim.npz", allow_pickle=False) as b: la = b["lat"]
for c in "vu":
    A = np.nan_to_num(tide(c.upper())[1])
    for s in ("MAIDO", "ALOMAR"):
        g = w["site"] == s; tt = t[g]; L = ((tt - tt.astype("M8[D]")).astype(float) / 3600 + float(w["lon"][g][0]) / 15) % 24; mo = tt.astype("M8[M]").astype(int) % 12; j = int(np.argmin(abs(la - float(w["lat"][g][0]))))
        z, x = w["z_" + c][g] / 1e3, w[c][g].astype(float); X = np.full((g.sum(), H.size), np.nan)
        for i in range(len(X)):
            k = np.isfinite(x[i])
            if k.sum() > 2: X[i] = np.interp(H, z[i][k], x[i][k], left=np.nan, right=np.nan)
        a = b_ = 0
        for m in np.unique(mo):
            r = mo == m; R = np.full((H.size, 5), np.nan); G = np.stack([np.ones(r.sum())] + [f(2 * np.pi * h * L[r] / 24) for h in (1, 2) for f in (np.cos, np.sin)], 1)
            for n in range(H.size):
                k = np.isfinite(X[r, n])
                if k.sum() > 60: R[n] = np.linalg.lstsq(G[k], X[r, n][k], rcond=None)[0]
            P = np.stack([np.interp(H, zM, A[m, :, j, i]) for i in (0, 1)], 1); q = (H <= 66) & np.isfinite(R[:, 0]); a += ((R[q, 1:3] - P[q]) ** 2).sum(); b_ += (R[q, 1:3] ** 2).sum()
            hr = (np.arctan2(R[:, 4], R[:, 3]) * 12 / 2 / np.pi) % 12
            print(c, s, "month", m + 1, "| 24 h size", " ".join("%.0f" % v for v in np.hypot(*R[:, 1:3].T)), "| MERRA-2", " ".join("%.0f" % v for v in np.hypot(*P.T)), "| 12 h size@hour", " ".join("%.0f@%.0f" % v for v in zip(np.hypot(R[:, 3], R[:, 4]), hr)))
        print(f"  steady 24 h part, rms left after MERRA-2 tide, 40-66 km: {100 * np.sqrt(a / b_) - 100:.0f} %")
