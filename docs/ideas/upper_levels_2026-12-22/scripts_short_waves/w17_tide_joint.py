"""The joint wind draw (s1.182 v3) on a better mean of v: daily 24 h tide (rk.tide, MERRA-2 month means to 2021) and F1a v at weight VW, tide on the layer part only.
Why: w16 shows real v above 44 km 3-8 m/s more southerly than drawn, own past flights know it. s1.158 (b)-(d) had better scores but failed on the rocket range .78-.80, which the joint draw repairs.
RULE (set before): against the joint draw as it stands, rockets at stations left out: v 36-70 km better by >= 5 %, range below 0 and >= 80 % of stations; 90 % range 40-66 km .80-.90; u unchanged; 1 km step not worse than +.5 %; night launches (local 20-06 h) not worse (a tide, not a fixed shift).
Extra w beyond the tide is taken only if it adds >= 1 % and also helps on balance wind (known: .25 -4.6 %, .5 -.4 % more, tide-free).
TIDE=2: the full tide whatever the weight (added after the first score: with w .5 a midday rest of .8 m/s stays, so F1a v holds little of the tide).
Usage: env VW, TIDE; same arguments as w13_top.py, last argument = output npz of the drawn arrays (not a bundle)"""
import os
VW, TIDE = float(os.environ.get("VW", 0)), int(os.environ.get("TIDE", 0)); src = open("w13_top.py", encoding="utf8").read().split("wf = np.clip((68. - hi)")[0]
import sys; OUTF = sys.argv[5]; sys.argv[5] = "-"
old = "f(np.stack([.5 * m[:, 1] + .5 * L[0], L[1]], 1))"; assert src.count(old) == 1
src = src.replace(old, "f(np.stack([.5 * m[:, 1] + .5 * L[0], (1 - VW) * L[1] + (1 if TIDE == 2 else 1 - VW) * bool(TIDE) * WT + VW * m[:, 2]], 1))")
a = "mu, _ = chain(X0)"; assert src.count(a) == 1
src = src.replace(a, """sys.path.insert(0, os.path.join(os.path.dirname(HERE), "scripts_physics_instr")); import rk
ftide, _ = rk.tide("V"); lst = (dd0["hour"] + dd0["lon"] / 15) % 24; WW = np.nan_to_num(ftide(dd0["month"], dd0["lat"], lst)); ZG = uf.geometric(uf.Z)[uf.OUT_K]; WT = WW[:, uf.OUT_K] - WW[:, uf.K34][:, None] * np.exp(-(ZG - ZG[0]) / 30e3)
""" + a)
exec(compile(src, "w13_top.py", "exec"))
np.savez(OUTF, joint=joint.astype("f4"), yh=yh.astype("f4"), st=s_, la=lat[K], mon=mon, be=be, SE=SE, lst=lst, hi=hi, mu=mu.astype("f4"), wt=f(WT).astype("f4"), served=served.astype("f4"))
