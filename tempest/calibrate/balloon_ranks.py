"""R4-S1 (Fixing-realism.md, 2026-12-11), opt-in: balloon-rank reorder. Members keep every column's values exactly
(shuffle.apply), only which member gets which value changes, taken from the rank order of real IGRA soundings at the 44 model
heights (u, v, T, RH jointly, one real column per member). Nothing calls this by default.

Templates: soundings from the IGRA stations within max_km of the point (nearest first, up to n_stations), years < before_year,
same month +-1, launch hour within +-3 h of the valid hour. analog=True keeps the m soundings closest to the members' mean
profile (u, v, T, standardised by the pool sd); otherwise m at random. Pool < m: soundings are repeated (ECC-T style).
A column a template lacks (NaN) keeps the members' own order. Rows with no pool keep their own order (flag 0).
"""
import glob
import os

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
IGRA = os.path.join(ROOT, "data", "igra_heights")
VARS = ("u", "v", "T", "RH")
NH = 44


def _xyz(lat, lon):
    a, b = np.radians(lat), np.radians(lon)
    return np.stack([np.cos(a) * np.cos(b), np.cos(a) * np.sin(b), np.sin(a)], -1)


class Pool:
    def __init__(self, before_year, folder=IGRA):
        if before_year > 2022:
            raise ValueError("balloon templates are fit on years <= 2021 only")
        self.before_year, self.files = before_year, sorted(glob.glob(os.path.join(folder, "*.npz")))
        self._ll, self._cache = None, {}

    def _locs(self):
        if self._ll is None:
            ll = []
            for f in self.files:
                with np.load(f) as z:
                    ll.append((float(np.median(z["lat"])), float(np.median(z["lon"]))))
            self._ll = np.array(ll).reshape(-1, 2)
            if len(self._ll) and os.environ.get("TEMPEST_FINAL_GLOBAL") != "1":   # audit S2-01: never template on a locked holdout station
                from tempest.geo.holdout import locked_mask
                keep = ~locked_mask(self._ll[:, 0], self._ll[:, 1])
                self.files, self._ll = [f for f, k in zip(self.files, keep) if k], self._ll[keep]
        return self._ll

    def station(self, i):
        if i not in self._cache:
            from tempest.ingest.igra_to_heights import load
            d = load(self.files[i])
            t = np.asarray(d["time"], "datetime64[h]")
            k = t.astype("datetime64[Y]").astype(int) + 1970 < self.before_year
            prof = np.concatenate([np.asarray(d[v][k, :NH], np.float32) for v in VARS], 1)   # (S, 4 x 44)
            self._cache[i] = (t[k], prof)
        return self._cache[i]

    def near(self, lat, lon, max_km, n_stations):
        ll = self._locs()
        if not len(ll):                                                  # audit S2-01: an empty folder crashed on ll[:, 0]
            return []
        d = np.degrees(np.arccos(np.clip(_xyz(ll[:, 0], ll[:, 1]) @ _xyz(lat, lon), -1, 1))) * 111.2
        o = np.argsort(d)
        return [int(i) for i in o[:n_stations] if d[i] <= max_km]

    def candidates(self, lat, lon, valid, max_km=500.0, n_stations=3):
        """-> (K, 4 x 44) soundings near (lat, lon), month +-1 and hour +-3 h of valid (datetime64[h])."""
        v = np.datetime64(valid, "h")
        mon, hr = v.astype("datetime64[M]").astype(int) % 12, v.astype(np.int64) % 24
        out = []
        for i in self.near(lat, lon, max_km, n_stations):
            t, p = self.station(i)
            tm, th = t.astype("datetime64[M]").astype(int) % 12, t.astype(np.int64) % 24
            dm = np.minimum((tm - mon) % 12, (mon - tm) % 12)
            dh = np.minimum((th - hr) % 24, (hr - th) % 24)
            out.append(p[(dm <= 1) & (dh <= 3)])
        return np.concatenate(out) if out else np.zeros((0, len(VARS) * NH), np.float32)


def templates(pool, lat, lon, valid, mean, m, rng, analog=True, max_km=500.0, n_stations=3, min_pool=10):
    """-> template (n, m, 4 x 44) (NaN where missing) and flag (n,) 1 = balloon template, 0 = none (own order kept).
    mean (n, 4 x 44): the members' mean profile, for the analog pick (u, v, T only)."""
    n = len(lat)
    out = np.full((n, m, len(VARS) * NH), np.nan, np.float32)
    flag = np.zeros(n, np.int8)
    uvT = slice(0, 3 * NH)
    for r in range(n):
        c = pool.candidates(lat[r], lon[r], valid[r], max_km, n_stations)
        c = c[np.isfinite(c[:, uvT]).sum(1) >= 2 * NH]                     # at least two thirds of u, v, T present
        if len(c) < min_pool:
            continue
        if analog:
            sd = np.nanstd(c[:, uvT], 0)
            sd = np.where(np.isfinite(sd) & (sd > 0), sd, 1.0)
            d = np.nanmean(((c[:, uvT] - mean[r, uvT]) / sd) ** 2, 1)
            pick = np.argsort(d)[:m]
        else:
            pick = rng.choice(len(c), min(m, len(c)), replace=False)
        if len(pick) < m:
            pick = np.concatenate([pick, rng.choice(pick, m - len(pick))])
        out[r], flag[r] = fill(c[pick]), 1
    return out, flag


def fill(t):
    """(k, 4 x 44) soundings -> gaps filled by linear interpolation in height per variable (ends held flat), so a
    missing level does not fall back to the members' order between two template-ordered neighbours. A variable with
    fewer than 2 levels stays NaN (its whole column block then keeps the members' order, which is coherent)."""
    from tempest.profiles.to_heights import HEIGHTS
    h = np.asarray(HEIGHTS, float)[:NH]
    t = t.copy()
    for s in range(len(t)):
        for v in range(len(VARS)):
            y = t[s, v * NH:(v + 1) * NH]
            ok = np.isfinite(y)
            if ok.sum() >= 2 and not ok.all():
                t[s, v * NH:(v + 1) * NH] = np.interp(h, h[ok], y[ok])
            elif ok.sum() < 2:
                t[s, v * NH:(v + 1) * NH] = np.nan
    return t


def reorder(x, template, w=1.0):
    """x (n, m, D) members, template (n, m, D) with NaN where a template lacks a column -> reordered x. Each column's
    values are exactly x's (sorted); a column whose template has any NaN, or a row without a template, keeps x's order."""
    from tempest.calibrate import shuffle
    ok = np.isfinite(template).all(1, keepdims=True)                         # (n, 1, D)
    t = np.where(ok, template, x)                                            # fall back to the members' own order
    y = shuffle.apply(x, t, w)
    assert np.array_equal(np.sort(y, 1), np.sort(x, 1)), "reorder changed a marginal"
    return y


def smooth_template(x, heights, sigma_m):
    """x (n, m, 4 x 44) members -> each member's profile smoothed in height (Gaussian, sigma_m) per variable. Used as the
    rank template, it makes each member's rank vary smoothly with height (less inter-level rank noise), marginals exact."""
    h = np.asarray(heights, float)[:NH]
    K = np.exp(-0.5 * ((h[:, None] - h[None]) / sigma_m) ** 2)
    K /= K.sum(1, keepdims=True)
    nv = x.shape[2] // NH
    out = np.empty_like(x)
    for v in range(nv):
        out[:, :, v * NH:(v + 1) * NH] = x[:, :, v * NH:(v + 1) * NH] @ K.T
    return out


def _nscore(a):
    """(S, D) with NaN -> normal scores per column over its finite rows (NaN kept)."""
    from scipy.stats import norm
    out = np.full(a.shape, np.nan)
    for j in range(a.shape[1]):
        ok = np.isfinite(a[:, j])
        if ok.sum() > 2:
            r = np.argsort(np.argsort(a[ok, j]))
            out[ok, j] = norm.ppf((r + 0.5) / ok.sum())
    return out


def _corr(z, min_pairs=50):
    """Pairwise-complete correlation of (S, D) normal scores, clipped to the nearest PSD matrix with unit diagonal."""
    ok = np.isfinite(z).astype(float)
    z0 = np.nan_to_num(z)
    n = ok.T @ ok
    c = (z0.T @ z0) / np.maximum(n, 1)
    sd = np.sqrt(np.clip(np.diag(c), 1e-9, None))
    c = c / sd[:, None] / sd[None]
    c[n < min_pairs] = 0.0
    np.fill_diagonal(c, 1.0)
    return nearest_corr(c)


def nearest_corr(c):
    """Symmetric matrix -> PSD correlation matrix (eigenvalues clipped at 1e-4, unit diagonal)."""
    w, e = np.linalg.eigh((c + c.T) / 2)
    c = (e * np.clip(w, 1e-4, None)) @ e.T
    d = np.sqrt(np.diag(c))
    return c / d[:, None] / d[None]


def balloon_corr(pool, lat_lo, lat_hi, months=None, kind="clim", n_stations=40, seed=0, lag_h=24):
    """IGRA (years < pool.before_year) correlation in normal-score space between the 4 x 44 columns, for stations with
    lat_lo <= |lat| < lat_hi and (optionally) valid months in `months` (0-11). kind "clim": anomaly about the
    station x month x 00/12 UTC mean; "diff": change over lag_h hours at one station (closer to forecast-error scales)."""
    ll = pool._locs()
    idx = np.flatnonzero((np.abs(ll[:, 0]) >= lat_lo) & (np.abs(ll[:, 0]) < lat_hi))
    idx = np.random.default_rng(seed).permutation(idx)[:n_stations]
    rows = []
    for i in idx:
        t, p = pool.station(int(i))
        if len(t) < 50:
            continue
        mon = t.astype("datetime64[M]").astype(int) % 12
        hb = (t.astype(np.int64) % 24 >= 6) & (t.astype(np.int64) % 24 < 18)
        if kind == "clim":
            a = p.astype(float).copy()
            for mm in range(12):
                for hh in (False, True):
                    k = (mon == mm) & (hb == hh)
                    if k.sum() >= 5:
                        a[k] -= np.nanmean(p[k], 0)
                    else:
                        a[k] = np.nan
        elif kind == "diff":
            j = np.searchsorted(t, t + np.timedelta64(lag_h, "h"))
            j = np.minimum(j, len(t) - 1)
            good = t[j] == t + np.timedelta64(lag_h, "h")
            a = np.where(good[:, None], p[j].astype(float) - p, np.nan)
        else:
            raise ValueError(kind)
        if months is not None:
            a = a[np.isin(mon, list(months))]
        rows.append(a)
    if not rows:
        raise ValueError("no stations in band")
    a = np.concatenate(rows)
    a = a[np.isfinite(a).mean(1) > 0.5]
    return _corr(_nscore(a))


def _msqrt(c, inv=False):
    w, e = np.linalg.eigh(c)
    w = np.clip(w, 1e-4, None)
    return (e * (w ** (-0.5 if inv else 0.5))) @ e.T


def gauss_template(x, groups, cb_by_group, shrink=0.0):
    """R6-S2: x (n, m, D) members; groups (n,) keys into cb_by_group {key: C_b (D, D)} -> template (n, m, D) whose
    normal scores have the balloon correlation (C_b^1/2 C_m^-1/2 map; C_m pooled per group over cases). Use with
    reorder(x, template, 1.0): marginals stay exact. shrink blends the map toward identity (0 = full map)."""
    from scipy.stats import norm
    n, m, D = x.shape
    r = np.argsort(np.argsort(x, 1), 1)
    z = norm.ppf((r + 0.5) / m)                                              # (n, m, D) member normal scores
    out = np.full(x.shape, np.nan)
    for gk in np.unique(groups):
        k = groups == gk
        if gk not in cb_by_group:
            continue
        zz = z[k].reshape(-1, D)
        cm = _corr(zz, min_pairs=1)
        A = _msqrt(cb_by_group[gk]) @ _msqrt(cm, inv=True)
        A = (1 - shrink) * A + shrink * np.eye(D)
        out[k] = z[k] @ A.T
    return out
