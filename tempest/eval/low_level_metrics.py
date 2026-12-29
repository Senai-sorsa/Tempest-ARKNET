"""B5-02: low-level (2-200 m) diagnostics from any ensemble, for mr.18 / mr.44 / mr.45. numpy only; nothing here changes a forecast.

Inputs: members on LEVELS = [2, 10, 30, 100, 200] m above ground, arrays (cases, members, 5) u, v (m/s), T (K); observations (cases, 5), NaN = missing.

    diurnal_amplitude_ratio(pred, obs, hour, site)   peak-to-trough of the mean day, predicted over observed (1 = right)
    calm_calibration(pred10, obs10)                  share of U_10m < 1.5 m/s, predicted and observed, and the Brier score
    night_inversion(dT_pred, dT_obs, night)          T_30m - T_2m > 0: how often and how strong, at night
    most_sanity(U, T, ...)                           negative speeds, neutral U_2 / U_10, 90 % coverage of the lapse
    ekman_turning_error(u, v, uo, vo)                signed turning of the wind 10 -> 200 m (+ veers with height), predicted minus observed
    report(...)                                      all of them in one dict
    wind_below_10m(U10, T10, T2, h, z0)              surface-layer speed under 10 m (the opt-in --most-safe of the mr.18 judge)
"""
import numpy as np

from tempest.physics.constants import CP, G0

LEVELS = np.array([2.0, 10.0, 30.0, 100.0, 200.0])
I2, I10, I30, I100, I200 = range(5)
CALM = 1.5


def _mean_day(x, hour, site, nbin, min_n):
    """(site, bin) means of x (n,), NaN where a bin holds under min_n values."""
    _, s = np.unique(site, return_inverse=True)
    b = np.minimum((np.mod(hour, 24) / 24 * nbin).astype(int), nbin - 1)
    ok, shape = np.isfinite(x), (s.max() + 1, nbin)
    n, t = np.zeros(shape), np.zeros(shape)
    np.add.at(n, (s[ok], b[ok]), 1)
    np.add.at(t, (s[ok], b[ok]), x[ok])
    return np.where(n >= min_n, t / np.maximum(n, 1), np.nan)


def diurnal_amplitude_ratio(pred, obs, hour, site, nbin=8, min_n=5):
    """pred (n, m) member speeds or (n,) means, obs (n,) speeds, hour local solar hour (n,), site (n,). The same cases feed both days; sites with an
    empty bin are left out. ratio = sum of the predicted ranges / sum of the observed ranges. harmonic = the same with the 24 h harmonic, which sampling
    noise inflates less than the range. None without a complete site."""
    pred, obs = np.asarray(pred, float), np.asarray(obs, float)
    p = pred.mean(1) if pred.ndim == 2 else pred
    ok = np.isfinite(p) & np.isfinite(obs)
    if not ok.any():
        return None
    hour, site = np.asarray(hour, float)[ok], np.asarray(site)[ok]
    P, O = (_mean_day(a[ok], hour, site, nbin, min_n) for a in (p, obs))
    full = np.isfinite(P).all(1) & np.isfinite(O).all(1)
    if not full.any():
        return None
    P, O = P[full], O[full]
    wave = np.exp(-2j * np.pi * np.arange(nbin) / nbin)
    return dict(ratio=float(np.ptp(P, 1).sum() / np.ptp(O, 1).sum()), harmonic=float(np.abs(P @ wave).sum() / np.abs(O @ wave).sum()),
                sites=int(full.sum()), per_site=np.ptp(P, 1) / np.ptp(O, 1))


def calm_calibration(pred10, obs10, thr=CALM):
    """pred10 (n, m) member 10 m speeds, obs10 (n,). ratio = predicted over observed calm share (None without an observed calm)."""
    obs10 = np.asarray(obs10, float)
    ok = np.isfinite(obs10)
    p, o = (np.asarray(pred10, float)[ok] < thr).mean(1), (obs10[ok] < thr).astype(float)
    if not len(o):
        return None
    return dict(pred=float(p.mean()), obs=float(o.mean()), ratio=float(p.mean() / o.mean()) if o.any() else None, brier=float(np.mean((p - o) ** 2)),
                n=len(o))


def night_inversion(dT_pred, dT_obs, night):
    """dT = T_30m - T_2m: pred (n, m), obs (n,), night bool (n,). Rate and mean strength (K, over the inversions only)."""
    dT_obs = np.asarray(dT_obs, float)
    ok = np.asarray(night, bool) & np.isfinite(dT_obs)
    if not ok.any():
        return None
    p, o = np.asarray(dT_pred, float)[ok], dT_obs[ok]
    mean = lambda a: float(a[a > 0].mean()) if (a > 0).any() else 0.0
    return dict(rate_pred=float((p > 0).mean()), rate_obs=float((o > 0).mean()), strength_pred=mean(p), strength_obs=mean(o), n=int(ok.sum()))


def most_sanity(U, T=None, T_obs=None, neutral=None):
    """U (n, m, 5) speeds. neutral bool (n,): cases whose mean U_2 / U_10 is reported (a log law with z0 = 0.03 m gives 0.723).
    With T (n, m, 5) and T_obs (n, 5): share of observed 2-30 m lapses inside the members' 5-95 % range (0.90 = right)."""
    U = np.asarray(U, float)
    out = dict(negative=int((U < 0).sum()), nonfinite=int((~np.isfinite(U)).sum()))
    if neutral is not None and np.any(neutral):
        x = U[np.asarray(neutral, bool)]
        out["neutral_u2_u10"] = float(x[..., I2].mean() / x[..., I10].mean())
    if T is not None and T_obs is not None:
        p, o = (np.asarray(a, float)[..., I30] - np.asarray(a, float)[..., I2] for a in (T, T_obs))
        ok = np.isfinite(o)
        if ok.any():
            lo, hi = np.quantile(p[ok], [0.05, 0.95], axis=1)
            out["lapse_cov90"], out["lapse_n"] = float(((o[ok] >= lo) & (o[ok] <= hi)).mean()), int(ok.sum())
    return out


def turning(u, v, lo=I10, hi=I200):
    """Signed turning (deg, -180..180) of the wind from level lo to hi: + = veering (clockwise with height), - = backing."""
    u, v = np.asarray(u, float), np.asarray(v, float)
    a, b = np.arctan2(u[..., lo], v[..., lo]), np.arctan2(u[..., hi], v[..., hi])
    return np.degrees(np.angle(np.exp(1j * (b - a))))


def ekman_turning_error(u, v, u_obs, v_obs, lat=None, min_speed=2.0):
    """Members u, v (n, m, 5), obs (n, 5). Cases where the observed wind is under min_speed at 10 or 200 m are skipped (no direction).
    Turning of the members = circular mean. With lat the sign is flipped south of the equator, so + is the Ekman sense in both hemispheres."""
    tp = np.degrees(np.angle(np.exp(1j * np.radians(turning(u, v))).mean(1)))
    so = np.hypot(np.asarray(u_obs, float), np.asarray(v_obs, float))
    with np.errstate(invalid="ignore"):
        ok = (so[:, I10] >= min_speed) & (so[:, I200] >= min_speed)
    if not ok.any():
        return None
    to = turning(np.asarray(u_obs, float)[ok], np.asarray(v_obs, float)[ok])
    sg = np.where(np.asarray(lat, float)[ok] < 0, -1.0, 1.0) if lat is not None else 1.0
    tp = tp[ok]
    e = np.degrees(np.angle(np.exp(1j * np.radians(tp - to)))) * sg
    return dict(pred=float((tp * sg).mean()), obs=float((to * sg).mean()), bias=float(e.mean()), mae=float(np.abs(e).mean()), n=int(ok.sum()))


def report(u, v, T, u_obs, v_obs, T_obs, hour, site, night, lat=None, neutral=None):
    """Everything above; a part without data is None."""
    U, Uo = np.hypot(u, v), np.hypot(u_obs, v_obs)
    return dict(diurnal_10m=diurnal_amplitude_ratio(U[..., I10], Uo[:, I10], hour, site),
                diurnal_30m=diurnal_amplitude_ratio(U[..., I30], Uo[:, I30], hour, site),
                calm=calm_calibration(U[..., I10], Uo[:, I10]),
                inversion=night_inversion(T[..., I30] - T[..., I2], T_obs[:, I30] - T_obs[:, I2], night),
                most=most_sanity(U, T, T_obs, neutral), turning=ekman_turning_error(u, v, u_obs, v_obs, lat))


def wind_below_10m(U10, T10, T2, h, z0=0.03):
    """Speed at h <= 10 m from the 10 m speed (m/s) and the 2 and 10 m temperatures (K): the bulk Richardson number gives the Obukhov length, the
    closure of site_shift gives the shape, the 10 m speed is kept. Never negative."""
    from tempest.output.site_shift import most_safe_0_50m_closure
    U10, T10, T2 = (np.asarray(a, float) for a in (U10, T10, T2))
    ri = G0 / T2 * (T10 - T2 + G0 / CP * 8.0) * 8.0 / np.maximum(U10, 0.1) ** 2
    ln = np.log(10.0 / z0)
    zeta = np.where(ri > 0, ln * ri / (1 - 5 * np.minimum(ri, 0.19)), ln * ri)
    L = 10.0 / np.where(np.abs(zeta) < 1e-6, 1e-6, np.clip(zeta, -10, 10))
    a, b = (most_safe_0_50m_closure(x, z0, 1.0, L)[0] for x in (float(min(h, 10.0)), 10.0))
    return U10 * a / b


def yearly_mean_slope(pred, obs, site, min_n=20):
    """Site-level yearly mean regression slope (pred mean vs obs mean) for Track 1 Mundlak / censoring diagnostics."""
    pred, obs, site = np.asarray(pred, float), np.asarray(obs, float), np.asarray(site)
    p = pred.mean(1) if pred.ndim == 2 else pred
    ok = np.isfinite(p) & np.isfinite(obs)
    if not ok.any():
        return None
    p, o, s = p[ok], obs[ok], site[ok]
    pm, om = [], []
    for sid in np.unique(s):
        m = s == sid
        if m.sum() >= min_n:
            pm.append(float(p[m].mean()))
            om.append(float(o[m].mean()))
    if len(om) < 2 or np.var(om) < 1e-12:
        return None
    om_a, pm_a = np.asarray(om), np.asarray(pm)
    slope = float(np.cov(om_a, pm_a, ddof=0)[0, 1] / np.var(om_a))
    return dict(slope=slope, sites=len(om), pred_sd=float(pm_a.std()), obs_sd=float(om_a.std()))


def hour_anomaly_rmse(pred, obs, hour, site, nbin=8, min_n=5):
    """RMSE of per-site diurnal-cycle anomalies (mean removed per site) across solar-hour bins."""
    pred, obs = np.asarray(pred, float), np.asarray(obs, float)
    p = pred.mean(1) if pred.ndim == 2 else pred
    ok = np.isfinite(p) & np.isfinite(obs)
    if not ok.any():
        return None
    hour, site = np.asarray(hour, float)[ok], np.asarray(site)[ok]
    P, O = (_mean_day(a[ok], hour, site, nbin, min_n) for a in (p, obs))
    full = np.isfinite(P).all(1) & np.isfinite(O).all(1)
    if not full.any():
        return None
    Pa = P[full] - P[full].mean(1, keepdims=True)
    Oa = O[full] - O[full].mean(1, keepdims=True)
    return dict(rmse=float(np.sqrt(np.mean((Pa - Oa) ** 2))), sites=int(full.sum()))
