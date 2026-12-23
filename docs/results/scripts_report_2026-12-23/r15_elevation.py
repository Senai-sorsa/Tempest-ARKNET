"""One point, three pad heights: far above the ground the answer at one height above sea level must not depend on the pad.
Pad at the model ground, 400 m lower and 800 m higher. Ensemble means, same seed. Usage: python r15_elevation.py"""
import sys, os
import numpy as np, pandas as pd
sys.path[:0] = [os.getcwd()]
from tempest_arknet import api
Z = np.array([3000, 5000, 8000, 12000, 16000, 20000, 30000, 50000, 70000.]); print("m above sea level".ljust(34), " ".join(f"{z:7.0f}" for z in Z))
for la, lo, el, n0 in ((47., 11., 1200., "Alps"), (39., -115., 1900., "Nevada"), (-20., -67., 3700., "Altiplano")):
    for t in ("2022-01-15 12:00", "2022-07-15 12:00"):
        G = {}
        for d in (0, -400, 800):
            m = api.monte_carlo(api.LaunchSite("x", la, lo, el + d), pd.Timestamp(t).to_pydatetime(), "UTC", n=100, seed=5, top_m=80000, step_m=250).mean
            z = m["alt_m"].to_numpy(float); f = lambda c: np.interp(Z, z, m[c].to_numpy(float), left=np.nan); G[d] = [f("u"), f("v"), f("temp"), 100 * np.log(f("p")), 100 * np.log(f("rho"))]
        for d in (-400, 800):
            for i, k in enumerate(("u m/s", "v m/s", "T K", "p %", "rho %")): print(f"{n0} {t[5:7]} pad {d:+d} m: {k}".ljust(34), " ".join(f"{x:+7.2f}" for x in G[d][i] - G[0][i]), flush=True)
