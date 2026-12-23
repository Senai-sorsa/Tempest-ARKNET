"""D1b (2026-12-10), opt-in: the final rebuild stack as a runtime (docs/results/FINAL_COMBINATION.md).
  1. GX22k generator (models/rebuild/*.pt) on bundle_v3's inputs + its 14 extra inputs, raw (no spread calibration, no clim blend);
  2. RV1 V3: u / v ensemble mean shrunk toward the station's balloon climatology mean, k per height (fit on B5 2021);
  3. CM1c: the last round((1 - w) M) members replaced by whole station balloon launches (1991-2020, same month, hour +-2 h).
Steps 2-3 need a station (an IGRA id with data/igra_heights/<id>.npz); without one (or with < 10 valid launches) they are
no-ops and the output is the generator alone. Default products are untouched: GlobalAtmosphere(bundle_v3) is not changed.
shortcut: the extra-input builders live in scripts/global (rebuild_bench.pt_raw + add_*_feature); move them into tempest/ at freeze.

    from tempest.output.stack_atmosphere import StackAtmosphere
    out, raw = StackAtmosphere().profiles(cases)   # cases: DataFrame lat, lon, time_utc, elev [, station]; {u|v|T: (n, M, 44)}"""
import hashlib, json, os, sys
import numpy as np, pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DEFAULT = os.path.join(ROOT, "models", "global", "bundle_v3_gx22le")   # freeze 2026-12-12 (D1, rows 0o6 / 0oh / 0on): GX22le; bundle_v3_gx22k stays loadable by path
VARS = ("u", "v", "T")
HEIGHTS = (10, 50, 100, 150, 200, 300, 500, 750, 1000, 1250, 1500, 2000, 2500, 3000, 3500, 4000, 4500, 5000, 5500, 6000, 6500,
           7000, 7500, 8000, 8500, 9000, 9500, 10000, 10500, 11000, 11500, 12000, 12500, 13000, 13500, 14000, 14500, 15000,
           15500, 16000, 16500, 17000, 17500, 18000)   # the 44 output heights (stack.json heights_m)


def shrink(X, cm, k):
    """RV1 V3 (as data/kit/rebuild/rv1_vshrink.shrink): X (n, M, L), cm (n, L), k (L,) -> mean moved (1 - k) toward cm."""
    return X - ((1 - np.asarray(k, float)) * (np.nanmean(X, 1) - cm))[:, None]


def mix(X, C, w, min_launches=10):
    """CM1c (as data/kit/rebuild/cm1c_profile.build, one w): X, C {v: (n, M, L)} -> whole clim launches in the last members."""
    M = X["u"].shape[1]; out = {v: X[v].copy() for v in VARS}
    ok = np.logical_and.reduce([np.isfinite(C[v]).any(2) for v in VARS])   # audit AUD-039: v was not checked
    order = np.argsort(~ok, 1, kind="stable"); nv = ok.sum(1)
    k = int(round((1 - w) * M))
    for v in VARS:
        for i in np.flatnonzero(nv >= min_launches) if k else []:
            kk = min(k, nv[i]); out[v][i, M - kk:] = C[v][i, order[i, :kk]]
    return out


def ra28(X, lat, heights, table=None):
    """V3-10 / RA28 (0oz, opt-in realism): rotate each member's u / v departure from the ensemble mean by theta(z, hemisphere)
    from ra28_theta.json (heights above the table: 0); the ensemble mean is kept, T untouched, abs(lat) <= 15 untouched.
    X {v: (n, M, L)}, lat (n,), heights (L,) m above the site."""
    t = table or json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "ra28_theta.json")))
    H = np.asarray(heights, float); out = {v: np.array(X[v], copy=True) for v in VARS}
    lat = np.asarray(lat, float)
    for hem, sel in (("nh", lat > 15), ("sh", lat < -15)):
        th = np.zeros(len(H))
        for h, a in zip(t["heights_m"], t[hem]):
            th[np.isclose(H, h)] = a
        idx = np.flatnonzero(sel)
        if not len(idx) or not th.any():
            continue
        j = np.flatnonzero(th)                             # heights with a 0 angle pass through exactly
        ix = np.ix_(idx, np.arange(out["u"].shape[1]), j)
        u, v = out["u"][ix], out["v"][ix]
        mu, mv = np.nanmean(u, 1, keepdims=True), np.nanmean(v, 1, keepdims=True)
        du, dv = u - mu, v - mv
        r = np.radians(th[j])[None, None]                 # clockwise (veer) rotation of the (u, v) departure
        out["u"][ix] = mu + du * np.cos(r) + dv * np.sin(r)
        out["v"][ix] = mv - du * np.sin(r) + dv * np.cos(r)
    return out


OBS_SD = (1.0, 1.0, 0.5)            # V3-14 (0p1): pad reading error sd, u / v m/s, T K (as fitted / judged)
OBS_BETA, OBS_Z = 0.5, (500.0, 1500.0)
OBS_LOC_Z = (10000.0, 14000.0)      # V3 0sa-b (blueprint P1-4): update weight 1 below 10 km, cosine to 0 at 14 km


def _height_taper(H, z):
    """(3 nh, 3) localisation on Sigma H' for observe_pad: 1 below z[0], cosine to 0 at z[1]; None when all H <= z[0]."""
    if z is None or not np.any(H > z[0]):
        return None
    t = np.where(H <= z[0], 1.0, np.where(H >= z[1], 0.0, 0.5 * (1 + np.cos(np.pi * (H - z[0]) / (z[1] - z[0])))))
    return np.tile(t, 3)[:, None] * np.ones((1, 3))


def observe_pad(X, readings, heights=HEIGHTS, seeds=None, loc_z=None):
    """V3-14 (0p1, opt-in): day-of-launch update of the members on the pad reading (u, v, T at the lowest level, 10 m):
    localised EnGMF (tempest.calibrate.engmf.hybrid_update, beta 0.5 fit on B5 2021) below 500 m, the Gaussian EnKF update
    (as Launch.observe) above 1.5 km, cosine blend between. readings {u, v, T}: (n,) arrays; a case with any NaN is left
    unchanged. DEV 2022-23 vs the EnKF: inversion-case T 0-1 km CRPS -5.5 % (CI -8.3 .. -3.2), no cell worse.
    loc_z (None = OBS_LOC_Z; False = no localisation, the 0p1 form): the 10 m reading's update fades out between 10 and
    14 km. V3 0sa-b: FIT 2021 picked it over Gaspari-Cohn half-widths 1.5-6 km (those hurt 1-5 km by 0.4-12 %); DEV
    2022-23 vs no localisation: v / T 5-12 km -0.08 / -0.16 %, T 12-18 km -1.11 % (CI < 0), no cell worse."""
    from tempest.calibrate.engmf import hybrid_update
    H = np.asarray(heights, float); nh = len(H)
    a = np.tile(np.where(H <= OBS_Z[0], 1.0, np.where(H >= OBS_Z[1], 0.0,
                                                       0.5 * (1 + np.cos(np.pi * (H - OBS_Z[0]) / (OBS_Z[1] - OBS_Z[0]))))), 3)
    obs_idx = [0, nh, 2 * nh]
    out = {v: np.array(X[v], dtype=float, copy=True) for v in X}
    n = out["u"].shape[0]
    seeds = np.arange(n) if seeds is None else np.asarray(seeds)
    lc = None if loc_z is False else _height_taper(H, OBS_LOC_Z if loc_z is None else loc_z)
    for i in range(n):
        y = np.array([float(np.asarray(readings[v], float)[i]) for v in VARS])
        if not np.isfinite(y).all():
            continue
        Z = hybrid_update(np.concatenate([out[v][i] for v in VARS], 1), obs_idx, y, OBS_SD, OBS_BETA,
                          np.random.default_rng([int(seeds[i]), 14]), a, loc=lc)
        for k, v in enumerate(VARS):
            out[v][i] = Z[:, k * nh:(k + 1) * nh]
    return out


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


class StackAtmosphere:
    def __init__(self, bundle=DEFAULT):
        self.cfg = cfg = json.load(open(os.path.join(bundle, "stack.json")))
        self.pt = os.path.join(ROOT, cfg["pt"])
        sha = hashlib.sha256(open(self.pt, "rb").read()).hexdigest()[:16]
        if sha != cfg["pt_sha256_16"]:
            raise SystemExit(f"{self.pt}: sha256 {sha} != {cfg['pt_sha256_16']} in {bundle}/stack.json")
        sys.path[:0] = [p for p in (os.path.join(ROOT, "scripts", "global"),) if p not in sys.path]
        from tempest.output.global_atmosphere import GlobalAtmosphere
        from tempest.scoring.score import physical_names
        self.ga = GlobalAtmosphere(os.path.join(ROOT, cfg["base_bundle"]))
        if cfg.get("ztrop"):   # opt-in (GX22le, 0oh): the generator's ztrop_clim table, as rebuild_bench --ztrop; absent = the base bundle's
            self.ga.ztab = dict(np.load(os.path.join(ROOT, cfg["ztrop"])))
        self.ga.cal = None                                                    # raw: no spread calibration ...
        self.ga.floor, self.ga.end = np.zeros_like(self.ga.floor), np.full_like(self.ga.end, 1e9)   # ... and blend weight 0
        H, names = np.asarray(cfg["heights_m"]), physical_names()
        self.col = {v: [names.index(f"{v}_{int(h)}") for h in H] for v in VARS}
        self.M, self.k, self.w = int(cfg["members"]), {v: np.asarray(cfg["k"][v]) for v in "uv"}, float(cfg["w"])

    def clim(self, cases, seed=1):
        """station balloon banks {v: (n, M, 44)} (NaN rows without a station), as earthgram_global.clim_bank."""
        import earthgram_global as EG
        assert EG.M == self.M
        c = cases.reset_index(drop=True)
        if "station" in c:   # groupby skips rows with no station: they stay NaN
            return EG.clim_bank(c, np.random.default_rng(seed))
        return {v: np.full((len(c), self.M, len(self.col["u"])), np.nan, np.float32) for v in VARS}

    def profiles(self, cases, seeds=None, clim=None, aoa="flag", turning=True, observe=None, observe_profile=None):
        """cases DataFrame (lat, lon, time_utc, elev [m MSL], optional station) -> (final, raw), each {v: (n, M, 44)} float64,
        heights above the site. seeds: per-case sampler seeds (default 0..n-1). clim: station banks (default self.clim(cases)).
        aoa (CON-02/03, 0ou): the base bundle's area-of-applicability check per case, kept in self.aoa = [{aoa, aoa_r}];
        "flag" (default; numbers unchanged) warns when a case is "outside", "raise" refuses it (ValueError).
        turning (V3-10 / RA28, 0oz; default on since 0p9, False = the old numbers): rotate member wind departures below 1.5 km so single members turn with height like
        balloons (NH member turning +6.8 -> +17.3 deg vs +22.4 balloons on DEV 2022-23, CRPS neutral); raw is not touched.
        observe (V3-14, 0p1, opt-in): {u, v, T} pad readings at 10 m per case -> members updated by observe_pad() (applied before
        turning); None (default) leaves the numbers unchanged.
        observe_profile (opt-in, unproven on this bundle): per case None, one sounding dict or a list of them -> update_on_soundings()
        (applied before observe, the newer reading); None (default) leaves the numbers unchanged."""
        if aoa not in ("flag", "raise"):
            raise ValueError('aoa must be "flag" or "raise"')
        import rebuild_bench as RB
        c = cases.reset_index(drop=True)
        seeds = np.arange(len(c)) if seeds is None else np.asarray(seeds)
        _, set_case = RB.pt_raw(self.ga, c, self.pt, False, bool(self.cfg["ix_fill0"]))
        X = {v: np.empty((len(c), self.M, len(self.col[v])), np.float32) for v in VARS}
        self.aoa = []
        for i, r in enumerate(c.itertuples()):
            set_case(i, r)
            x, inf = self.ga.sample(r.lat, r.lon, r.time_utc, int(self.cfg["n_draw"]), seed=int(seeds[i]), elevation=float(r.elev))
            self.aoa.append({"aoa": inf.get("aoa"), "aoa_r": inf.get("aoa_r")})
            if inf.get("aoa") == "outside":
                msg = f"case {i} ({r.lat}, {r.lon}, {r.time_utc}): outside the training inputs (AOA r {inf.get('aoa_r')})"
                if aoa == "raise":
                    raise ValueError(msg)
                import warnings
                warnings.warn(msg, RuntimeWarning, stacklevel=2)
            for v in VARS:
                X[v][i] = x[:self.M, self.col[v]]
        C = self.clim(c) if clim is None else clim
        raw = {v: X[v].astype(float) for v in VARS}
        Y = dict(raw)
        for v in "uv":
            Cv = np.asarray(C[v], float)
            with np.errstate(invalid="ignore"):
                cm = np.nanmean(Cv, 1)                                   # all-NaN (no station) -> NaN -> model mean: no shrink
            Y[v] = shrink(raw[v], np.where(np.isfinite(cm), cm, np.nanmean(raw[v], 1)), self.k[v])
        out = mix(Y, {v: np.asarray(C[v], float) for v in VARS}, self.w, int(self.cfg["min_launches"]))
        if observe_profile is not None:
            out = update_on_soundings(out, observe_profile, c, self.cfg.get("heights_m", HEIGHTS))
        if observe is not None:
            out = observe_pad(out, observe, self.cfg.get("heights_m", HEIGHTS), seeds)
        if turning:
            out = ra28(out, c.lat.to_numpy(float), self.cfg.get("heights_m", HEIGHTS))
        return out, raw
