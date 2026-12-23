"""Random pairing of a wave-physics term with an unrelated field, made before looking for a link. Seed = 20261224, one draw, not repeated."""
import random
T = "source-level wind|critical level (wind equals phase speed)|wave action conservation|growth with falling density|saturation (N/m)|Doppler shift of the vertical wavelength|direction of the surviving waves|wind reversal height|static stability jump|breaking and overturning".split("|")
F = "queueing|percolation|multiplicative cascades|scattering in a random medium|traffic flow|credit risk (default probability)|river sediment load|neuron firing with a refractory time|epidemic thresholds|musical filters|insurance claims (frequency x severity)|forest fire spread".split("|")
r = random.Random(20261224)
for i, (a, b) in enumerate(zip(r.sample(T, 8), r.sample(F, 8))): print(i + 1, a, "x", b)
