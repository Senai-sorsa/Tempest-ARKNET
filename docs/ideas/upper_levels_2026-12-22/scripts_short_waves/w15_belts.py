"""Drawn / seen 2 km bend by belt for v2 (36-64 km) and v3 (36-77 km); look only. Seen from rocket.npz without sensor 051."""
import numpy as np, sys, joint_wind_v2 as a, joint_wind_v3 as c
R = dict(np.load(sys.argv[1], allow_pickle=True)); Z = R["Z"].astype(int); la = np.abs(R["lat"].astype(float)); ok = R["wsen"].astype(str) != "051"; A, C = (dict(np.load(f)) for f in ("joint_wind.npz", "joint_wind_v3.npz")); rng = np.random.default_rng(0)
do = ((R["t"].astype("M8[D]") - R["t"].astype("M8[Y]").astype("M8[D]")).astype(int)).astype(float)
for lo, hi in ((0, 25), (25, 50), (50, 90)):
    J = rng.permutation(np.where(ok & (la >= lo) & (la < hi))[0])[:3000]; z = lambda m: np.zeros((len(J), 2, 1, m.NH)); d = {k: m.draw(b, R["lat"][J].astype(float), do[J], z(m), z(m)[..., 0], np.zeros((len(J), 2, 1, 4)), rng)[:, :, 0] for k, m, b in (("v2", a, A), ("v3", c, C))}
    for h in (40, 50, 60, 62, 66, 68, 70, 72):
        o = np.stack([np.abs(R[k][J][:, Z == h - 2] - 2 * R[k][J][:, Z == h] + R[k][J][:, Z == h + 2])[:, 0] for k in "UV"], 1).astype(float); m = np.isfinite(o); s = [np.median(o[m[:, q], q]) for q in (0, 1)]; f = lambda x: [round(float(np.median(np.abs(x[:, q, h - 38] - 2 * x[:, q, h - 36] + x[:, q, h - 34])) / s[q]), 2) for q in (0, 1)]
        print(lo, hi, h, "km n", int(m[:, 0].sum()), "seen", np.round(s, 1), "v3/seen", f(d["v3"]), "v2/seen", f(d["v2"]) if h <= 62 else "")
