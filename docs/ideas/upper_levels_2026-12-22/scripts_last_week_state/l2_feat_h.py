import numpy as np
A0 = lambda dt: (np.array([np.datetime64(f"{d//10000}-{d//100%100:02d}-{d%100:02d}") for d in dt]).astype(int))
def H(day):
    d = day.astype("M8[D]"); x = 2 * np.pi * (d - d.astype("M8[Y]").astype("M8[D]")).astype(int) / 365.25; return np.stack([np.ones(len(x)), np.cos(x), np.sin(x), np.cos(2 * x), np.sin(2 * x)], 1)
