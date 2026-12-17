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

    def profiles(self, cases, seeds=None, clim=None, aoa="flag", turning=True, observe=None):
        """cases DataFrame (lat, lon, time_utc, elev [m MSL], optional station) -> (final, raw), each {v: (n, M, 44)} float64,
        heights above the site. seeds: per-case sampler seeds (default 0..n-1). clim: station banks (default self.clim(cases)).
        aoa (CON-02/03, 0ou): the base bundle's area-of-applicability check per case, kept in self.aoa = [{aoa, aoa_r}];
        "flag" (default; numbers unchanged) warns when a case is "outside", "raise" refuses it (ValueError).
        turning (V3-10 / RA28, 0oz; default on since 0p9, False = the old numbers): rotate member wind departures below 1.5 km so single members turn with height like
        balloons (NH member turning +6.8 -> +17.3 deg vs +22.4 balloons on DEV 2022-23, CRPS neutral); raw is not touched.
        observe (V3-14, 0p1, opt-in): {u, v, T} pad readings at 10 m per case -> members updated by observe_pad() (applied before
        turning); None (default) leaves the numbers unchanged."""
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
        if observe is not None:
            out = observe_pad(out, observe, self.cfg.get("heights_m", HEIGHTS), seeds)
        if turning:
            out = ra28(out, c.lat.to_numpy(float), self.cfg.get("heights_m", HEIGHTS))
        return out, raw
