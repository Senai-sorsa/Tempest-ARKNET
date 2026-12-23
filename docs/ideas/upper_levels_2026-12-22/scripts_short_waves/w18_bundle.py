"""Bundle for s1.192: joint wind draw refit on v = .75 (layer + tide_v.part) + .25 F1a v. Writes tide_v.npz, joint_wind_v4.npz (layout of v3) and the drawn arrays for w17_score.py; border check of the tide.
Usage: SPIKE=1 LAG=1 w18_bundle.py <rocket.npz> <rocket_served2.npz> <upper_wind_spread.npz> noisy <drawn arrays npz>"""
import os, sys, numpy as np
sys.path[:0] = [os.path.abspath("../../../.."), os.path.abspath("../scripts_physics_instr"), os.getcwd()]; H0 = os.getcwd(); OUTF = sys.argv[5]; VW = .25
os.chdir("../../../.."); import rk, tide_v; from tempest.output import upper_f1a as uf
with np.load("data/kit/v3/d6/merra2_clim.npz") as c: la0 = c["lat"]
_, A = rk.tide("V"); os.chdir(H0); np.savez_compressed("tide_v.npz", A=np.nan_to_num(A).astype("f4"), lat=la0.astype("f4"), z=np.asarray(uf.geometric(uf.Z), "f8")); TB = dict(np.load("tide_v.npz")); print("knot level", uf.geometric(uf.Z)[8].round(), uf.K34, "tide amplitude m/s 40/50/60/70/76 km, mean of 30-50 N", np.hypot(*np.moveaxis(A[:, :, (la0 >= 30) & (la0 <= 50)], -1, 0)).mean((0, 2))[[11, 16, 21, 26, 29]].round(1))
z = np.arange(30e3, 90e3, 250.); P = lambda la, lo, d, h: tide_v.part(TB, la, lo, d, h, z)
print("largest step m/s: one day", max(np.abs(P(l, 0, d + 1, 14) - P(l, 0, d, 14)).max() for l in range(-85, 90, 10) for d in range(0, 365, 3)).round(2), "| year end", max(np.abs(P(l, 0, 0, 14) - P(l, 0, 365, 14)).max() for l in range(-85, 90, 10)).round(2), "| .2 deg lat", max(np.abs(P(l + .2, 0, d, 14) - P(l, 0, d, 14)).max() for l in np.arange(-85, 85, 1.) for d in range(15, 365, 60)).round(2), "| 250 m height", max(np.abs(np.diff(P(l, 0, d, 14))).max() for l in range(-85, 90, 10) for d in range(15, 365, 60)).round(2), "| 1 hour", max(np.abs(P(l, 0, 15, h + 1) - P(l, 0, 15, h)).max() for l in range(-85, 90, 10) for h in range(24)).round(2))
src = open("w13_top.py", encoding="utf8").read().split("wf = np.clip((68. - hi)")[0]; sys.argv[5] = os.path.join(H0, "joint_wind_v4.npz")
def put(a, b):
    global src; assert src.count(a) == 1, a; src = src.replace(a, b)
put("f(np.stack([.5 * m[:, 1] + .5 * L[0], L[1]], 1))", "f(np.stack([.5 * m[:, 1] + .5 * L[0], .75 * (L[1] + WT) + .25 * m[:, 2]], 1))")
put("mu, _ = chain(X0)", """ZG = uf.geometric(uf.Z)[uf.OUT_K]; WT = np.stack([tide_v.part(TB, float(a), float(o), float(q), float(h), ZG) for a, o, q, h in zip(dd0["lat"], dd0["lon"], dd0["doy"], dd0["hour"])])
mu, _ = chain(X0)""")
exec(compile(src, "w13_top.py", "exec")); lst = (dd0["hour"] + dd0["lon"] / 15) % 24
np.savez(OUTF, joint=joint.astype("f4"), yh=yh.astype("f4"), st=s_, la=lat[K], mon=mon, be=be, SE=SE, lst=lst, hi=hi, mu=mu.astype("f4"), wt=f(WT).astype("f4"), served=served.astype("f4"))
