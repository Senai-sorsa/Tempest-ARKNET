"""Random draw of topics and forced constraints, made before looking for links. Seed = 20261222 (date), one draw, not repeated."""
import random
T="optimal transport|moving frames (differential geometry)|vortex-following / PV / equivalent-latitude coordinates|isentropic height|stopping height as coordinate (stretch to stratopause)|shape and registration of curves|extreme value theory|copulas|vines|scoring rules|post-processing (EMOS)|quantile methods|conformal prediction|hierarchical Bayes|state mixtures|spatial point processes|topology|information geometry|stochastic orders|empirical likelihood".split("|")
C="no neural network|no input from below 18 km|predict from the top down|one observation only|output is a sound path, not a profile|use only ranks|no height coordinate|no day-of data, only place and date|must also work with MERRA-2 deleted|at most 5 fitted numbers".split("|")
r=random.Random(20261222); t=r.sample(T,14)
for i,x in enumerate(t,1): print(i,x,"| constraint:",r.choice(C))
