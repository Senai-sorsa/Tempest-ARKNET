"""V3-07: tau-DACI, delayed adaptive conformal spread scale (Gibbs and Candes ACI; the outcome of a forecast is known
only at its valid time, a delay of one lead). Opt-in state object for GlobalForecast.sample(daci=...).

Per variable x lead bin one scale s = exp(GAMMA * sum(miss - ALPHA)) over the outcomes already known at the issue time
(valid <= issue). miss = share of heights outside the central 90 % member interval of the forecast as served.
DEV 2023 (scripts/global/v3_07_tau_daci.py): cov90 u / v / T 0.84-0.86 -> 0.87-0.88, CRPS -0.1 to -0.2 %.
"""
import numpy as np

ALPHA, GAMMA = 0.10, 0.05


def miss_share(members, obs):
    """members (M, L), obs (L,) -> share of finite heights outside the central 90 % member interval (nan if none)."""
    x, y = np.asarray(members, float), np.asarray(obs, float)
    lo, hi = np.nanpercentile(x, 5, 0), np.nanpercentile(x, 95, 0)
    ok = np.isfinite(y) & np.isfinite(lo)
    return float(np.mean((y[ok] < lo[ok]) | (y[ok] > hi[ok]))) if ok.any() else np.nan


class DelayedACI:
    def __init__(self, alpha=ALPHA, gamma=GAMMA):
        self.alpha, self.gamma = float(alpha), float(gamma)
        self.obs = {}    # (var, lead_bin) -> list of (valid datetime64[m], miss)

    def observe(self, var, lead_bin, valid, miss):
        """Record a verified forecast: its miss share and valid time (use miss_share on the served members)."""
        if np.isfinite(miss):
            self.obs.setdefault((var, int(lead_bin)), []).append((np.datetime64(valid, "m"), float(miss)))

    def scale(self, var, lead_bin, issue):
        """The scale for a forecast issued at `issue`: only outcomes with valid <= issue count."""
        t = np.datetime64(issue, "m")
        m = [x for v, x in self.obs.get((var, int(lead_bin)), []) if v <= t]
        return float(np.exp(self.gamma * np.sum(np.asarray(m) - self.alpha))) if m else 1.0

    @staticmethod
    def apply(members, s):
        """members (M, L) -> mean + s (members - mean)."""
        x = np.asarray(members)
        mu = x.mean(0, keepdims=True)
        return mu + s * (x - mu)
