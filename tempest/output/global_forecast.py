"""Global corrected forecast (handover 2026-12-01 global mode F, R5-R8): live deterministic IFS -> corrected whole profiles.

    gf = GlobalForecast("models/global/modeF_v1")
    x, info = gf.sample(lat, lon, "2026-12-03T18", n=200, seed=1)       # (n, 179): u, v, T, RH x 44 heights, t2m, sp, rh2m

1. Fetch Open-Meteo `ecmwf_ifs025` (the deterministic IFS, what training saw: M = 1) for the valid day, with the surface
   fields at the grid orography height (`elevation=`), cached per 6-hour cycle; a failed fetch falls back to the newest
   cached copy for the place, flagged with its age (the tempest_arknet.nearterm pattern).
2. Build the profile with the training-row conversion (modeF_global.levels_to_store -> global_store.profiles): the same
   13 levels, 100 m = 1.4 x 10 m, 2 m dew point rule, grid orography as the surface (R7). Open-Meteo serves RH (over water)
   where the archive has q (q_to_rh, over water): the same definition, a small skew is possible.
3. Lead = valid time - the model run start (Open-Meteo's ecmwf_ifs025 metadata), as in training.
4. Corrector (ONNX, no torch) -> Gaussian per column; whole profiles from a Gaussian copula (residual correlation per lead
   bin, train years), deterministic for a seed.
5. Surface: t2m and rh2m from the forecast shifted by the corrected change of the lowest height (tempest_weather.api rule),
   rh clipped to 0-100; sp from the forecast.
The bundle is refused when its gates.json status is "fail", unless override=True.
"""
import gzip
import json
import os
import tempfile
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from tempest.forecast import modeF_global as mf
from tempest.profiles.to_heights import HEIGHTS, PROFILE

NH = len(HEIGHTS)
D = mf.D
CACHE = Path(tempfile.gettempdir()) / "tempest_arknet_cache"
MIX_COUPLED = True   # D1 (0lm: shear CRPS 1.5-11.8 % better, marginals within 0.04 %; default since 2026-12-12, 0o9): one arm pick per member on a mix bundle; False = 0nx per-column picks
META_URL = "https://api.open-meteo.com/data/ecmwf_ifs025/static/meta.json"
SOURCE = "ECMWF IFS (deterministic, Open-Meteo ecmwf_ifs025) + Tempest global mode F corrector"
RUN_START_FIX = False   # V3 fc.09 (opt-in): the 06/18 UTC IFS runs reach only 144 h, so hours beyond that are taken as
                        # the 00/12 UTC run 6 h before (lead + 6 h); False = the announced last run for every hour (as before)
SHORT_RUN_MAX_H = 144
# V3 fc.01 (the default of sample_places, D-33): tie of the forecast error between two places d km apart, c exp(-(d/a)^p), as (c, a km, p) for lead days
# 1-3, 4-6, 7-10 (day 0 uses the first). Fitted by scripts/global/v3_fc01_places_judge.py fit on months 1, 4, 7, 10 of the years in the key.
PLACE_TIE = {
    "2016-2020": ((0.995, 426.0, 1.15), (0.991, 642.0, 1.44), (0.986, 838.0, 1.57)),
    "2016-2021": ((0.995, 426.0, 1.15), (0.99, 646.0, 1.44), (0.986, 842.0, 1.57)),
}


def run_start_used(start, valid, fix=None):
    """V3 fc.09: the start of the run whose data serve `valid`. With the fix on, a 06/18 UTC start and a lead beyond
    SHORT_RUN_MAX_H give the 00/12 UTC run 6 h before; otherwise `start` unchanged. fix None = RUN_START_FIX."""
    from datetime import timedelta
    if not (RUN_START_FIX if fix is None else fix):
        return start
    if start.hour % 12 == 6 and (valid - start).total_seconds() / 3600.0 > SHORT_RUN_MAX_H:
        return start - timedelta(hours=6)
    return start


def place_km(lat, lon):
    """Straight-line distances (km) between places, (P, P)."""
    a, b = np.radians(np.asarray(lat, float)), np.radians(np.asarray(lon, float))
    x = 6371.0 * np.stack([np.cos(a) * np.cos(b), np.cos(a) * np.sin(b), np.sin(a)], -1)
    return np.sqrt(((x[:, None] - x[None]) ** 2).sum(-1))


def place_tie(lat, lon, c, a_km, p):
    """V3 fc.01: tie matrix (P, P) of different places, c exp(-(d/a)^p) off the diagonal. Positive definite for c < 1 and p <= 2: straight-line
    distance and this shape give a valid covariance, and the rest 1 - c sits on the diagonal."""
    if not (0 <= c < 1 and a_km > 0 and 0 < p <= 2):
        raise ValueError(f"tie (c {c}, a {a_km} km, p {p}) needs 0 <= c < 1, a > 0, 0 < p <= 2")
    R = c * np.exp(-(place_km(lat, lon) / a_km) ** p)
    R[np.diag_indices(len(R))] = 1.0
    return R


# V3 fc.02 + fc.06 (opt-in, GlobalForecast.set_ties): the ties of u, v, T inside a column, from a table file written by
# scripts/global/v3_fc02_rough_judge.py fit (balloons minus forecast, fit years and fit stations inside the file). RH is never touched.
NT = 3 * NH                                     # the columns u, v, T
TROPICS = 23.5                                  # deg; zones of the tables: 0 tropics, 1 north, 2 south, 3 = 1 and 2 together with poleward v


def tie_zone(lat):
    return 0 if abs(lat) < TROPICS else 1 if lat > 0 else 2


def nearest_corr(c):
    """Symmetric (k, k) with a few bad ties -> a positive definite correlation matrix (small eigenvalues raised to 1e-4)."""
    w, q = np.linalg.eigh((c + c.T) / 2)
    c = (q * np.maximum(w, 1e-4)) @ q.T
    d = np.sqrt(np.diag(c))
    return c / d[:, None] / d


def size_normals(seed, shape):
    """The extra N(0, 1) numbers of the patches, on their own stream, so that the seed's other numbers stay the same."""
    return np.random.default_rng(None if seed is None else [*np.atleast_1d(seed).tolist(), 2]).standard_normal(shape)


def column_ties(table, served, group, lat, rough=None, mirror=False, noise_share=None):
    """V3 fc.02 / fc.06: correlation (NT, NT) of u, v, T for one place. served = the bundle's (D, D) for this lead bin, group = lead group 0-2.
    rough "A": balloon residuals of this lead group and zone. "B": forecast error with the served ties plus balloon noise with its own ties,
    noise_share (NT,) = noise sd / total sd. None: the served ties. mirror (fc.06): outside the tropics the ties of v come from both hemispheres
    pooled on poleward v and change sign in the south; for "A" the whole table is that pooled one."""
    z, iv = tie_zone(lat), slice(NH, 2 * NH)
    pole = np.ones(NT); pole[iv] = -1.0 if z == 2 else 1.0
    pooled = table["ties"][group, 3] * pole[:, None] * pole
    if rough == "A":
        return pooled if mirror and z else np.asarray(table["ties"][group, z], float)
    c = np.array(served[:NT, :NT], float)
    if mirror and z:
        own = c[iv, iv].copy()
        c[iv], c[:, iv] = pooled[iv], pooled[:, iv]
        c[iv, iv] = own                          # v with itself has no sign: as served
        c = nearest_corr(c)
    if rough == "B":
        w = np.clip(np.asarray(noise_share, float), 0, 1)
        a = np.sqrt(1 - w ** 2)
        c = c * a[:, None] * a + table["noise"] * w[:, None] * w
    return c



# V3 fc.04 (opt-in, GlobalForecast.set_tropical_t_shift): rolling 180-day tropical T bias correction
# (truth >= 5 days old at run start) plus a fixed balloon offset fitted on <= 2020. Tropics only (|lat| < 23.5),
# T only; every other zone and variable is bit-for-bit unchanged. Off by default.
FC04_WINDOW_DAYS = 180
FC04_LAG_DAYS = 5
FC04_MIN_SAMPLES = 5
FC04_MAX_TABLE_AGE_DAYS = 30


def tropical_t_shift(table, start_utc, lead_day, lat, max_table_age_days=FC04_MAX_TABLE_AGE_DAYS):
    """V3 fc.04: -> (NH,) K to subtract from T mean, or None outside the tropics (|lat| >= TROPICS).
    Uses only table rows with valid_h <= start_utc - 5 days (120 h) and > start_utc - 5 days - 180 days.
    Raises LookupError if the table is stale or has fewer than min_samples rows in the 180-day window."""
    if abs(float(lat)) >= TROPICS:
        return None
    lead_idx = int(np.clip(int(round(lead_day)) - 1, 0, table["err_t"].shape[1] - 1))
    start_h = int(np.datetime64(_utc(start_utc), "h").astype("int64"))
    cutoff_h = start_h - FC04_LAG_DAYS * 24
    lo_h = cutoff_h - FC04_WINDOW_DAYS * 24
    vh = np.asarray(table["valid_h"], np.int64)
    if vh.size == 0:
        raise LookupError("fc.04 tropical T error table is empty")
    elig = vh <= cutoff_h
    if not elig.any():
        raise LookupError(f"fc.04 tropical T error table has no rows at or before cutoff {cutoff_h} h")
    newest_elig_h = int(vh[elig].max())
    if cutoff_h - newest_elig_h > int(max_table_age_days) * 24:
        raise LookupError(
            f"fc.04 tropical T error table is too old: newest eligible row is {(cutoff_h - newest_elig_h) / 24.0:.1f} days "
            f"before the 5-day lag cutoff (limit {max_table_age_days} days)"
        )
    win = (vh <= cutoff_h) & (vh > lo_h)
    min_n = int(table.get("min_samples", FC04_MIN_SAMPLES))
    if int(win.sum()) < min_n:
        raise LookupError(f"fc.04 tropical T error table has only {int(win.sum())} rows in the 180-day window (need >= {min_n})")
    err_win = np.asarray(table["err_t"][win, lead_idx], np.float64)
    roll = np.nanmean(err_win, axis=0)
    if not np.isfinite(roll).all():
        raise LookupError("fc.04 rolling tropical T mean contains non-finite heights")
    offset = np.asarray(table["offset"][lead_idx], np.float64)
    return (roll + offset).astype(np.float64)

def _utc(t):
    if isinstance(t, str):
        t = datetime.fromisoformat(t)
    return t.astimezone(timezone.utc).replace(tzinfo=None) if t.tzinfo else t


def _slot(now):
    return f"{now:%Y%m%d}_{now.hour // 6 * 6:02d}z"


def _live_fetch(lat, lon, day, elevation):
    """Network: the Open-Meteo doc of that day plus the run start (unix s) from the model metadata."""
    from tempest_weather.sources import openmeteo
    doc = openmeteo.fetch(lat, lon, day, elevation=elevation, timeout=60)
    with urllib.request.urlopen(META_URL, timeout=30) as r:
        doc["tempest_run_start"] = int(json.loads(r.read().decode("utf-8"))["last_run_initialisation_time"])
    return doc


def _cached(lat, lon, day, elevation, now, fetch):
    """-> (doc, note): cached per 6-h cycle; a failed fetch uses the newest cached copy for this place and day."""
    CACHE.mkdir(parents=True, exist_ok=True)
    key = f"gfc_{lat:.3f}_{lon:.3f}_{day}"
    path = CACHE / f"{key}_{_slot(now)}.json.gz"
    if path.exists():
        with gzip.open(path, "rt", encoding="utf-8") as f:
            return json.load(f), None
    try:
        doc = fetch(lat, lon, day, elevation)
        if "hourly" not in doc:
            raise RuntimeError(f"no hourly block: {str(doc)[:200]}")
        fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=path.name + ".", suffix=".tmp")   # audit S1-14: a unique temp file, so two workers refreshing one cache cannot collide
        with open(fd, "wb") as raw, gzip.open(raw, "wt", encoding="utf-8") as f:
            json.dump(doc, f)
        Path(tmp).replace(path)
        return doc, None
    except Exception as e:  # noqa: BLE001  (network or bad response: the most recent forecast we have)
        old = sorted(CACHE.glob(f"{key}_*.json.gz"))
        if not old:
            raise RuntimeError(f"ecmwf_ifs025: fetch failed ({type(e).__name__}: {e}) and no earlier download is cached") from e
        with gzip.open(old[-1], "rt", encoding="utf-8") as f:
            return json.load(f), f"fetch-failed-using-cached-run-{old[-1].stem.split('_')[-2]}_{old[-1].stem.split('_')[-1].replace('.json', '')}"


def profile_from_doc(doc, i, lat, lon, oro, r_mixed=False):
    """Open-Meteo hourly doc, hour index i -> (fc (176,), t2m, sp, rh2m) through the training-row conversion (R7).
    r_mixed (bundle manifest rh = fix_rh): the IFS level RH is water/ice, as the fix_rh rows, so d2m goes liquid first."""
    from tempest.geo import global_store as gs
    from tempest_weather.forecast import fields_from_openmeteo
    f = fields_from_openmeteo(doc, i)
    col = lambda a: np.asarray(a, np.float32)[None, :, None]                     # (time 1, level, point 1)
    one = lambda a: np.asarray([[a]], np.float32)
    m = mf.levels_to_store(f["level_hpa"], col(f["u"]), col(f["v"]), col(f["t"]), col(f["r"]), col(f["z"]),
                           dict(u10=one(f["u10"]), v10=one(f["v10"]), t2m=one(f["t2m"]), sp=one(f["sp"])), np.array([oro], float),
                           r_mixed=r_mixed)
    p, rh2m = gs.profiles(m, dict(lat=np.array([lat]), lon=np.array([lon])), np.array([0]), slice(0, 1), oro_m=np.array([oro]))
    fc = np.concatenate([p[v][0, 0] for v in PROFILE]).astype(np.float32)
    return fc, float(f["t2m"]), float(f["sp"]), float(np.asarray(rh2m)[0, 0])


def gx1_weight(lead_h, a_day, b_day):
    """0ot GX1 (as data/kit/rebuild/stack_modef.ramp): cosine ramp 0 -> 1 from a_day to b_day of lead."""
    t = np.clip((np.asarray(lead_h, float) / 24.0 - a_day) / (b_day - a_day), 0, 1)
    return 0.5 - 0.5 * np.cos(np.pi * t)


def gx1_router(f, c, w):
    """0ot GX1 (as stack_modef.router): f, c (n, M, L) members and station balloon launches, w scalar or (n,) ->
    variance-preserving moment mix toward the launches; w = 0 where the launch mean is NaN."""
    import warnings
    with warnings.catch_warnings():   # an all-NaN launch column (no balloon at that height) -> mc NaN -> W 0 below
        warnings.simplefilter("ignore", RuntimeWarning)
        mf_, mc = f.mean(1, keepdims=True), np.nanmean(c, 1, keepdims=True)
    W = np.where(np.isfinite(mc), np.asarray(w, float).reshape(-1, 1, 1) if np.ndim(w) else w, 0.0)
    dc = np.nan_to_num(c - mc); mc = np.nan_to_num(mc)
    return (1 - W) * mf_ + W * mc + np.sqrt(1 - W) * (f - mf_) + np.sqrt(W) * dc


def apply_layers(m, sd, z, s150=None, t10e=None):
    """0ot (opt-in bundle tables): the 0if Mode F layers on the full mean m = fc + mu (+ rep_bias) and sd, (D,) each, then
    the draws m + sd z. s150 (NH,): u, v mean and sd x the <= 150 m speed ratio; t10e (c, d) (NH,): T mean + c, T sd x
    exp(d). Both None: exactly m + sd * z."""
    if s150 is None and t10e is None:
        return m + sd * z
    m, sd = m.copy(), sd.copy()
    cs = lambda v: slice(PROFILE.index(v) * NH, (PROFILE.index(v) + 1) * NH)
    if s150 is not None:
        for v in "uv":
            m[cs(v)] *= s150; sd[cs(v)] *= s150
    if t10e is not None:
        m[cs("T")] += t10e[0]; sd[cs("T")] *= np.exp(t10e[1])
    return m + sd * z


def station_clim(station, when, m, seed=1, root="."):
    """0ot GX1 source: the station's own 1991-2020 balloons (data/igra_heights/<station>.npz), same month, launch hour
    within 2 h, m launches drawn (with replacement when fewer), as scripts/global/earthgram_global.clim_bank ->
    {u|v|T: (m, NH)}, or None with < 10 such launches or no file."""
    import pandas as pd
    from tempest.ingest.igra_to_heights import load
    f = os.path.join(root, "data", "igra_heights", f"{station}.npz")
    if not os.path.exists(f):
        return None
    d = load(f)
    t = pd.DatetimeIndex(d["time"])
    tc = pd.Timestamp(_utc(when))
    dh = np.abs(((t.hour - tc.hour) + 12) % 24 - 12)
    idx = np.flatnonzero((t.year >= 1991) & (t.year <= 2020) & (t.month == tc.month) & (dh <= 2))
    if len(idx) < 10:
        return None
    pick = np.random.default_rng(seed).choice(idx, m, replace=len(idx) < m)
    return {v: np.asarray(d[v][pick, :NH], float) for v in ("u", "v", "T")}


def bundle_sha256(bundle):
    """V3-12: SHA-256 over the bundle's files (sorted relative names + bytes), so a served sample names the exact bundle."""
    import hashlib
    h = hashlib.sha256()
    for root, dirs, files in os.walk(bundle):
        dirs.sort()
        for f in sorted(files):
            p = os.path.join(root, f)
            h.update(os.path.relpath(p, bundle).replace(os.sep, "/").encode() + b"\0")
            with open(p, "rb") as fh:
                for chunk in iter(lambda: fh.read(1 << 20), b""):
                    h.update(chunk)
    return h.hexdigest()


class GlobalForecast:
    ties = None   # V3 fc.02 + fc.06, opt-in: set_ties()
    tropical_t = None   # V3 fc.04, opt-in: set_tropical_t_shift()

    def __init__(self, bundle="models/global/modeF_v1", override=False):
        import onnxruntime as ort
        j = lambda f: os.path.join(bundle, f)
        self.manifest = json.load(open(j("manifest.json")))
        self.sha256 = bundle_sha256(bundle)   # V3-12 (S3-13): content hash of the bundle files, reported in info
        self.gates = json.load(open(j("gates.json")))
        self.status = self.gates.get("status", "fail")
        if self.status == "fail" and not override:
            raise SystemExit(f"{bundle}: the fit gate failed; not a usable bundle (override=True to load it anyway)")
        with np.load(j("tables.npz")) as t:
            self.xm, self.xs, self.ys, self.C = t["xm"], t["xs"], t["ys"], t["C"]
            self.rep_sd = t["rep_sd"] if "rep_sd" in t.files else None   # RK2c, opt-in: balloon representativeness sd (D,)
            self.rep_bias = t["rep_bias"] if "rep_bias" in t.files else None   # CMP 2026-12-13, opt-in: balloon representativeness mean (D,)
            self.s150 = t["s150"] if "s150" in t.files else None   # 0ot, opt-in: u, v <= 150 m speed ratio (NH,)
            self.t10e = (t["t10e_c"], t["t10e_d"]) if "t10e_c" in t.files else None   # 0ot, opt-in: T mean shift, log sd factor (NH,)
        self.chol = np.linalg.cholesky(self.C.astype(np.float64))
        o = ort.SessionOptions()
        o.intra_op_num_threads = 2
        self.sess = ort.InferenceSession(j("corrector.onnx"), o, providers=["CPUExecutionProvider"])
        self.members = [ort.InferenceSession(j(f), o, providers=["CPUExecutionProvider"]) for f in self.manifest.get("members", [])]   # 0nw, opt-in
        self.mix = self.manifest.get("mix")   # 0nx, opt-in: D5 mixture of the nets + a clim-prior arm
        if self.mix:
            from tempest.geo import clim_global as cg
            self.q = ort.InferenceSession(j(self.mix["q"]), o, providers=["CPUExecutionProvider"])
            with np.load(j(self.mix["q_tables"])) as t:
                self.q_xm, self.q_xs, self.q_ys = t["xm"], t["xs"], t["ys"]
            self.clim = cg.load(j(self.mix["clim"]))
            self.mix_w = np.load(j(self.mix["weights"]))   # (K, D), or (L, K, D) per lead band with mix["lead_hi"] (0ny)
        self.lead_max_h = float(self.manifest["lead_h"][1])
        self.r_mixed = self.manifest.get("rh") == "fix_rh"   # freeze 2026-12-12: fix_rh bundles (modeF_v2); legacy bundles False as before
        self.served = self.gates.get("served_lead_h", [0, self.lead_max_h])
        self.gx1 = self.manifest.get("gx1")   # 0ot, opt-in: {"a_day", "b_day"} router to station launches (sample(clim=...))
        if self.mix and (self.s150 is not None or self.t10e is not None or self.gx1):
            raise SystemExit(f"{bundle}: the 0ot layers are not defined for mix bundles")

    def set_ties(self, table=None, rough=None, mirror=False, patches=False, day_from=0):
        """V3 fc.02 + fc.06 (opt-in): ties of u, v, T inside a column, see column_ties(); mean, spread and RH stay as served, bit for bit.
        table: npz of v3_fc02_rough_judge.py fit. rough: None, "A" or "B". mirror: fc.06. patches: the noise gets a random size per member that
        varies with height (rough and smooth layers, mean square 1, so every tie and spread stays the same). day_from: on from this
        lead day (rounded, as the lead groups), served bit for bit before it. All off = served, bit for bit."""
        if rough not in (None, "A", "B"):
            raise ValueError(f"rough {rough!r}: None, 'A' or 'B'")
        if not (rough or mirror or patches):
            self.ties = None
            return self
        if self.mix:
            raise SystemExit("set_ties is not defined for mix bundles")
        if rough == "B" and self.rep_sd is None:
            raise ValueError("rough 'B' needs a bundle with rep_sd (the balloon noise)")
        if isinstance(table, (str, os.PathLike)):
            with np.load(table) as t:
                table = {k: t[k] for k in t.files}
        if table is None or table["ties"].shape != (3, 4, NT, NT) or table["noise"].shape != (NT, NT) or table["size"].shape != (3, 4, NH, NH):
            raise ValueError("set_ties needs a table file of v3_fc02_rough_judge.py fit")
        if str(table["bundle_sha256"]) != self.sha256:
            raise ValueError("this table was fitted for another bundle (its residuals are in units of that bundle's spread)")
        self.ties = dict(table=table, rough=rough, mirror=bool(mirror), patches=bool(patches), day_from=int(day_from), chol={})
        self.ties["name"] = "+".join([f"fc02{rough}"] * bool(rough) + ["fc06-mirror"] * bool(mirror) + ["fc02-patches"] * bool(patches)) + f"-fit{table['years']}"
        return self

    def set_tropical_t_shift(self, table=None, day_from=4, max_table_age_days=FC04_MAX_TABLE_AGE_DAYS):
        """V3 fc.04 (opt-in): rolling 180-day tropical T shift (truth >= 5 days old at run start) + fixed balloon offset.
        Live use reads the running ERA5/ERA5T tropical error table (.npz written by scripts/global/v3_fc04_tropical_t_judge.py fit
        and refreshed operationally from ERA5T with >= 5-day lag). Refuses to run when table is missing, wrong bundle, or too old.
        Tropics only (|lat| < 23.5), T only, lead day >= day_from; None turns it off (bit-for-bit identical to served)."""
        if table is None:
            self.tropical_t = None
            return self
        if isinstance(table, (str, os.PathLike)):
            if not os.path.exists(table):
                raise FileNotFoundError(f"fc.04 tropical T table missing: {table}")
            with np.load(table, allow_pickle=False) as t:
                table = {k: t[k] for k in t.files}
        req = ("valid_h", "err_t", "offset", "bundle_sha256")
        if not isinstance(table, dict) or any(k not in table for k in req):
            raise ValueError(f"fc.04 table must contain {req}")
        if table["err_t"].ndim != 3 or table["err_t"].shape[2] != NH or table["offset"].shape != table["err_t"].shape[1:]:
            raise ValueError(f"fc.04 table shapes invalid: err_t {table['err_t'].shape}, offset {table['offset'].shape}")
        if str(table["bundle_sha256"]) != self.sha256:
            raise ValueError("fc.04 table was fitted for another bundle (bundle_sha256 mismatch)")
        self.tropical_t = dict(
            table=table,
            day_from=int(day_from),
            max_table_age_days=int(max_table_age_days),
            fit_years=str(table.get("fit_years", "unknown")),
        )
        return self

    def _column_noise(self, e, size, b, lat, sd):
        """(n, NT) noise of u, v, T with the ties of set_ties(); e (n, NT) and size (n, NH) independent N(0, 1), sd (D,) from correct()."""
        t, g, zone = self.ties, max(b - 1, 0), tie_zone(lat)
        L, Q = t["chol"].get((b, zone), (None, None))
        if L is None:
            share = self.rep_sd[:NT] / sd[:NT] if t["rough"] == "B" else None
            L = np.linalg.cholesky(column_ties(t["table"], self.C[b], g, lat, t["rough"], t["mirror"], share) + 1e-6 * np.eye(NT))
            U, _, V = np.linalg.svd(L.T @ self.chol[b][:NT, :NT])   # the rotation of e that brings the new normals closest to the served ones,
            Q = U @ V                                               # so that RH, which keeps its numbers, also keeps its tie with T and wind
            if share is None:                    # "B" depends on the case
                t["chol"][b, zone] = L, Q
        e = e @ Q.T
        if t["patches"]:                         # log-normal size with E size^2 = 1, the same for u and v; T stays Gaussian
            K = np.asarray(t["table"]["size"][g, 3 if t["mirror"] and zone else zone], float)
            s = np.exp(size @ np.linalg.cholesky(K + 1e-6 * np.eye(NH)).T - np.diag(K) - 1e-6)
            e[:, :NH] *= s; e[:, NH:2 * NH] *= s
        return e @ L.T

    def correct(self, fc, lat, lon, oro, valid, lead_h):
        """fc (D,) -> mu, sd (D,) of the residual (truth - forecast), the training input recipe."""
        r = dict(fc=fc[None], lat=np.array([lat]), lon=np.array([lon]), oro=np.array([oro]),
                 valid=np.array([np.datetime64(valid, "h")]), lead_h=np.array([lead_h]))
        X = mf.inputs(r)
        x = ((X - self.xm) / self.xs).astype(np.float32)
        o = self.sess.run(None, {"x": x})[0]
        sd = np.exp(np.clip(o[0, D:], -7, 5)) * self.ys
        mu = o[0, :D] * self.ys
        if self.members:   # 0nw seed ensemble (bundle opt-in): moment-matched Gaussian, as mf_seed_ens.py (0nt)
            os_ = [o] + [s.run(None, {"x": x})[0] for s in self.members]
            mus = np.stack([q[0, :D] * self.ys for q in os_])
            sds = np.stack([np.exp(np.clip(q[0, D:], -7, 5)) * self.ys for q in os_])
            mu, sd = mus.mean(0), np.sqrt((sds ** 2).mean(0) + mus.var(0))
        if self.rep_sd is not None:
            sd = np.sqrt(sd ** 2 + self.rep_sd ** 2)
        if self.rep_bias is not None:
            mu = mu + self.rep_bias
        return mu, sd

    def arms(self, fc, lat, lon, oro, valid, lead_h):
        """0nx (mix bundles): [(mu, sd) (D,)] per arm (corrector, members, clim arm q), each sd with rep_sd added, as correct()."""
        r = dict(fc=fc[None], lat=np.array([lat]), lon=np.array([lon]), oro=np.array([oro]),
                 valid=np.array([np.datetime64(valid, "h")]), lead_h=np.array([lead_h]))
        x = ((mf.inputs(r) - self.xm) / self.xs).astype(np.float32)
        xq = ((mf.inputs(r, clim=self.clim) - self.q_xm) / self.q_xs).astype(np.float32)
        out = []
        for s_, xx, ys in [(s_, x, self.ys) for s_ in [self.sess, *self.members]] + [(self.q, xq, self.q_ys)]:
            o = s_.run(None, {"x": xx})[0]
            sd = np.exp(np.clip(o[0, D:], -7, 5)) * ys
            m_ = o[0, :D] * ys if self.rep_bias is None else o[0, :D] * ys + self.rep_bias
            out.append((m_, sd if self.rep_sd is None else np.sqrt(sd ** 2 + self.rep_sd ** 2)))
        return out

    def sample(self, lat, lon, when, n=200, seed=0, now=None, fetch=None, clim=None, daci=None, eps=None):
        """clim (0ot, opt-in): {u|v|T: (n, NH)} station balloon launches (station_clim(..., m=n)) for a gx1 bundle; None, or
        a bundle without gx1, leaves the output as before.
        daci (V3-07, opt-in): a tempest.calibrate.daci.DelayedACI; u, v, T members are scaled about their mean by its scale
        for this lead bin and run start (outcomes known by then). info["daci_lead_bin"] is the bin to observe() under.
        eps (V3 fc.01, for sample_places): (n, D) independent N(0, 1) numbers to use instead of the seed's own; (n, D + NH) with the patches
        of set_ties() on."""
        from tempest.geo.statics import statics
        from tempest.forecast.modeF_global_eval import lead_bin_index
        t = _utc(when)
        now = _utc(now) if now else datetime.now(timezone.utc).replace(tzinfo=None)
        t_hr = t.replace(minute=0, second=0, microsecond=0) if t.minute < 30 else \
            (np.datetime64(t.replace(minute=0, second=0, microsecond=0), "h") + 1).astype(datetime)
        day = t_hr.strftime("%Y-%m-%d")
        oro = float(statics(np.array([lat]), np.array([lon]))["oro_m"][0])
        doc, note = _cached(float(lat), float(lon), day, oro, now, fetch or _live_fetch)
        flags = [note] if note else []
        times = list(doc["hourly"]["time"])
        key = t_hr.strftime("%Y-%m-%dT%H:00")
        if key not in times:
            raise LookupError(f"the forecast does not cover {key} UTC")
        start = datetime.fromtimestamp(int(doc["tempest_run_start"]), timezone.utc).replace(tzinfo=None)
        start = run_start_used(start, t_hr)   # fc.09, off by default: identity
        lead_h = (t_hr - start).total_seconds() / 3600.0
        if not self.served[0] <= lead_h <= self.served[1]:
            raise LookupError(f"lead {lead_h:.0f} h outside the served range {self.served} h (run {start:%Y-%m-%d %H}Z)")
        fc, t2m, sp, rh2m = profile_from_doc(doc, times.index(key), lat, lon, oro, self.r_mixed)
        if not np.isfinite(fc).all():
            raise ValueError(f"the forecast profile has missing values (usual cause: high ground, {oro:.0f} m here; the IFS "
                             "levels stop at 50 hPa, below the profile top 18 km above ground, so training had no rows "
                             "above ~3 km ground)")
        mu, sd = self.correct(fc, lat, lon, oro, np.datetime64(t_hr, "h"), lead_h)
        if self.tropical_t is not None and round(lead_h / 24) >= self.tropical_t["day_from"]:
            shift_t = tropical_t_shift(
                self.tropical_t["table"],
                start,
                round(lead_h / 24),
                lat,
                max_table_age_days=self.tropical_t["max_table_age_days"],
            )
            if shift_t is not None:
                iT0 = PROFILE.index("T") * NH
                mu = mu.copy()
                mu[iT0:iT0 + NH] = mu[iT0:iT0 + NH] - shift_t
                flags.append(f"modeF-fc04-tropical-t-fit{self.tropical_t['fit_years']}")
        rng = np.random.default_rng(seed)
        b = int(lead_bin_index(np.array([round(lead_h / 24)]))[0])
        e = rng.standard_normal((n, D)) if eps is None else eps[:, :D]
        z = e @ self.chol[b].T
        if self.ties and round(lead_h / 24) >= self.ties["day_from"]:   # fc.02 / fc.06: u, v, T only; RH keeps its served numbers
            size = eps[:, D:] if eps is not None else size_normals(seed, (n, NH)) if self.ties["patches"] else None
            z[:, :NT] = self._column_noise(e[:, :NT], size, b, lat, sd)
            flags.append("modeF-ties-" + self.ties["name"])
        if self.mix:   # 0nx: per-column arm choice (seeded), same copula normals
            w = self.mix_w if "lead_hi" not in self.mix else self.mix_w[int(np.searchsorted(self.mix["lead_hi"], lead_h))]   # served <= 240 <= last edge
            x = (fc + mf.mix_draw([(m_[None], s_[None]) for m_, s_ in self.arms(fc, lat, lon, oro, np.datetime64(t_hr, "h"), lead_h)], w, m=n, seed=(seed, 1),
                                  z=z[None], coupled=MIX_COUPLED)[0]).astype(np.float32)   # (seed, 1): arm picks on their own stream, not the z stream
            flags += ["modeF-mix-d5"] + (["modeF-mix-d1-coupled"] if MIX_COUPLED else [])
        else:
            x = apply_layers(fc + mu, sd, z, self.s150, self.t10e)
            if self.s150 is not None or self.t10e is not None:
                flags.append("modeF-layers-" + "+".join(k for k, t_ in (("s150", self.s150), ("t10e", self.t10e)) if t_ is not None))
            if self.gx1 and clim is not None:
                w = float(gx1_weight(lead_h, self.gx1["a_day"], self.gx1["b_day"]))
                for v in ("u", "v", "T"):
                    c_ = np.asarray(clim[v], float)
                    if c_.shape != (n, NH):
                        raise ValueError(f"clim[{v!r}] shape {c_.shape}, needs ({n}, {NH})")
                    sl = slice(PROFILE.index(v) * NH, (PROFILE.index(v) + 1) * NH)
                    if w > 0:   # w = 0 (leads <= a_day): the router is the identity up to rounding; skip it
                        x[:, sl] = gx1_router(x[None, :, sl], c_[None], w)[0]
                flags.append(f"modeF-gx1-station-clim-w{w:.2f}")
            elif self.gx1:
                flags.append("modeF-gx1-off-no-station-clim")
            x = x.astype(np.float32)
        if daci is not None:
            sc = {}
            for v in ("u", "v", "T"):
                sl = slice(PROFILE.index(v) * NH, (PROFILE.index(v) + 1) * NH)
                sc[v] = daci.scale(v, b, np.datetime64(start, "m"))
                if sc[v] != 1.0:
                    x[:, sl] = daci.apply(x[:, sl], sc[v]).astype(np.float32)
            flags.append("modeF-daci-" + "-".join(f"{v}{sc[v]:.3f}" for v in sc))
        rh = slice(PROFILE.index("RH") * NH, (PROFILE.index("RH") + 1) * NH)
        x[:, rh] = np.clip(x[:, rh], 0, 100)
        iT, iR = PROFILE.index("T") * NH, PROFILE.index("RH") * NH
        s_t2m = t2m + (x[:, iT] - fc[iT])
        s_rh = np.clip(rh2m + (x[:, iR] - fc[iR]), 0, 100)
        out = np.concatenate([x, s_t2m[:, None], np.full((n, 1), sp, np.float32), s_rh[:, None]], 1).astype(np.float32)
        if self.status != "pass":
            flags.append(f"gate-{self.status}")
        info = dict(mode="forecast", source=SOURCE, start_utc=f"{start:%Y-%m-%dT%H:%M}", lead_h=round(lead_h, 1),
                    valid_utc=key, model_version=self.manifest.get("version"), bundle_sha256=self.sha256, gate_status=self.status,
                    ground_m=round(oro, 1), n=n, quality=["deterministic-ifs-input", *flags])
        if daci is not None:
            info["daci_lead_bin"] = b
        return out, info

    def sample_places(self, lats, lons, when, n=200, seed=0, now=None, fetch=None, tie=None):
        """V3 fc.01 (default for several places, D-33): member k is one state of the air at all places -> (x (places, n, 179), [info per place]).
        Each place goes through sample() and keeps its own distribution; only the noise is shared, by distance and lead (place_tie, one tie for
        every column, so the ties inside a profile stay as served). The first place gives exactly sample(..., seed=seed); a repeated place gives equal
        draws. tie: three (c, a km, p) as in PLACE_TIE; None = its newest fit; False = separate noise at each place (first and repeated places as above)."""
        lats, lons = np.atleast_1d(np.asarray(lats, float)), np.atleast_1d(np.asarray(lons, float))
        if lats.ndim != 1 or lats.shape != lons.shape or not len(lats) or not (np.isfinite(lats) & np.isfinite(lons)).all():
            raise ValueError("lats and lons must be equally long lists of finite numbers")
        if self.mix:
            raise SystemExit("sample_places is not defined for mix bundles (their arm picks are not tied)")
        from tempest.forecast.modeF_global_eval import lead_bin_index
        separate = tie is False
        name = "none" if separate else "custom" if tie is not None else max(PLACE_TIE)
        tie = PLACE_TIE[name] if tie is None else tie
        now = _utc(now) if now else datetime.now(timezone.utc).replace(tzinfo=None)   # one clock for all places
        key = np.stack([lats, lons % 360], 1)
        _, first, back = np.unique(key, axis=0, return_index=True, return_inverse=True)
        order = np.argsort(first)                                                     # unique places in the order given
        first, back = first[order], np.argsort(order)[back.ravel()]
        e = np.random.default_rng(seed).standard_normal((len(first), n, D))           # block 0 = the numbers sample(seed) draws
        if self.ties and self.ties["patches"]:                                        # the patch sizes are tied between places like the noise
            e = np.concatenate([e, size_normals(seed, (len(first), n, NH))], -1)
        i0 = first[0]
        got = [self.sample(lats[i0], lons[i0], when, n=n, seed=seed, now=now, fetch=fetch, eps=e[0])]
        b = max(int(lead_bin_index(np.array([round(got[0][1]["lead_h"] / 24)]))[0]) - 1, 0)
        L = np.eye(len(first)) if separate else np.linalg.cholesky(place_tie(lats[first], lons[first], *tie[b]))
        for k, i in enumerate(first[1:], 1):
            got.append(self.sample(lats[i], lons[i], when, n=n, seed=seed, now=now, fetch=fetch, eps=np.tensordot(L[k, :k + 1], e[:k + 1], 1)))
        mixed_runs = len({g[1]["start_utc"] for g in got}) > 1                         # a cached older run at some place: the tie is then only roughly right
        infos = []
        for j in back:
            q = got[j][1]
            infos.append({**q, "place_tie": name if separate else f"{name}, lead group {b + 1}",
                          "quality": [*q["quality"], "modeF-places-separate" if separate else "modeF-places-tied", *(["modeF-places-different-runs"] if mixed_runs else [])]})
        return np.stack([got[j][0] for j in back]), infos
