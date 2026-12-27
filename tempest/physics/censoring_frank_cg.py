"""B3-01: marginal distribution of a value when balloon burst censors it dependently (Frank copula-graphic estimator), float64 in log space.

Cold or windy stratospheres burst balloons early, so the balloons that reach a level are a biased sample. Only t = min(x, c) and which of the two
came first are seen. A Frank copula with Kendall tau <= 0 (the empirical sign) between x and c then fixes the margin of x (Zheng and Klein 1995;
Rivest and Wells 2001). Upper quantiles (q > Q_SWITCH) of the 20-35 km tail come from GNSS-RO, which burst does not censor.

theta in [THETA_LO, 0]; with a = -theta > 0:
    phi(s)     = -[a s + log1p(-exp(-a s)) - (a + log1p(-exp(-a)))]
    phi^-1(y)  = clip(softplus(-y + a + log1p(-exp(-a))) / a, 0, 1)
theta = 0 is independence, phi = -log s.
"""
import numpy as np
from scipy.optimize import brentq
from scipy.stats import kendalltau

TAU_LO, TAU_HI, THETA_LO = -0.90, 0.0, -38.281218
Q_SWITCH, Z_TAIL_M, N_POOL, DELTAS = 0.65, (20000.0, 35000.0), 100, (-0.15, 0.0, 0.15)
A_MIN = 1e-6                     # below this a the independence form is used
_X, _W = np.polynomial.legendre.leggauss(200)
_U, _WU = (_X + 1) / 2, _W / 2


def _log1mexp(x):
    """log(1 - exp(-x)), x >= 0, without loss at either end."""
    x = np.asarray(x, np.float64)
    with np.errstate(divide="ignore"):
        return np.where(x > np.log(2), np.log1p(-np.exp(-np.maximum(x, np.log(2)))), np.log(-np.expm1(-np.minimum(x, np.log(2)))))


def debye1(theta):
    """int_0^1 theta u / expm1(theta u) du."""
    t = float(theta) * _U
    if theta == 0:
        return 1.0
    return float(np.sum(_WU * t / np.expm1(t)))


def tau_of_theta(theta):
    if abs(theta) < 1e-3:
        return theta / 9.0       # first term of the series; the closed form loses its digits here
    return 1 + 4 / theta * (debye1(theta) - 1)


def theta_of_tau(tau):
    t = float(np.clip(tau, TAU_LO, TAU_HI))
    if t > -1e-3 / 9:
        return 9.0 * t
    return float(max(brentq(lambda th: tau_of_theta(th) - t, THETA_LO - 1e-3, -1e-3, xtol=1e-12, rtol=1e-14), THETA_LO))


def phi(s, theta):
    s, a = np.asarray(s, np.float64), -float(theta)
    if a < A_MIN:
        with np.errstate(divide="ignore"):
            return -np.log(s)
    return -((a * s + _log1mexp(a * s)) - (a + _log1mexp(a)))


def phi_inv(y, theta):
    y, a = np.asarray(y, np.float64), -float(theta)
    if a < A_MIN:
        return np.clip(np.exp(-y), 0, 1)
    return np.clip(np.logaddexp(0.0, -y + a + _log1mexp(a)) / a, 0, 1)


def cg_survival(t, event, theta):
    """Copula-graphic survival of the value. t = min(x, c) (n,), event True where x was seen. -> (sorted unique event values, S after each)."""
    t, event = np.asarray(t, np.float64), np.asarray(event, bool)
    ok = np.isfinite(t)
    t, event = t[ok], event[ok]
    order = np.lexsort((~event, t))             # ties: events first
    t, event, n = t[order], event[order], len(t)
    if not event.any():
        raise ValueError("no uncensored value")
    pi = 1 - np.arange(n) / n                   # share still under observation just before each value
    after = np.append(pi[1:], 0.0)
    step = phi(after, theta) - phi(pi, theta)
    S = phi_inv(np.cumsum(np.where(event, step, 0.0)), theta)
    te, Se = t[event], S[event]
    last = np.append(te[1:] != te[:-1], True)
    return te[last], Se[last]


def cg_quantile(q, t, event, theta):
    """F_CG^-1(q); NaN where burst leaves the quantile undetermined."""
    x, S = cg_survival(t, event, theta)
    i = np.searchsorted(1 - S, np.asarray(q, float) - 1e-12)
    return np.where(i < len(x), x[np.minimum(i, len(x) - 1)], np.nan)


def tail_quantile(q, z_m, t, event, theta, ro):
    """20-35 km: F_CG^-1(q) for q <= 0.65, F_GNSS-RO^-1(q) for q > 0.65. Raises outside the layer, and when an upper q has no occultations."""
    if not Z_TAIL_M[0] <= z_m <= Z_TAIL_M[1]:
        raise ValueError(f"tail routing is for {Z_TAIL_M} m, not {z_m}")
    q = np.atleast_1d(np.asarray(q, float))
    hi, out = q > Q_SWITCH, np.empty(len(q))
    if (~hi).any():
        out[~hi] = cg_quantile(q[~hi], t, event, theta)
    if hi.any():
        ro = np.asarray(ro if ro is not None else [], float)
        ro = ro[np.isfinite(ro)]
        if not len(ro):
            raise ValueError("q > 0.65 needs GNSS-RO values")
        out[hi] = np.quantile(ro, q[hi])
    return out


def empirical_tau(x, c):
    """Kendall tau of paired values, clipped to [-0.90, 0]."""
    x, c = np.asarray(x, float), np.asarray(c, float)
    ok = np.isfinite(x) & np.isfinite(c)
    r = kendalltau(x[ok], c[ok])[0] if ok.sum() > 2 else 0.0
    return float(np.clip(np.nan_to_num(r), TAU_LO, TAU_HI))


def pooled_tau(x, c, station, lat, season, key, n_min=N_POOL, delta=0.0):
    """tau for key = (station, lat, season): the station's own pairs, else its 30 deg latitude band x season, else all places x season, else all
    pairs; the first pool with n_min pairs. delta is added before the clip (sweep DELTAS). -> (tau, pool name, pairs)."""
    x, c, station, season = np.asarray(x, float), np.asarray(c, float), np.asarray(station), np.asarray(season)
    ok = np.isfinite(x) & np.isfinite(c)
    band = lambda la: np.floor(np.clip(np.asarray(la, float), -90, 89.999) / 30)
    s = season == key[2]
    for name, m in (("station", station == key[0]), ("lat_band x season", (band(lat) == band(key[1])) & s), ("global x season", s),
                    ("global", np.ones(len(x), bool))):
        m = m & ok
        if m.sum() >= n_min or name == "global":
            return float(np.clip(empirical_tau(x[m], c[m]) + delta, TAU_LO, TAU_HI)), name, int(m.sum())
