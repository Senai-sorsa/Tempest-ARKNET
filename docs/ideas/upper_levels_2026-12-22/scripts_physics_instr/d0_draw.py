"""The random draw of topics and forced constraints (seed written before running)."""
import random
T = ["solar tides","ozone heating and radiative relaxation","residual circulation and downward control","QBO and semiannual oscillation","sudden warmings","surf zone","planetary wave refraction","thermal wind and hydrostatic consistency","turbulence and mixing","mesospheric inversion layers","long-term cooling","volcanic and solar forcing","instrument averaging kernels","falling spheres","meteor radar","infrasound","GNSS occultation","limb sounding","airglow"]
C = ["no neural network","no input from below 18 km","predict from the top down","one observation only","output is a sound path, not a profile","reverse an assumption: height is the coordinate","reverse: reanalysis is truth","reverse: one day at a time","reverse: Gaussian errors","reverse: bottom to top"]
r = random.Random(20261222)
for i, t in enumerate(r.sample(T, 14)): print(i + 1, t, "|", r.choice(C), "| partner:", r.choice([x for x in T if x != t]))
