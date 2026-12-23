"""Checks of joint_wind_v3 as packaged. RULE (set before): 2 km bend at 36-64 km within 10 % of the v2 form and at 66-76 km within .75-1.35 of its own 64 km value; mean of the draw = given mean within .5 m/s after taking out the low-level link; largest change of the mean per .1 deg / .1 day <= .5 m/s."""
import numpy as np, joint_wind_v2 as a, joint_wind_v3 as c
A, C = (dict(np.load(f)) for f in ("joint_wind.npz", "joint_wind_v3.npz")); n = 4000; bend = lambda x, j: np.median(np.abs(x[..., j - 2] - 2 * x[..., j] + x[..., j + 2]), -1)
for lat, doy in ((0, 15), (28, 15), (28, 196), (45, 15), (65, 15), (65, 196), (-40, 196)):
    o = {}
    for nm, m, b in (("v2", a, A), ("v3", c, C)):
        z = np.zeros((1, 2, n, m.NH)); o[nm] = m.draw(b, np.array([float(lat)]), np.array([float(doy)]), z, z[..., 0], np.zeros((1, 2, n, 4)), np.random.default_rng(0))[0]
    print(lat, doy, "| v3/v2 bend at 40/50/60 km u", *[(bend(o["v3"], h - 36) / bend(o["v2"], h - 36))[0].round(2) for h in (40, 50, 60)], "v", *[(bend(o["v3"], h - 36) / bend(o["v2"], h - 36))[1].round(2) for h in (40, 50, 60)],
          "| v3 bend at 66/68/70/72/74 over 62 km", *[(bend(o["v3"], h - 36) / bend(o["v3"], 26)).round(2).tolist() for h in (66, 68, 70, 72, 74)], "| sd 40/60/70/77", o["v3"].std(1)[:, [4, 24, 34, 41]].round(1).tolist())
def mean(lat, doy, A0=10.):
    out = []
    for w in c.weights(lat, doy):
        K = np.tensordot(w, C["C"].astype(float), 1); out.append(K[np.ix_(c.IH, c.IL)] @ np.linalg.solve(K[np.ix_(c.IL, c.IL)] + np.eye(8), A0 - (w @ C["mm"])[c.IL]))
    return np.array(out)
la = np.arange(-80, 80, .1); print("largest mean change per .1 deg", max(np.abs(np.diff(mean(la, np.full(la.shape, d)), axis=0)).max() for d in (15., 105., 196.)).round(3), "m/s; per .1 day", max(np.abs(np.diff(mean(np.full(3650, l), np.arange(3650) / 10), axis=0)).max() for l in (0., 30., -45., 65.)).round(3))
