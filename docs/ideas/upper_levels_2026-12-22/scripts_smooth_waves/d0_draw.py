"""Random draw for the bold generator, made before looking for a link. Seed = 20261223, one draw, not repeated."""
import random
T = "gravity-wave breaking|optimal transport of layers|time reversal|musical synthesis|knots and braids|river meanders|critical levels|moire patterns|sediment layers|card shuffling|ocean internal-wave fine structure (Garrett-Munk)|shot noise / Poisson pulses|random matrix eigenvectors|stretching a rubber sheet (monotone maps)|self-organised criticality|hash textures from computer graphics|wavelet cascades|heartbeat variability".split("|")
C = ["at most 3 fitted numbers", "no Gaussian numbers", "impossible profiles must be impossible by construction", "height is not the coordinate", "must use the column's own 18-34 km state", "fit with no rocket at all", "one random number per column"]
r = random.Random(20261223)
for i, t in enumerate(r.sample(T, 8)): print(i + 1, t, "| constraint:", r.choice(C))
