"""Global query runtime for the G5 version 3 bundle (models/global/bundle_v3): place + UTC time -> n physical atmospheres
(179 columns, tempest.scoring.score.physical_names) with the checks G4 / G5 found necessary.

    python -m tempest.output.global_atmosphere --bundle models/global/bundle_v3 --lat -75 --lon 0 --when "2027-01-15 12:00" --n 199

Steps (the chain the climatology blend was fitted on, tempest.scoring.score --blend-dump):
  1. inputs as tempest.generator.build_global builds a grid-point row: statics at the nearest 0.25 deg point (elev_site =
     elev_grid = its orography, as every training row), climate indices from the records through 2025-12 (2026 months
     are dropped: never read in the G stages) and from the ridge index forecast (one draw per sample) beyond;
  2. INT8 ONNX generator (rows interleaved over members), sp offset, physical units, spread calibration in blocks of m;
  3. AOA: DI / thr of the query against aoa_v3.npz (the pooled model's training inputs);
  4. climatology rank blend toward the 2 deg table, per band, w = floor inside the AOA rising to 1 at r = end (curve.npz).
Refuses a bundle whose export gates did not pass, or whose tables do not match the model's input columns.
Reads models/global (bundle), data/raw/era5_static (statics), data/raw/era5_global/points.npz (the table gridding) and
data/raw/indices.
Heights: without an elevation the 44 heights are above the grid orography at the nearest 0.25 deg point (info ground_m, the
model's ground). elevation= (m above MSL, opt-in) moves the finished samples to heights above that site by a deterministic
post-processing shift (tempest.output.site_shift; info site_shift names the method). The model itself never sees the site
elevation (it was trained with elev_site = elev_grid), and the draws are the same as without it.
"""
import argparse
import glob
import json
import os

import numpy as np
import pandas as pd

RH_SPREAD = 1.30   # 0oa (2026-12-12): default rh_spread, fit on b5 2019-21 (f* 1.30), DEV 2022-23 0-5 km RH CRPS -1.57 % [-1.90, -1.25]; 1.0 = old output
M_CAL = 199          # the spread calibration and the blend fit both use blocks of 199 samples per query
ELEV_RANGE = (-450.0, 9000.0)   # m above MSL accepted for elevation= (Dead Sea shore .. above Everest)
DZ_NOTE = 1000.0     # m: |site - grid| above this is an extrapolation of the shift; flagged in info, not refused
AUX_TAPER_M = 1000.0  # m: aux= pull fades linearly to 0 this far above / below the auxiliary profile's height range
AUX_RANGE = dict(u=(-150.0, 150.0), v=(-150.0, 150.0), T=(150.0, 350.0))   # aux= variables and their accepted values (m/s, K)
CHAIN_STEP_SEED = False   # audit S2-001, opt-in: chain step k >= 1 draws its fresh noise from default_rng([seed, k]), so equal seeds on consecutive calls do not repeat the previous draw; False = as before
CHAIN_CHI_TAU_H = None   # I6 v5, opt-in (with CHAIN_CHI): chi chain rho = exp(-|dt| / this) h; I6 v3-v5 chi decorrelates ~8 h (fewer big-change misses, twCRPS +0.3..2.5 % at 6 h); None = the eps rho, as before
CHAIN_CHI = False   # I6 (MASTER_PLAN §4.5), opt-in: chain= also carries chi by chi_step (Gaussian copula, same rho); False = chi shared, as before
CHAIN_MIX = None   # GX16, opt-in: (w, tau_h, ell_h) -> chain= eps follows w OU(tau) + (1 - w) Matern-3/2(ell) (Markov, 3 states per element; D29 fit ~ (0.4, 30, 31)); None = the OU below, as before
CHAIN_TAU_DIM = None   # V3-21b-d (0pg), opt-in: (tau_slow_h, tau_fast_h, fast_dims) -> chain= eps rho per code dimension; (200, 24, (0, 2, 3)) for u v T users (V3-21c validation: launch-window memory err 0.112 -> 0.044), but with RH scored no spec passes (V3-21d: best 100/57 drop 0.008 < 0.02; RH memory is short and overshoots), so it stays off; None = the scalar CHAIN_TAU_H, as before
NEAR_GROUND_CYCLE = None   # s1.217, opt-in: path of a near_ground_cycle table (scripts/global/v3_s1217_fit_cycle.py); wind speed below 1 km moved by solar hour x height x month group x belt; None = unchanged output
KEYED_STREAM = 1222  # mr.11 / s1.222: with keyed=True block b draws from default_rng([seed, KEYED_STREAM, b, k]), k = 0 drivers, 1 noise
BLEND_DAY_MEAN = None   # mr.07 (CP-BT-5), opt-in: the climatology blend below 3 km pulls toward the table's day mean plus this factor times the model's own hour-of-day departure (1.0 = all of it); None = the table's own hour, unchanged output
BLEND_DAY_TOPS = (1000.0, 3000.0)   # m: used in full below the first height, fading to the table's own hour at the second
CHAIN_TAU_H = 57.0   # h: chain= noise correlation rho = exp(-|dt| / tau); H9a fit on 400+400 IGRA pairs (6 h, 12 h lags, <= 2021)


def dim_rho(dt_h, dims, spec):
    """V3-21b: per-dimension chain correlation (dims,) for CHAIN_TAU_DIM = (tau_slow_h, tau_fast_h, fast_dims)."""
    ts, tf, fast = spec
    if ts <= 0 or tf <= 0 or any(not 0 <= int(i) < dims for i in fast):
        raise ValueError("CHAIN_TAU_DIM: taus must be > 0 and fast_dims inside the code")
    tau = np.full(dims, float(ts))
    tau[list(map(int, fast))] = float(tf)
    return np.exp(-abs(float(dt_h)) / tau).astype(np.float32)


def band_columns(labels):
    """curve.npz band labels (B,) -> (179,) index of each physical column's band; every column in exactly one band."""
    from tempest.scoring.score import band_masks
    masks = {f"{v}|{b}": s for v, b, s in band_masks()}
    if set(masks) != set(labels):
        raise ValueError(f"curve.npz bands {sorted(labels)} differ from score.band_masks {sorted(masks)}")
    M = np.stack([masks[l] for l in labels], 1)
    if not (M.sum(1) == 1).all():
        raise ValueError("a physical column falls in no band or in two")
    return M.argmax(1)


def aux_override(out, mean, aux):
    """F2 (Earth-GRAM AuxAtmosphere parity): out (n, 179) moved so its mean follows the auxiliary profile where it is given.
    aux {var: (heights_m, values)}, var in AUX_RANGE, heights increasing and on the output's height axis; mean (179,) is the mean
    the pull is measured from (the full 199-member blocks, so small n is not collapsed onto the profile). Inside the profile's
    height range every member moves by (aux - mean), so the spread is kept; the move fades to 0 over AUX_TAPER_M outside.
    shortcut: u, v, T only (an RH pull needs a bounded transform), add RH when a user supplies humidity profiles."""
    from tempest.output.site_shift import H, NH
    from tempest.profiles.to_heights import PROFILE
    out = out.astype(np.float64)
    for v, hv in aux.items():
        if v not in AUX_RANGE:
            raise ValueError(f"aux: variable {v!r} not one of {sorted(AUX_RANGE)}")
        h, x = (np.atleast_1d(np.asarray(a, np.float64)) for a in hv)
        lo, hi = AUX_RANGE[v]
        if h.shape != x.shape or not len(h) or not (np.isfinite(h).all() and np.isfinite(x).all())                 or (np.diff(h) <= 0).any() or ((x < lo) | (x > hi)).any() or h[0] < 0:
            raise ValueError(f"aux[{v!r}]: needs equal-length finite heights (>= 0 m, increasing) and values in [{lo:g}, {hi:g}]")
        w = np.clip(1 - np.maximum(h[0] - H, H - h[-1]) / AUX_TAPER_M, 0, 1)   # 1 inside, linear fade outside
        c = PROFILE.index(v) * NH
        out[:, c:c + NH] += w * (np.interp(H, h, x) - mean[c:c + NH])
    return out.astype(np.float32)

def chain_mix_step(chain, dt_h, fresh, rng, mix):
    """GX16: one chain step of eps with correlation w exp(-L / tau) + (1 - w) (1 + lam L) exp(-lam L), lam = sqrt(3) / ell.
    State chain["mix"] = (a OU part, x Matern-3/2 position, xd its velocity); on the first step it is split off chain["eps"]
    so that sqrt(w) a + sqrt(1 - w) x = eps exactly (a, x iid N(0, 1)). fresh = the N(0, 1) draw the OU chain would use."""
    w, tau, ell = (float(v) for v in mix)
    lam = np.sqrt(3.0) / ell
    if "mix" not in chain:
        e = np.asarray(chain["eps"], np.float64)
        z1, z2 = rng.standard_normal(e.shape), rng.standard_normal(e.shape)
        a, x, xd = np.sqrt(w) * e + np.sqrt(1 - w) * z1, np.sqrt(1 - w) * e - np.sqrt(w) * z1, lam * z2
    else:
        a, x, xd = chain["mix"]
    r = np.exp(-dt_h / tau)
    a = r * a + np.sqrt(1 - r * r) * np.asarray(fresh, np.float64)
    ph = np.exp(-lam * dt_h) * np.array([[1 + lam * dt_h, dt_h], [-lam * lam * dt_h, 1 - lam * dt_h]])
    P = np.diag([1.0, lam * lam])
    L = np.linalg.cholesky(P - ph @ P @ ph.T + 1e-12 * np.eye(2))
    g0, g1 = rng.standard_normal(x.shape), rng.standard_normal(x.shape)
    x, xd = ph[0, 0] * x + ph[0, 1] * xd + L[0, 0] * g0, ph[1, 0] * x + ph[1, 1] * xd + L[1, 0] * g0 + L[1, 1] * g1
    chain["mix"] = (a, x, xd)
    return (np.sqrt(w) * a + np.sqrt(1 - w) * x).astype(np.float32)


SCALE_KEYS = ("u", "v", "wind", "T", "RH", "t2m", "sp", "rh2m")


def scale_factors(scale):
    """T-1 (A9): scale= as given (a float, or a dict over SCALE_KEYS; "wind" sets u and v, a named u / v overrides it,
    unnamed variables 1.0) -> a float, or a (179,) per-column factor array. Raises on unknown keys or factors outside 0 .. 10."""
    from tempest.output.site_shift import NH
    if not isinstance(scale, dict):
        f = float(scale)
        if not (np.isfinite(f) and 0.0 <= f <= 10.0):
            raise ValueError(f"scale must be in 0 .. 10, got {scale}")
        return f
    bad = set(scale) - set(SCALE_KEYS)
    if bad:
        raise ValueError(f"scale keys must be in {SCALE_KEYS}, got {sorted(bad)}")
    for k, f in scale.items():
        if not (np.isfinite(f) and 0.0 <= f <= 10.0):
            raise ValueError(f"scale[{k!r}] must be in 0 .. 10, got {f}")
    g = {k: float(scale.get(k, scale.get("wind", 1.0))) for k in ("u", "v")}
    out = np.ones(4 * NH + 3)
    for j, k in enumerate(("u", "v", "T", "RH")):
        out[j * NH:(j + 1) * NH] = g[k] if k in g else float(scale.get(k, 1.0))
    for j, k in enumerate(("t2m", "sp", "rh2m")):
        out[4 * NH + j] = float(scale.get(k, 1.0))
    return out


def scale_members(x, scale):
    """GX9: (rows, 179) physical members -> mean + scale * (member - mean), RH columns (profile and 2 m) clipped to 0..100 %.
    scale: a float, or (T-1) a (179,) per-column factor array from scale_factors."""
    from tempest.output.site_shift import NH
    x = np.asarray(x, np.float64)
    m = x.mean(0, keepdims=True)
    y = m + np.asarray(scale, np.float64) * (x - m)
    y[:, 3 * NH:4 * NH] = np.clip(y[:, 3 * NH:4 * NH], 0.0, 100.0)
    y[:, 4 * NH + 2] = np.clip(y[:, 4 * NH + 2], 0.0, 100.0)
    return y.astype(np.float32)


def rh_spread_members(x, f, top_m=5000.0):
    """B4 (opt-in): (rows, 179) physical members -> RH profile member deviations about the mean scaled by f below top_m
    (heights above the grid ground), clipped to 0..100 %; every other column unchanged (RH2-RH4: x1.35 at 0-5 km gave
    -2 % RH CRPS for the T59p recipe; the factor for a shipped model is fit on <= 2021 at the freeze)."""
    from tempest.output.site_shift import H, NH
    y = np.asarray(x, np.float64).copy()
    c = 3 * NH + np.flatnonzero(H < top_m)
    m = y[:, c].mean(0, keepdims=True)
    y[:, c] = np.clip(m + f * (y[:, c] - m), 0.0, 100.0)
    return y.astype(np.float32)


def hydrostatic_lnp(z, T, lnp0):
    """mr.06 (U2 + U6): ln p (n, k) at the nodes z (k,) m MSL from ln p0 (n,) at z[0] and T (n, k), dry, trapezoid T, gravity
    at mid height. One integration on a fixed grid, so the pressure does not depend on the caller's step."""
    from tempest_weather import _core
    z, T = np.asarray(z, float), np.asarray(T, float)
    if z.ndim != 1 or len(z) != T.shape[1] or not (np.diff(z) > 0).all() or not (np.isfinite(T).all() and (T > 0).all()):
        raise ValueError("hydrostatic_lnp: z must rise and T must be (n, k), finite and > 0")
    g = _core.G0 * (_core.R_EARTH / (_core.R_EARTH + 0.5 * (z[1:] + z[:-1]))) ** 2
    d = g * np.diff(z) / (_core.RD * 0.5 * (T[:, 1:] + T[:, :-1]))
    return np.asarray(lnp0, float)[:, None] - np.concatenate([np.zeros((len(T), 1)), np.cumsum(d, 1)], 1)


def hydrostatic_at(z, T, lnp, zq):
    """(T, ln p) at heights zq inside [z[0], z[-1]]: T linear between the nodes, ln p by the same step rule from the node below
    (equal to the node values at the nodes)."""
    from tempest_weather import _core
    z, zq = np.asarray(z, float), np.asarray(zq, float)
    if len(zq) and (zq.min() < z[0] - 1e-6 or zq.max() > z[-1] + 1e-6):
        raise ValueError("hydrostatic_at: heights outside the grid")
    i = np.clip(np.searchsorted(z, zq, "right") - 1, 0, len(z) - 2)
    f = (zq - z[i]) / (z[i + 1] - z[i])
    t = T[:, i] + f * (T[:, i + 1] - T[:, i])
    g = _core.G0 * (_core.R_EARTH / (_core.R_EARTH + 0.5 * (zq + z[i]))) ** 2
    return t, lnp[:, i] - g * (zq - z[i]) / (_core.RD * 0.5 * (t + T[:, i]))


def day_mean_weight():
    """(179,) weight of the day-mean form per column: 1 below BLEND_DAY_TOPS[0], 0 above [1]; t2m, rh2m 1; sp 0."""
    from tempest.profiles.to_heights import HEIGHTS, PROFILE
    lo, hi = BLEND_DAY_TOPS
    w = np.clip((hi - np.asarray(HEIGHTS, float)) / (hi - lo), 0, 1)
    return np.concatenate([np.tile(w, len(PROFILE)), [1.0, 0.0, 1.0]])


def blend_block(x, q, r, floor, end, col_band):
    """x (m, D) calibrated members, q (m, D) sorted table quantiles, r = DI / thr, floor / end (B,) -> (blended, w (B,))."""
    from tempest.scoring import clim_blend as cb
    w = np.array([float(cb.rule_w([r], f, e)[0]) for f, e in zip(floor, end)])
    return cb.blend(x[None], q[None], w[col_band][None])[0], w


class BundleError(RuntimeError, SystemExit):
    """audit S6-03: an unusable bundle. A RuntimeError, so `except Exception` callers can handle it; still a SystemExit for the existing CLI paths."""


class GlobalAtmosphere:
    def __init__(self, bundle="models/global/bundle_v3", indices_root="data/raw/indices", threads=4, oni="centred"):
        from tempest.runtime.onnx import session          # s2.02: torch-free (tempest.export_onnx imports torch)
        from tempest.generator import features as feat
        from tempest.generator import sample
        from tempest.scoring import clim_blend as cb
        if not os.path.isdir(bundle):
            raise FileNotFoundError(f"no global bundle at {bundle}: copy models/global/bundle_v3 (and data/raw/era5_static) from the cluster")
        j = lambda n: os.path.join(bundle, n)  # noqa: E731
        with open(j("gates.json"), encoding="utf-8") as fh:
            g = json.load(fh)
        if not g.get("pass_all"):
            raise BundleError(f"{bundle}: export gates did not pass ({g.get('pass')}); not a usable bundle")
        self.names, self.K = [str(x) for x in g["cond_names"]], int(g["members"])
        self.noise_dim, self.nu, self.chi_dims, self.sp_offset = int(g["noise_dim"]), float(g["nu"]), int(g["chi_dims"]), g["sp_offset"]
        cal = glob.glob(j("*.calib*.npz"))
        if len(cal) != 1:
            raise BundleError(f"{bundle}: expected one spread calibration file, found {cal}")
        self.cal = dict(np.load(cal[0]))
        if "m" in self.cal and int(self.cal["m"]) != M_CAL:
            raise BundleError(f"{cal[0]}: fitted with m = {int(self.cal['m'])}, the blend with m = {M_CAL}")
        self.aoa = dict(np.load(j("aoa_v3.npz")))
        if [str(x) for x in self.aoa["cond_names"]] != self.names:
            raise BundleError("aoa_v3.npz input columns differ from the model's")
        from tempest.geo import clim_global
        cp = j("clim_2deg_p1.npz")                       # mr.14: the packed table, when the bundle has one
        self.ctab, self.ztab = clim_global.load(cp if os.path.exists(cp) else j("clim_2deg.npz")), dict(np.load(j("tropo_clim.npz")))
        if [str(x) for x in self.ctab["names"][-3:]] != ["t2m", "sp", "rh2m"]:
            raise BundleError("clim_2deg.npz: last columns are not t2m, sp, rh2m")
        cv = np.load(j("curve.npz"))
        self.floor, self.end = cv["floor"].astype(float), cv["end"].astype(float)
        self.col_band, self.bands = band_columns([str(x) for x in cv["bands"]]), [str(x) for x in cv["bands"]]
        self.sp0, self.oro_g = cb.grids(self.ctab)
        feat.set_active(self.names)                      # positional inputs: the model's exact column list
        sample.set_rh_target("dpd")                      # v3 targets are dew-point depressions (g4.sh --rh-target dpd)
        self.sess = session(j("generator_int8.onnx"), threads)
        from tempest.ingest import indices
        tab = indices.load(indices_root, oni).dropna(subset=["oni", "qbo30", "qbo50", "wwv"])
        self.table = tab[tab.index < "2026-01-01"]       # G stages never read 2026 (the laptop's copy runs into 2026): later months are forecast
        self.oni = oni                                   # D-30: "causal" for clean, V4 and live use; "centred" matches the older V3 cards

    def drivers(self, t, n, rng):
        """(n, 4) oni, wwv, qbo30, qbo50 for t's month: the record when known, else ridge forecast draws (as output.atmosphere)."""
        from tempest.ingest import index_forecast
        month, last = t.to_period("M").to_timestamp(), self.table.index[-1]
        if month < self.table.index[0]:                  # mr.17: was a bare KeyError
            raise ValueError(f"{month:%Y-%m} is before the climate-index record of the global generator, which starts in {self.table.index[0]:%Y-%m}")
        if month <= last:
            return np.tile(self.table.loc[month, ["oni", "wwv", "qbo30", "qbo50"]].to_numpy(float), (n, 1)), "observed"
        h = int(min(60, (month.year - last.year) * 12 + month.month - last.month))
        return index_forecast.draw(self.table, last, h, n, rng)[:, [0, 3, 1, 2]], f"ridge forecast, {h} months ahead"

    def cond(self, lat, lon, t, drv):
        """(n, F) inputs for one place and UTC time, one driver row per sample."""
        from tempest.generator.build_global import CLIM_INPUTS, SFC_INPUTS, STATICS, sfc_inputs
        from tempest.generator.features import features
        from tempest.geo.clim_global import inputs
        from tempest.geo.statics import statics
        from tempest.geo.tropo_clim import lookup
        la, lo, tt = np.array([lat], float), np.array([lon], float), np.array([np.datetime64(t)])
        st = statics(la, lo)
        ex = {k: st[k] for k in STATICS}
        ex["ztrop_clim"] = lookup(self.ztab, la, lo, [t.month])
        ex.update(zip(CLIM_INPUTS, inputs(self.ctab, la, lo, tt).T))
        ex.update(zip(SFC_INPUTS, sfc_inputs(self.ctab, la, lo, tt, st["oro_m"], self.sp0).T))
        c = features(la, lo, st["oro_m"], st["oro_m"], t.dayofyear, (t.hour + t.minute / 60 + lo / 15.0) % 24, t.year,
                     *drv.T, **ex)                       # place columns (1,) broadcast against the per-sample drivers (n,)
        if c.shape != (len(drv), len(self.names)) or not np.isfinite(c).all():
            raise ValueError(f"inputs: {c.shape[1]} columns for {len(self.names)}, or non-finite values at ({lat}, {lon}, {t})")
        return c.astype(np.float32), float(st["oro_m"][0])

    def day_mean_q(self, lat, lon, t, z0, q, drv, seed, factor):
        """mr.07 (CP-BT-5): q (M_CAL, 179), the table's sorted quantiles at t -> the table's mean over eight hours of the day
        plus factor x the model's own departure of hour t from its day mean, rank by rank. The model runs on one own noise
        block for all eight hours (a stream of its own, so the main draws do not move)."""
        from tempest.calibrate import spread
        from tempest.generator.sample import clip_ranges, to_physical
        from tempest.scoring import clim_blend as cb
        if not (np.isfinite(factor) and 0 <= factor <= 3):
            raise ValueError(f"BLEND_DAY_MEAN must be None or in 0 .. 3, got {factor}")
        rng = np.random.default_rng([int(seed), 1707])
        noise, hours, qs, xs = self.noise(M_CAL, rng), [t + pd.Timedelta(hours=3 * k) for k in range(-4, 4)], [], []
        for h in hours:
            qs.append(cb.table_quantiles(self.ctab, self.sp0, self.oro_g, np.array([lat], float), np.array([lon], float),
                                         np.array([z0]), np.array([np.datetime64(h)]), M_CAL)[0].astype(np.float64))
            x = to_physical(self.raw(self.cond(lat, lon, h, drv[:M_CAL])[0], rng, noise))[None]
            xs.append(np.sort((spread.apply(self.cal, x) if self.cal is not None else x)[0].astype(np.float64), 0))
        new = np.mean(qs, 0) + factor * (xs[4] - np.mean(xs, 0))        # hours[4] = t
        w = day_mean_weight()
        return clip_ranges(np.sort(np.where(w > 0, w * new + (1 - w) * q, q), 0).astype(np.float32))

    def noise(self, n, rng):
        """-> (eps (n, noise_dim), chi (n, chi_dims)) generator noise, drawn as raw draws it."""
        e = rng.standard_normal((n, self.noise_dim)).astype(np.float32)
        x = (rng.chisquare(self.nu, (n, self.chi_dims)) if self.nu else np.ones((n, 1))).astype(np.float32)
        return e, x

    def raw(self, cond, rng, noise=None):
        """(N, F) -> (N, 179) raw targets with the sp offset (Sampler.__call__ with the ONNX graph).
        noise: (eps, chi) for the N rows (padded here like cond); default None draws them from rng."""
        from tempest.generator.sample import standard_pressure
        n = len(cond)
        pad = -n % self.K                                 # the graph interleaves rows over K members: whole cycles only
        c = np.concatenate([cond, cond[np.arange(pad) % n]]) if pad else cond   # audit S2-017: cond[:pad] was short when n < pad
        if noise is None:
            e, x = self.noise(len(c), rng)
        else:
            e, x = (np.concatenate([a, a[np.arange(pad) % n]]) if pad else a for a in noise)
        out = self.sess.run(None, {"cond": c, "eps": e, "chi": x})[0][:n]
        if self.sp_offset is not None:
            j, ec = self.sp_offset
            out[:, j] += standard_pressure(cond[:, ec].astype(np.float64)).astype(np.float32)
        return out

    @staticmethod
    def noise_rows(n):
        """V3-20: rows of generator noise a sample(n=n) call uses (whole blocks of M_CAL)."""
        return -(-int(n) // M_CAL) * M_CAL

    @staticmethod
    def chi_step(chi, rho, nu, rng):
        """I6: next chi of a chain with the exact chi2(nu) marginal: z = Phi^-1(F(chi)), z' = rho z + sqrt(1 - rho^2) N(0, 1),
        chi' = F^-1(Phi(z')). rho = 1 keeps chi; nu = 0 (no Student-t block, chi = 1) passes through."""
        if not nu:
            return chi
        from scipy.stats import chi2, norm
        z = norm.ppf(np.clip(chi2.cdf(chi, nu), 1e-12, 1 - 1e-12))
        z = rho * z + np.sqrt(1 - rho * rho) * rng.standard_normal(np.shape(chi))
        return chi2.ppf(np.clip(norm.cdf(z), 1e-12, 1 - 1e-12), nu).astype(np.float32)   # audit AUD-037: cdf 1.0 gave +inf

    def sample(self, lat, lon, when, n=M_CAL, seed=0, elevation=None, site_shift=None, chain=None, aux=None, scale=1.0, rh_spread=None,
               noise=None, keyed=False):
        """-> (n, 179) physical samples and info (AOA r / flag, blend weight per band, drivers, ground height).
        elevation (m above MSL, default None = heights above the grid ground, unchanged output): heights above this site
        instead, by tempest.output.site_shift method site_shift (default site_shift.DEFAULT) after the blend.
        chain (opt-in, default None = independent draws, unchanged output): a dict, {} on the first call, that this call
        reads and updates. Calls for the same place and n then give time-correlated members (member i follows member i):
        generator noise eps = rho * previous + sqrt(1 - rho^2) * fresh, rho = exp(-|dt| / CHAIN_TAU_H), chi shared
        (H9a: 12 h differences 3-21 % better CRPS than independent draws). Another place or n starts the chain afresh.
        aux (opt-in, default None = unchanged output): an auxiliary profile {"u"|"v"|"T": (heights_m, values)}, heights above the
        same ground as the output, that the ensemble mean is moved onto (members keep their spread); see aux_override.
        scale (GX9, opt-in, default 1.0 = unchanged output; Earth-GRAM rpscale analogue): members = mean + scale * (member - mean)
        in physical space after the blend, mean over all drawn rows, RH clipped to 0..100 %; 0 = every member the ensemble mean.
        T-1 (A9, Earth-GRAM ruscale / rpscale analogue): a dict over SCALE_KEYS scales per variable ({"wind": 1.5, "T": 1.2});
        unnamed variables keep 1.0. Scaled output is stressed dispersion, not calibrated.
        rh_spread (B4): RH profile spread factor below 5 km, see rh_spread_members; default None = RH_SPREAD (1.30 since 0oa), 1.0 = the old output.
        noise (V3-20, opt-in, default None = drawn from seed as before): (eps (N, noise_dim), chi (N, chi_dims)) generator noise for
        the N = noise_rows(n) rows, e.g. spatially correlated codes for corridor columns (tempest_arknet.corridor). Not with chain=.
        keyed (mr.11, opt-in, default False = unchanged output): every block of M_CAL rows draws from its own streams of seed, and the
        whole-set steps (scale, rh_spread, the aux mean) use that block's rows, so member i is the same for every n. Not with chain=."""
        noise_in = noise
        from tempest.calibrate import spread
        from tempest.generator.sample import to_physical
        from tempest.scoring import clim_blend as cb
        from tempest.scoring.spatial import FLAGS, aoa_di
        if not (-90 <= lat <= 90 and -180 <= lon <= 360):
            raise ValueError(f"({lat}, {lon}) is not a place")
        lon = (float(lon) + 180.0) % 360.0 - 180.0        # audit S2-004: 0..360 input is accepted, the model was trained on -180..180
        if n < 1:
            raise ValueError("n must be >= 1")
        scale = scale_factors(scale)
        if not isinstance(scale, float):
            scale = 1.0 if np.all(scale == 1.0) else scale    # an all-1 dict is today's output
        rh_spread = RH_SPREAD if rh_spread is None else rh_spread
        if not (np.isfinite(rh_spread) and 0.0 <= rh_spread <= 10.0):
            raise ValueError(f"rh_spread must be in 0 .. 10, got {rh_spread}")
        from tempest.output import site_shift as ss
        if elevation is not None:
            elevation = float(elevation)
            if not (np.isfinite(elevation) and ELEV_RANGE[0] <= elevation <= ELEV_RANGE[1]):
                raise ValueError(f"elevation {elevation} m is not a place on Earth (finite, {ELEV_RANGE[0]:g} .. {ELEV_RANGE[1]:g} m above MSL)")
        method = ss.DEFAULT if site_shift is None else site_shift
        if method not in ss.METHODS:
            raise ValueError(f"site_shift must be one of {ss.METHODS}, got {site_shift!r}")
        from tempest.generator import features as _feat, sample as _smp
        _feat.set_active(self.names)                      # audit S2-012: another Sampler in the process may have switched these module globals
        _smp.set_rh_target("dpd")
        t = pd.Timestamp(when)
        t = t.tz_convert("UTC").tz_localize(None) if t.tzinfo is not None else t   # naive = UTC
        rng = np.random.default_rng(seed)
        blocks = -(-n // M_CAL)
        if keyed:
            if chain is not None:
                raise ValueError("keyed= and chain= cannot be combined")
            krng = lambda b, k: np.random.default_rng([int(seed), KEYED_STREAM, b, k])
            drv, note = zip(*(self.drivers(t, M_CAL, krng(b, 0)) for b in range(blocks)))
            drv, note = np.concatenate(drv), note[0]
        else:
            drv, note = self.drivers(t, blocks * M_CAL, rng)
        cond, z0 = self.cond(lat, lon, t, drv)
        noise, rho = None, None
        if noise_in is not None:
            if chain is not None:
                raise ValueError("noise= and chain= cannot be combined")
            e, c = (np.asarray(a_, np.float32) for a_ in noise_in)
            cd = self.chi_dims if self.nu else 1
            if e.shape != (len(cond), self.noise_dim) or c.shape != (len(cond), cd):
                raise ValueError(f"noise must be (eps {(len(cond), self.noise_dim)}, chi {(len(cond), cd)})")
            if not (np.isfinite(e).all() and np.isfinite(c).all() and (c > 0).all()):
                raise ValueError("noise: eps must be finite and chi finite and > 0")
            noise = (e, c)
        elif keyed:
            noise = tuple(np.concatenate(a_) for a_ in zip(*(self.noise(M_CAL, krng(b, 1)) for b in range(blocks))))
        if chain is not None:
            key = (float(lat), float(lon), len(cond))
            step = chain.get("step", 0) + 1 if chain.get("key") == key else 0
            srng = np.random.default_rng([seed, step]) if CHAIN_STEP_SEED and step else rng   # audit AUD-038: chi_step reused the unstepped rng
            noise = self.noise(len(cond), srng)
            if CHAIN_STEP_SEED:
                chain["step"] = step
            if chain.get("key") == key:
                dt_h = abs((t - chain["time"]) / pd.Timedelta(hours=1))
                rho = float(np.exp(-dt_h / CHAIN_TAU_H))
                chi_rho = rho if CHAIN_CHI_TAU_H is None else float(np.exp(-dt_h / CHAIN_CHI_TAU_H))
                chi = self.chi_step(chain["chi"], chi_rho, self.nu, srng) if CHAIN_CHI else chain["chi"]
                if CHAIN_MIX is not None:
                    k2 = chain.get("k2", 0) + 1; chain["k2"] = k2
                    noise = (chain_mix_step(chain, dt_h, noise[0], np.random.default_rng([seed, 16, k2]), CHAIN_MIX), chi)
                else:
                    rv = rho if CHAIN_TAU_DIM is None else dim_rho(dt_h, self.noise_dim, CHAIN_TAU_DIM)
                    noise = ((rv * chain["eps"] + np.sqrt(1 - rv * rv) * noise[0]).astype(np.float32), chi)
            else:
                chain.pop("mix", None); chain.pop("k2", None)
            chain.update(key=key, time=t, eps=noise[0], chi=noise[1])
        if keyed:                                         # block by block: the INT8 graph scales its ranges over the whole batch
            r = np.concatenate([self.raw(cond[i:i + M_CAL], rng, tuple(a_[i:i + M_CAL] for a_ in noise)) for i in range(0, len(cond), M_CAL)])
        else:
            r = self.raw(cond, rng) if noise is None else self.raw(cond, rng, noise)   # 2-arg call kept: rebuild_bench patches raw
        x = to_physical(r).reshape(blocks, M_CAL, -1)
        x = spread.apply(self.cal, x) if self.cal is not None else x   # D1b, opt-in: cal = None skips the calibration (stack_atmosphere raw path)
        q = cb.table_quantiles(self.ctab, self.sp0, self.oro_g, np.array([lat], float), np.array([lon], float),
                               np.array([z0]), np.array([np.datetime64(t)]), M_CAL)[0]
        if BLEND_DAY_MEAN is not None:                    # mr.07, opt-in
            q = self.day_mean_q(lat, lon, t, z0, q, drv, seed, float(BLEND_DAY_MEAN))
        r = (aoa_di(self.aoa, cond) / float(self.aoa["thr"])).reshape(blocks, M_CAL)
        rb = np.median(r, 1)                              # shortcut: one r per block (forecast driver draws move DI a little); per-row weights if that matters
        out, ws = [], []
        for b in range(blocks):
            y, w = blend_block(x[b], q, rb[b], self.floor, self.end, self.col_band)
            out.append(y), ws.append(w)
        full = np.concatenate(out)
        if not (isinstance(scale, float) and scale == 1.0):
            full = scale_members(full, scale) if not keyed else np.concatenate([scale_members(y, scale) for y in out])
        if rh_spread != 1.0:
            full = (rh_spread_members(full, rh_spread) if not keyed
                    else np.concatenate([rh_spread_members(y, rh_spread) for y in np.split(full, blocks)]))
        if NEAR_GROUND_CYCLE is not None:                 # s1.217, opt-in
            from tempest.output import near_ground_cycle as _ngc
            full = _ngc.apply(full, _ngc.load(NEAR_GROUND_CYCLE), lat, lon, t)
        out = full[:n].astype(np.float32)
        dz = None if elevation is None else elevation - z0
        if dz:                                            # None or 0: no shift, the same numbers as without elevation
            out = ss.apply(out.astype(np.float64), dz, method).astype(np.float32)
        if aux is not None:
            ref = ss.apply(full.astype(np.float64), dz, method) if dz else full
            if keyed:
                out = np.concatenate([aux_override(out[b * M_CAL:(b + 1) * M_CAL], ref[b * M_CAL:(b + 1) * M_CAL].astype(np.float64).mean(0), aux)
                                      for b in range(blocks)])
            else:
                out = aux_override(out, ref.astype(np.float64).mean(0), aux)
        r_all = float(np.median(rb))
        flag = str(FLAGS[int(r_all > 1) + int(r_all > 1.5)] if np.isfinite(r_all) else FLAGS[-1])   # audit S6-03: a NaN distance is not 'inside'
        info = dict(lat=lat, lon=lon, time_utc=str(t), ground_m=z0, n=n, drivers=note, oni_form=self.oni, aoa_r=r_all, aoa=flag,
                    blend_w=dict(zip(self.bands, np.mean(ws, 0).round(3).tolist())),
                    elevation_m=elevation, grid_elevation_m=z0, dz_m=dz, heights_above="grid" if elevation is None else "site",
                    site_shift=method if dz else None)
        if aux is not None:
            info["aux"] = sorted(aux)
        if chain is not None:
            info["chain_rho"] = rho                       # None: first call of the chain (or a new place / n), independent
        if dz is not None and abs(dz) > DZ_NOTE:
            info["site_shift_note"] = f"site {dz:+.0f} m from the grid ground: beyond {DZ_NOTE:g} m the shift is an extrapolation"
        return out, info


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--bundle", default="models/global/bundle_v3")
    ap.add_argument("--lat", type=float, required=True)
    ap.add_argument("--lon", type=float, required=True)
    ap.add_argument("--when", required=True, help="UTC time (naive) or a time with an offset")
    ap.add_argument("--n", type=int, default=M_CAL)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", help="write samples + info to this .npz")
    ap.add_argument("--elevation", type=float, help="site elevation (m above MSL): heights above the site instead of the grid ground")
    ap.add_argument("--site-shift", default=None, help="shift method with --elevation (tempest.output.site_shift.METHODS; default its DEFAULT)")
    ap.add_argument("--oni", choices=("centred", "causal"), default="centred", help="D-30: causal = the last ONI season complete before the month (clean, V4, live)")
    a = ap.parse_args(argv)
    from tempest.scoring.score import physical_names
    x, info = GlobalAtmosphere(a.bundle, oni=a.oni).sample(a.lat, a.lon, a.when, a.n, a.seed, elevation=a.elevation, site_shift=a.site_shift)
    print(json.dumps(info, indent=1))
    if a.out:
        np.savez(a.out, samples=x, names=np.array(physical_names()), info=json.dumps(info))
        print(f"wrote {a.out}: {x.shape}")


if __name__ == "__main__":
    main()
