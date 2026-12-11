"""Stratosphere extension: u, v, T from 19 to 34 km above ground, drawn for each sampled atmosphere from its own 16-18 km state.

Trained on IGRA radiosondes (scripts/global/strat_ext.py; rows from scripts/global/strat_rows.py). For each run the model gives a
Gaussian per (variable, height) for the change from that run's 18 km value, given place, season, solar hour, the run's u, v, T at
16, 17 and 18 km and the QBO (30 and 50 hPa); a Gaussian copula (correlation of the standardised errors) keeps each extended
profile coherent in height and across variables. numpy only (no torch at run time).

    ext = StratExt()                                   # models/global/strat_v1
    out = ext.sample(lat, lon, when_utc, elev_m, top, qbo, seed=0)
    # top: {"u","v","T": (n, 3) at 16, 17, 18 km above ground}; qbo: (n, 2) qbo30, qbo50 (m/s) -> {"u","v","T": (n, len(EXT_M))}
"""
import json
import os

import numpy as np
import pandas as pd

EXT_M = np.array([*range(19_000, 30_001, 1000), 32_000, 34_000], float)  # heights above ground
TOP_M = np.array([16_000.0, 17_000.0, 18_000.0])                         # conditioning heights (the base model's top)
VARS = ("u", "v", "T")
BUNDLE = "models/global/strat_v1"


def features(lat, lon, when_utc, elev_m, top, qbo):
    """(n, 21) inputs; lat, lon, elev scalars or (n,), when_utc a Timestamp or (n,) datetime64; top {var: (n, 3)}; qbo (n, 2)."""
    n = len(top["T"])
    lat, lon, elev = (np.broadcast_to(np.asarray(x, float), (n,)) for x in (lat, lon, elev_m))
    t = pd.DatetimeIndex(np.broadcast_to(np.asarray(when_utc, "datetime64[m]"), (n,)))
    la, lo = np.radians(lat), np.radians(lon)
    doy = 2 * np.pi * (t.dayofyear.to_numpy() - 1) / 365.25
    solar = 2 * np.pi * (((t.hour + t.minute / 60).to_numpy() + lon / 15) % 24) / 24
    return np.column_stack([np.sin(la), np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(doy), np.cos(doy),
                            np.sin(doy) * np.sin(la), np.cos(doy) * np.sin(la), np.sin(solar), np.cos(solar), elev / 1000,
                            top["u"], top["v"], top["T"], np.asarray(qbo, float).reshape(n, 2)]).astype(np.float32)


def silu(x):
    return x / (1 + np.exp(-x))


class StratExt:
    def __init__(self, bundle=BUNDLE):
        z = np.load(os.path.join(bundle, "strat_ext.npz"))
        self.W = [z[f"W{i}"] for i in range(int(z["depth"]) + 1)]
        self.b = [z[f"b{i}"] for i in range(int(z["depth"]) + 1)]
        self.xm, self.xs, self.rm, self.rs, self.L = z["xm"], z["xs"], z["rm"], z["rs"], z["chol"]
        self.manifest = json.load(open(os.path.join(bundle, "manifest.json")))
        self.gates = json.load(open(os.path.join(bundle, "gates.json")))

    def predict(self, X):
        """-> (mean, sd) of the change from 18 km, physical units, each (n, 3 * len(EXT_M)) in VARS-major order."""
        h = (X - self.xm) / self.xs
        for W, b in zip(self.W[:-1], self.b[:-1]):
            h = silu(h @ W + b)
        o = h @ self.W[-1] + self.b[-1]
        k = o.shape[1] // 2
        return o[:, :k] * self.rs + self.rm, np.exp(o[:, k:]) * self.rs

    def sample(self, lat, lon, when_utc, elev_m, top, qbo, seed=0):
        if not self.manifest.get("qbo", True):              # bundle trained without the QBO (validation ablation)
            qbo = np.zeros((len(top["T"]), 2))
        mu, sd = self.predict(features(lat, lon, when_utc, elev_m, top, qbo))
        z = np.random.default_rng(seed).standard_normal(mu.shape) @ self.L.T
        y = mu + sd * z
        ne = len(EXT_M)
        return {v: top[v][:, -1:] + y[:, i * ne:(i + 1) * ne] for i, v in enumerate(VARS)}
