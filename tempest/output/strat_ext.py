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


SD3_KM = (24_000.0, 32_000.0)                                            # dr.28: heights whose spread picks the matrix


def sd3_class(sd, edges):
    """(n, 3 * len(EXT_M)) spreads -> (n,) class 0, 1, 2 by the mean log spread over u, v, T at 24-32 km (dr.28)."""
    k = (EXT_M >= SD3_KM[0]) & (EXT_M <= SD3_KM[1])
    return np.digitize(np.log(sd.reshape(len(sd), len(VARS), len(EXT_M))[:, :, k]).mean((1, 2)), edges)


def silu(x):
    return x / (1 + np.exp(-x))


def links(lk, X, sd):
    """V3 s1.183 (opt-in): (n, 42, 42) correlation matrices = sum_k w_k C_k, w a softmax of a small net on the (n, 21) inputs and the
    log spreads of u, v, T at 21, 26 km and the top (strat_links.npz: fm, fs, W0, b0, W1, b1, C; upper_levels_2026-12-22/strat_links.py)."""
    ne = len(EXT_M)
    f = np.c_[X, np.log(sd.reshape(-1, len(VARS), ne)[:, :, [2, 7, ne - 1]]).reshape(len(sd), -1)]
    w = silu(((f - lk["fm"]) / lk["fs"]) @ lk["W0"].T + lk["b0"]) @ lk["W1"].T + lk["b1"]
    w = np.exp(w - w.max(1, keepdims=True))
    w /= w.sum(1, keepdims=True)
    return np.einsum("nk,kij->nij", w, lk["C"])


class StratExt:
    def __init__(self, bundle=BUNDLE, links=None, tails=None):
        z = np.load(os.path.join(bundle, "strat_ext.npz"))
        self.W = [z[f"W{i}"] for i in range(int(z["depth"]) + 1)]
        self.b = [z[f"b{i}"] for i in range(int(z["depth"]) + 1)]
        self.xm, self.xs, self.rm, self.rs, self.L = z["xm"], z["xs"], z["rm"], z["rs"], z["chol"]
        self.manifest = json.load(open(os.path.join(bundle, "manifest.json")))
        self.gates = json.load(open(os.path.join(bundle, "gates.json")))
        # V3 dr.28 (opt-in): three noise correlation matrices chosen by the run's own mean log spread at 24-32 km. Only a
        # bundle with the keys sd3_edges (2,) and sd3_chol (3, K, K) uses them; without them sample() draws as before.
        self.sd3 = (z["sd3_edges"], z["sd3_chol"]) if "sd3_chol" in z.files else None
        # V3 s1.183 (opt-in): links = path to strat_links.npz; then the one matrix (or the three of dr.28) gives way to links().
        self.links = dict(np.load(links)) if links is not None else None
        # V3 s1.185 (opt-in): tails = path to tails.npz; then each member's departure is scaled by heavy_tails.scale (own stream).
        if tails is not None:
            from tempest.output import heavy_tails
            self.tails = heavy_tails.load(tails)
        else:
            self.tails = None

    def predict(self, X):
        """-> (mean, sd) of the change from 18 km, physical units, each (n, 3 * len(EXT_M)) in VARS-major order."""
        h = (X - self.xm) / self.xs
        for W, b in zip(self.W[:-1], self.b[:-1]):
            h = silu(h @ W + b)
        o = h @ self.W[-1] + self.b[-1]
        k = o.shape[1] // 2
        return o[:, :k] * self.rs + self.rm, np.exp(o[:, k:]) * self.rs

    def sample(self, lat, lon, when_utc, elev_m, top, qbo, seed=0, e=None, z=None):
        """e (s1.184 opt-in): standard normal vectors (n, 3 * len(EXT_M)) used in place of the seed's draw (corridor noise).
        z (s1.211 opt-in): vectors already coupled over heights and variables (strat_columns), used as they are."""
        if not self.manifest.get("qbo", True):              # bundle trained without the QBO (validation ablation)
            qbo = np.zeros((len(top["T"]), 2))
        X = features(lat, lon, when_utc, elev_m, top, qbo)
        mu, sd = self.predict(X)
        e = np.random.default_rng(seed).standard_normal(mu.shape) if e is None else np.asarray(e, np.float64).reshape(mu.shape)
        ne = len(EXT_M)
        if z is not None:
            z = np.asarray(z, np.float64).reshape(mu.shape)
        elif self.links is not None:
            z = np.empty_like(mu)
            for i in range(0, len(mu), 4096):
                j = slice(i, i + 4096)
                z[j] = np.einsum("nij,nj->ni", np.linalg.cholesky(links(self.links, X[j], sd[j])), e[j])
        elif self.sd3 is None:
            z = e @ self.L.T
        else:
            g = sd3_class(sd, self.sd3[0])
            z = np.einsum("nk,njk->nj", e, self.sd3[1][g])
        if self.tails is not None:
            from tempest.output import heavy_tails
            z = heavy_tails.scale(self.tails, np.broadcast_to(np.asarray(lat, float), (len(mu),)), len(mu), seed) * z
        y = mu + sd * z
        return {v: top[v][:, -1:] + y[:, i * ne:(i + 1) * ne] for i, v in enumerate(VARS)}
