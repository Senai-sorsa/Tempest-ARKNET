"""Gust module (PHASED_PLAN 3.1): the peak gust to expect at 10 m given the model's wind, as a distribution.

G = max(reported gust, sustained wind) follows a Gumbel distribution whose location mu is linear in the inputs and
whose scale beta = exp(linear), fitted by maximum likelihood on airport reports. (A first version modelled "is a gust
reported" and the excess over the wind separately; it forced gusts to be at least the model wind, which is false when
the model wind runs above the airport's, and its 99 % range held only 59 % of the truth. Dropped; see PLAN.)
Two variants: "wind" (the model's 10 m wind + season + hour + station flag; works for any future date, where the
generator's own 10 m wind sample is the input) and "wind+fg" (adds ERA5's own gust field fg10, past dates only).
All speeds in m/s.
"""
from datetime import timezone

import numpy as np
from scipy.optimize import minimize

KT = 0.514444  # m/s per knot
EULER = 0.5772156649


SITES = {"MAF": (31.9425, -102.2019), "TCS": (33.2369, -107.2672)}   # the two ASOS stations the model was fitted on; flag 0 = Midland, 1 = Truth or Consequences


def station_flag(lat, lon):
    """Station flag of the ASOS site nearer to (lat, lon): 1 for Truth or Consequences (the Spaceport America side of the box), 0 for Midland."""
    d = {k: (lat - a) ** 2 + (lon - b) ** 2 for k, (a, b) in SITES.items()}
    return 1.0 if d["TCS"] < d["MAF"] else 0.0


def utc_hour(t):
    """Hour of day in UTC (with minutes) of a timestamp: the gust model was fitted with the UTC hour of the report, not the local solar hour."""
    if getattr(t, "tzinfo", None) is not None:                         # audit AUD-052: an aware local time gave the local hour
        t = t.astimezone(timezone.utc)
    return t.hour + t.minute / 60.0


def design(ws, doy, hour, fg=None, station=None, stab=None):
    """Input matrix: 1, ws, ws^2, season and hour harmonics (hour = UTC hour), optional station flag and ERA5 gust (fg, fg - ws)."""
    ws, doy, hour = np.broadcast_arrays(np.atleast_1d(np.asarray(ws, float)), np.asarray(doy, float), np.asarray(hour, float))   # audit AUD-056: scalar doy / hour; S2-10: scalar ws
    a, h = 2 * np.pi * doy / 365.25, 2 * np.pi * hour / 24.0
    cols = [np.ones_like(ws), ws, ws ** 2 / 10.0, np.sin(a), np.cos(a), np.sin(h), np.cos(h)]
    if station is not None:
        cols.append(np.broadcast_to(np.asarray(station, float), ws.shape))
    if fg is not None:
        fg = np.asarray(fg, float)
        cols += [fg, fg - ws]
    if stab is not None:                                  # F-26: stab (n, 2) = wind speed at 500 m (m/s) and lapse t2m - T(500 m) (K); default off
        stab = np.asarray(stab, float)
        cols += [stab[:, 0], stab[:, 1] / 5.0]
    return np.stack(cols, 1)


def _nll(p, X, g, l2):
    k = X.shape[1]
    theta, phi = p[:k], p[k:]
    mu, beta = X @ theta, np.exp(np.clip(X @ phi, -5, 5))
    z = (g - mu) / beta
    # audit S1-012: exp(-z) overflowed to inf in the optimiser's far steps
    return np.sum(np.log(beta) + z + np.exp(np.minimum(-z, 700.0))) + l2 * (np.sum(theta[1:] ** 2) + np.sum(phi[1:] ** 2))


def fit(X, g, l2=1.0):
    """X (n, k), observed peak gust g (n,) -> dict(theta, phi) (location and log-scale coefficients)."""
    k = X.shape[1]
    sd = max(g.std() * np.sqrt(6) / np.pi, 1e-3)                       # audit AUD-055: constant g gave log(0)
    p0 = np.zeros(2 * k)
    p0[0], p0[k] = g.mean() - EULER * sd, np.log(sd)
    r = minimize(_nll, p0, args=(X, g, l2), method="L-BFGS-B")
    return dict(theta=r.x[:k], phi=r.x[k:])


def params(model, X):
    """-> mu, beta for each row of X."""
    return X @ model["theta"], np.exp(np.clip(X @ model["phi"], -5, 5))


def sample(model, X, m, rng):
    """X (n, k) -> (n, m) gust samples (never negative)."""
    mu, beta = params(model, X)
    u = np.clip(rng.random((len(X), m)), 1e-12, 1 - 1e-12)
    return np.maximum(mu[:, None] - beta[:, None] * np.log(-np.log(u)), 0.0)
