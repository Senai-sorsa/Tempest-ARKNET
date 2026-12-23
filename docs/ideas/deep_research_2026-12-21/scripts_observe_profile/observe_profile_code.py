"""Source of the new block in observe_profile.patch (make_patch.py inserts the part below the cut line). Needs np, json, os, pd, VARS, HEIGHTS of stack_atmosphere.py."""
# --- cut ---
PROFILE_EDGES = (0.0, 1000.0, 5000.0, 12000.0, 18001.0)   # 4 layers x u, v, T = 12 cells
PROFILE_MAX_KM, PROFILE_MAX_H, PROFILE_OWN_KM = 1500.0, 72.0, 20.0
PROFILE_MAX_N, PROFILE_GAP_M = 8, 2500.0                    # soundings used per case; largest level gap that is interpolated
PROFILE_KEYS = {"heights_m", "u", "v", "T", "time_utc", "lat", "lon", "mean", "sd"}


def _km(a, b, c, d):
    a, b, c, d = map(np.radians, (a, b, c, d))
    return 6371.0 * np.arccos(np.clip(np.sin(a) * np.sin(c) + np.cos(a) * np.cos(c) * np.cos(b - d), -1, 1))


def _krige(ok, d_site, d_pair, age, D, tau, c0):
    """Simple kriging of standardised anomalies, one cell. ok, d_site, age (n, S), d_pair (n, S, S), age in hours before the case
    -> weights (n, S), variance (n,) (1 = nothing known). Correlation c0 exp(-km / D) exp(-h / tau)."""
    i = np.arange(ok.shape[1])
    C = c0 * np.exp(-d_pair / D - np.abs(age[:, :, None] - age[:, None]) / tau) * (ok[:, :, None] & ok[:, None])
    C[:, i, i] = 1.0
    s = c0 * np.exp(-d_site / D - age / tau) * ok
    w = np.linalg.solve(C, s[..., None])[..., 0]
    return w, 1 - (w * s).sum(1)


def _profile_gain(z, d_site, d_pair, age, coef, heights):
    """z (n, S, 3 nh) standardised anomalies (NaN = missing) -> predicted anomaly (n, 3 nh), sd factor (n, 3 nh)."""
    H = np.asarray(heights, float); nh = len(H)
    Z, V = np.zeros((len(z), 3 * nh)), np.ones((len(z), 3 * nh))
    for k in range(12):
        v, b = divmod(k, 4)
        ix = v * nh + np.flatnonzero((H >= PROFILE_EDGES[b]) & (H < PROFILE_EDGES[b + 1]))
        zk = z[:, :, ix]
        ok = np.isfinite(zk).mean(2) > 0.5                 # a sounding counts in a layer when it has over half of its levels
        w, var = _krige(ok, d_site, d_pair, age, *coef["corr"][k])
        Z[:, ix], V[:, ix] = np.einsum("ns,nsh->nh", w, np.nan_to_num(zk)), var[:, None]
    return Z @ coef["K"], np.sqrt(np.clip(1 - coef["g"] * (1 - V), 0.05, 1.0))


def _sounding_levels(s, H):
    """One sounding dict -> (u, v, T) on the heights H (3 nh,), linear in height, NaN outside its range and across gaps."""
    bad = set(s) - PROFILE_KEYS
    if bad:
        raise ValueError(f"observe_profile takes only {sorted(PROFILE_KEYS)}, not {sorted(bad)}: this module has no humidity, "
                         "pressure or density; rebuild those from the updated T")
    miss = {"heights_m", "u", "v", "T", "time_utc", "lat", "lon"} - set(s)
    if miss or ("mean" in s) != ("sd" in s):
        raise ValueError(f"observe_profile: missing {sorted(miss) or 'mean or sd (give both)'}")
    h = np.asarray(s["heights_m"], float); out = []
    if h.ndim != 1 or not np.isfinite(h).all() or (np.diff(h) <= 0).any():
        raise ValueError("observe_profile: heights_m (m above the ground of the sounding site) must be finite and increasing")
    for v, lo, hi in zip(VARS, (-150, -150, 150), (150, 150, 340)):
        x = np.asarray(s[v], float)
        if x.shape != h.shape or ((x < lo) | (x > hi)).any():
            raise ValueError(f"observe_profile: {v} needs one value per height, {lo} to {hi} (m/s, K), NaN = missing")
        k = np.isfinite(x); y = np.full(len(H), np.nan)
        if k.sum() > 1:
            a = h[k]; j = np.clip(np.searchsorted(a, H), 1, len(a) - 1)
            y = np.interp(H, a, x[k], left=np.nan, right=np.nan)
            y[(a[j] - a[j - 1] > PROFILE_GAP_M) & ~np.isin(H, a)] = np.nan
        out.append(y)
    return np.concatenate(out)


def update_on_soundings(X, soundings, cases, heights=HEIGHTS, coef=None):
    """Opt-in update of the members {u, v, T: (n, M, nh)} on earlier soundings, 0-18 km. soundings: per case None, a dict or a list of
    dicts {heights_m above its own ground, u, v [m/s], T [K], time_utc, lat, lon [, mean, sd]}; NaN levels allowed.
    mean / sd (3 nh, u then v then T on `heights`): what is normal at the sounding's place, season and hour, e.g. member mean and sd
    of profiles() run there. Within PROFILE_OWN_KM they may be left out (the case's own members are used); farther away they are required.
    x' = m + s (z K + r e): m, s, e = member mean, sd, standardised departure; z = kriged sounding anomaly; r <= 1.
    Older than PROFILE_MAX_H or farther than PROFILE_MAX_KM: ignored; a case without a usable sounding is returned unchanged.
    A sounding later than the case is refused. Coefficients: observe_profile.npz beside this file (fit on 2019-21 only)."""
    H = np.asarray(heights, float); nh = len(H); c = cases.reset_index(drop=True)
    if len(soundings) != len(c):
        raise ValueError(f"observe_profile: {len(soundings)} entries for {len(c)} cases")
    if coef is None:
        with np.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), "observe_profile.npz")) as f:
            coef = {k: f[k] for k in f.files}
    if not np.array_equal(H, coef["heights_m"]):
        raise ValueError("observe_profile: the coefficients belong to other heights")
    out = {v: np.array(X[v], copy=True) for v in X}
    for i, (r, S) in enumerate(zip(c.itertuples(), soundings)):
        S = [] if S is None else [S] if isinstance(S, dict) else list(S); use = []
        x = np.concatenate([out[v][i] for v in VARS], 1).astype(float); m, sd = np.nanmean(x, 0), np.nanstd(x, 0, ddof=1) + 1e-3
        for s in S:
            y = _sounding_levels(s, H)
            age = (pd.Timestamp(r.time_utc) - pd.Timestamp(s["time_utc"])).total_seconds() / 3600
            km = float(_km(r.lat, r.lon, float(s["lat"]), float(s["lon"])))
            if not (np.isfinite(age) and np.isfinite(km)):
                raise ValueError("observe_profile: time_utc, lat and lon must be valid")
            if age < 0:
                raise ValueError(f"observe_profile: sounding {s['time_utc']} is later than case {i} ({r.time_utc})")
            if age > PROFILE_MAX_H or km > PROFILE_MAX_KM:
                continue
            if "mean" not in s and km > PROFILE_OWN_KM:
                raise ValueError(f"observe_profile: a sounding {km:.0f} km away needs mean and sd for its own place")
            a, b = (np.asarray(s["mean"], float), np.asarray(s["sd"], float)) if "mean" in s else (m, sd)
            if a.shape != (3 * nh,) or b.shape != (3 * nh,) or (b <= 0).any():
                raise ValueError(f"observe_profile: mean and sd need {3 * nh} values, sd > 0")
            z = np.clip((y - a) / b, -6, 6)
            if np.isfinite(z).any():
                use.append((km / 1000 + age / 72, km, age, float(s["lat"]), float(s["lon"]), z))
        if not use:
            continue
        use = sorted(use, key=lambda q: q[0])[:PROFILE_MAX_N]
        km, age, la, lo = (np.array([q[k] for q in use]) for k in (1, 2, 3, 4))
        p, f = _profile_gain(np.stack([q[5] for q in use])[None], km[None], _km(la[:, None], lo[:, None], la[None], lo[None])[None],
                             age[None], coef, H)
        x = m + sd * p[0] + f[0] * (x - m)
        for k, v in enumerate(VARS):
            out[v][i] = x[:, k * nh:(k + 1) * nh]
    return out
