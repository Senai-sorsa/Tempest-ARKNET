"""Rocket step variance by height: D_u, D_v at 1 and 2 km steps, N2, q = (Du+Dv)/(2 N2 dz2), and the excess over a smooth profile.
Usage: w2_rockets.py <rocket.npz>. Curvature form: C(dz) = mean (x(z+dz) - 2 x(z) + x(z-dz))^2 drops the linear shear of the mean state."""
import sys
import numpy as np
r = np.load(sys.argv[1]); Z = r["Z"]; U, V, T = (r[k].astype(float) for k in "UVT"); ws = r["wsen"].astype(str); la = np.abs(r["lat"])
N2T = np.where(np.isfinite(T), T, np.nan)
def tm(x):                                  # mean without the wildest 0.2 %
    x = x[np.isfinite(x)]; return np.nan if len(x) < 200 else x[x <= np.quantile(x, .998)].mean()
sets = {"031": ws == "031", "051": ws == "051", "1xx": np.char.startswith(ws, "10"), "60x": np.isin(ws, ["600", "601"]), "031 lat<30": (ws == "031") & (la < 30), "031 lat>50": (ws == "031") & (la > 50),
        "60x lat<30": np.isin(ws, ["600", "601"]) & (la < 30), "60x lat>50": np.isin(ws, ["600", "601"]) & (la > 50)}
for nm, m in sets.items():
    print("==", nm, m.sum()); print("   z   n  | sdshear 1km 2km (m/s/km) | rms curv u,v 1km 2km (m/s) | N2e4 | q1 q2 | rms curv T 1km 2km")
    for z0 in range(22, 74, 4):
        i = np.arange(z0 - 20, z0 - 16); o = []
        n = np.isfinite(U[m][:, i[0]]).sum()
        if n < 200: continue
        t = T[m]; lapse = (t[:, i + 1] - t[:, i - 1]) / 2; n2 = 9.6 / np.nanmean(t[:, i]) * (np.nanmean(lapse) / 1e3 + .0097)
        d = [(tm((U[m][:, i + k] - U[m][:, i]) ** 2) + tm((V[m][:, i + k] - V[m][:, i]) ** 2)) / 2 for k in (1, 2)]
        c = [np.sqrt((tm((U[m][:, i + k] - 2 * U[m][:, i] + U[m][:, i - k]) ** 2) + tm((V[m][:, i + k] - 2 * V[m][:, i] + V[m][:, i - k]) ** 2)) / 2) for k in (1, 2)]
        ct = [np.sqrt(tm((t[:, i + k] - 2 * t[:, i] + t[:, i - k]) ** 2)) for k in (1, 2)]
        print(f"{z0:4d} {n:6d} | {d[0]**.5:5.2f} {d[1]**.5/2:5.2f} | {c[0]:5.2f} {c[1]:5.2f} | {n2*1e4:4.2f} | {d[0]/n2/1e6:.3f} {d[1]/n2/4e6:.3f} | {ct[0]:.2f} {ct[1]:.2f}")
