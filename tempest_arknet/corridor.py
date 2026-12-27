"""V3-20: 4D corridor atmospheres along a flight track (Pillar 4 "true 4D corridor fields", V3.2 start). Opt-in.

A pad column frozen for the whole flight (the Earth-GRAM way) ignores how the air changes downrange. Corridor puts
global-mode anchor columns along the ground track, each at the time the vehicle passes it. The generator codes of the
anchors are correlated in space and time, c = k(d) exp(-|dt| / CHAIN_TAU_H), where k(d) is the kernel fitted in
V3-20 (scripts/global/v3_20_corridor.py, ERA5 2018-21). Member i at one anchor is therefore a coherent continuation of
member i at the next. Each anchor column is built as the launch-site API builds one (tempest_arknet.api._site_columns:
the model to 18 km above that anchor's grid ground, then the default balloon + MSIS extension to 1000 km), on one MSL
altitude grid for the whole corridor, so terrain under the track is handled. Between anchors the members are VP-kriged
(tempest.profiles.vp_kriging): the mean is the weighted mean, and the spread is the weighted mean spread with no midpoint
damping (p and rho in log space).

    from tempest_arknet.corridor import Corridor
    c = Corridor(lat, lon, alt_m, t_s, "2023-05-01 14:00", tz="UTC", n=199)   # arrays along the track
    out = c.sample()        # {temp, p, rho, rh, sos, u, v}: (n, S) along the track; c.info: anchors, quality, flags
    one = c.at(28.6, -80.6, 12000.0)                                          # (7, n) at one point, < 1 ms
    mc = c.monte_carlo_at(10)        # api.MonteCarlo of the column at track point 10 (gram_output.gram_trajectory)
    w = Corridor(lat, lon, alt_m, t_s, "2023-05-01 13:00", tz="UTC", launch_s=3600 * np.arange(6)).sample_window()
                                     # launch window: (6 launches, n, S), member i coherent from one launch to the next
    g = Corridor(..., launch_s=3600 * np.arange(6)).go_window(lambda x: np.hypot(x["u"], x["v"]).max(1) < 30.0)
                                     # P(go) per hour, P(go at b | scrub at a), P(first go at hour l)

Range: the corridor grid runs from the lowest track point (or 0 m) to top_m (default: the highest track point). Points
above it are NaN and flagged "above-grid-top"; below an anchor's ground they take its ground values, flagged
"below-ground". Above 18 km over the ground the values are the API's extensions (flagged in info["quality"], not model
output); there the stratospheric draws share one seed along the corridor (s1.184 opt-in STRAT_NOISE: mixed between
anchors and launch hours instead, tempest.output.corridor_noise). Climate mode only: the forecast corrector has
no code to share.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

R_KM = 6371.0
# V3-20 fit (data/kit/v3/v3_20_corridor.json, phase A, ERA5 store 2018-21, 90 pairs): code-correlation kernel
CORR_KIND = "gauss"      # V3-20 phase A, NaN-aware v3_20r2: gauss err 0.0453 (exp 0.0470), c = 0: 0.422, c = 1: 0.163 (mean |gen - truth| member corr)
CORR_L_KM = 985.0      # bins 100-300 / 300-600 / 600-1200 km: best c 0.90 / 0.77 / 0.45
# s1.184 opt-in: path to kernels4.npz (upper_levels_2026-12-22/scripts_along_track): the random vectors of the 19-34 km draw
# (and with balloon_msis_f1a the three F1a draws above 34 km) change between anchors and launch hours; the first anchor at
# the first launch hour keeps the seed's draw. None = one seed for every anchor (bit-for-bit).
STRAT_NOISE = None
# s1.198 opt-in: folder with m1_memory.npz, m3_law.npz, m5_matrix.npz (data/kit/v3/s1198, copies of
# upper_levels_2026-12-22/scripts_flight): each later launch hour keeps its own u, v, T (RH with T) at every net height,
# re-dealt among the members after the previous hour through a memory per belt and height pattern plus a fresh draw
# (tempest.output.window_memory); p, rho recomputed. None = one 57 h clock on the codes only (bit-for-bit).
WINDOW_MEMORY = None
# s1.199 opt-in: folder with n1_law.npz, m3_law.npz (data/kit/v3/s1199, copies of upper_levels_2026-12-22/scripts_flight
# and of s1.198's time law): every anchor and launch hour keeps its own u, v, T (RH with T) at every net height, re-dealt
# among the members by one joint draw per height pattern over all anchors and launch hours (likeness by distance and
# time per belt and pattern), and half way between anchors the members are blended per pattern
# (tempest.output.corridor_pattern); p, rho recomputed. Supersedes WINDOW_MEMORY when both are set. None = the one
# 985 km kernel on the codes only (bit-for-bit).
CORRIDOR_PATTERN = None
# s1.227 opt-in (peer F9): True = the first anchor (the pad) is sampled at the track's first altitude (alt[0], m MSL) as
# api.monte_carlo samples a LaunchSite (elevation=), instead of the 0.25 deg grid ground; later anchors keep the grid
# ground. False = grid ground everywhere (bit-for-bit).
CORRIDOR_PAD_ELEVATION = False
ANCHOR_KM = 200.0        # V3-20c: VP penalty vs the own column 0.7 % / 1.5 % / 8.8 % at gaps 187 / 331 / 502 km (u v T); 3 % rule -> 200 cap
AT_MAX_KM = 200.0        # mr.17: Corridor.at refuses a point farther than this from every track point (the anchor gap up to which columns stay valid)


def gc_km(la1, lo1, la2, lo2):
    a, b, c, d = map(np.radians, (la1, lo1, la2, lo2))
    h = np.sin((c - a) / 2) ** 2 + np.cos(a) * np.cos(c) * np.sin((d - b) / 2) ** 2
    return 2 * R_KM * np.arcsin(np.sqrt(np.clip(h, 0, 1)))


def code_kernel(d_km, L_km=None, kind=None):
    L, kind = CORR_L_KM if L_km is None else float(L_km), CORR_KIND if kind is None else kind
    d = np.asarray(d_km, float)
    if kind == "exp":
        return np.exp(-d / L)
    if kind == "gauss":
        return np.exp(-(d / L) ** 2)
    raise ValueError(f"kind must be 'exp' or 'gauss', got {kind!r}")


def correlated_codes(D_km, dt_h, z, L_km=None, kind=None, tau_h=None):
    """K anchors: z (K, N, E) iid N(0, 1) -> codes with corr k(D) exp(-|dt| / tau) between anchors, each still N(0, 1)."""
    from tempest.output.global_atmosphere import CHAIN_TAU_H
    tau = CHAIN_TAU_H if tau_h is None else float(tau_h)
    C = code_kernel(D_km, L_km, kind) * np.exp(-np.abs(np.asarray(dt_h, float)) / tau)
    Lc = np.linalg.cholesky(C + 1e-9 * np.eye(len(C)))
    return np.einsum("ij,jne->ine", Lc, z), C


COLS = ("temp", "p", "rho", "rh", "sos", "u", "v")
LOG = (1, 2)                                                   # p, rho: interpolated and blended in log space


class Corridor:
    """Anchor columns along a track (lat, lon, alt_m MSL, t_s seconds after `when`), members coherent along it."""

    def __init__(self, lat, lon, alt_m, t_s, when, tz: str | None = None, *, n: int = 199, seed: int = 0,
                 anchor_km: float = ANCHOR_KM, L_km: float | None = None, kind: str | None = None,
                 top_m: float | None = None, step_m: float = 250.0, extension: str | None = None, space_weather=None,
                 bundle: str = "models/global/bundle_v3", runtime=None, launch_s=None):
        from tempest_arknet import api
        lat, lon, alt, ts = (np.atleast_1d(np.asarray(a, float)) for a in (lat, lon, alt_m, t_s))
        if not (lat.shape == lon.shape == alt.shape == ts.shape) or lat.ndim != 1 or not len(lat):
            raise ValueError("lat, lon, alt_m, t_s must be 1-D arrays of one length >= 1")
        if not all(np.isfinite(a).all() for a in (lat, lon, alt, ts)) or (np.abs(lat) > 90).any():
            raise ValueError("track values must be finite, |lat| <= 90")
        if not (np.isfinite(anchor_km) and anchor_km > 0 and np.isfinite(step_m) and step_m > 0):
            raise ValueError("anchor_km and step_m must be > 0")
        if int(n) < 1:
            raise ValueError("n must be >= 1")
        self.launch_s = np.zeros(1) if launch_s is None else np.atleast_1d(np.asarray(launch_s, float))
        if self.launch_s.ndim != 1 or not len(self.launch_s) or not np.isfinite(self.launch_s).all():
            raise ValueError("launch_s must be a 1-D list of finite launch offsets (s after `when`)")
        self.extension = api.DEFAULT_EXTENSION if extension is None else extension
        if self.extension not in api.EXTENSIONS:
            raise ValueError(f"extension must be one of {api.EXTENSIONS}")
        z_lo = min(0.0, float(np.floor(alt.min() / step_m) * step_m))
        top = float(alt.max()) if top_m is None else float(top_m)
        cap = api.MSIS_TOP_M if self.extension in api.MSIS_EXTENSIONS else api.MAX_TOP_M
        if not (z_lo < top <= cap):
            raise ValueError(f"top_m must be above the lowest track point and at most {cap:.0f} m")
        self.Z = z_lo + step_m * np.arange(int(np.ceil((top - z_lo) / step_m - 1e-9)) + 1)   # MSL grid, reaches top
        self.g = runtime if runtime is not None else api._global_runtime(str(bundle))
        self.t0 = api._utc(when, tz)
        self.n, self.seed, self.L_km, self.kind, self.space_weather = int(n), int(seed), L_km, kind, space_weather
        self.lat, self.lon, self.alt, self.ts = lat, (lon + 180.0) % 360.0 - 180.0, alt, ts
        step = gc_km(lat[:-1], self.lon[:-1], lat[1:], self.lon[1:]) if len(lat) > 1 else np.zeros(0)
        self.s = np.concatenate([[0.0], np.cumsum(step)])          # ground distance along the track, km
        total = self.s[-1]
        k = max(1, int(np.ceil(total / anchor_km)))
        sa = np.linspace(0.0, total, k + 1) if total > 0 else np.zeros(1)
        self.sa = sa
        # s1.227 (peer F10): anchors from the unwrapped longitudes, wrapped back only where outside [-180, 180); a track
        # crossing 180 no longer gets anchors on the far side of the globe; without a crossing unwrap adds 0 (bit-for-bit)
        al = np.interp(sa, self.s, np.unwrap(self.lon, period=360.0))
        self.alat, self.alon = np.interp(sa, self.s, lat), np.where((al < -180.0) | (al >= 180.0), (al + 180.0) % 360.0 - 180.0, al)
        self.at_s = np.interp(sa, self.s, ts)                          # passage time of each anchor
        self._build()

    def _pad_kw(self, j):
        """s1.227: sampler keywords of anchor j: {"elevation": alt[0]} for the pad when CORRIDOR_PAD_ELEVATION, else {}."""
        return {"elevation": float(self.alt[0])} if CORRIDOR_PAD_ELEVATION and j == 0 else {}

    def _build(self):
        from tempest_arknet import api
        from tempest_weather import _core
        g = self.g
        K, N, nh, NL = len(self.sa), g.noise_rows(self.n), _core.NH, len(self.launch_s)
        rng = np.random.default_rng(self.seed)
        z = rng.standard_normal((K * NL, N, g.noise_dim))           # launch-major: row l * K + j
        chi = (rng.chisquare(g.nu, (N, g.chi_dims)) if g.nu else np.ones((N, 1))).astype(np.float32)
        D = np.tile(gc_km(self.alat[:, None], self.alon[:, None], self.alat[None], self.alon[None]), (NL, NL))
        tt = (self.launch_s[:, None] + self.at_s[None]).ravel()     # (NL * K,) anchor passage times, s after `when`
        dt_h = (tt[:, None] - tt[None]) / 3600.0
        eps, self.C = correlated_codes(D, dt_h, z, self.L_km, self.kind)
        cols, ground, infos, quality = [], [], [], []
        built = []
        for jj in range(K * NL):
            j = jj % K
            t = self.t0 + pd.Timedelta(seconds=float(tt[jj]))
            x, info = g.sample(float(self.alat[j]), float(self.alon[j]), t.tz_convert("UTC").tz_localize(None), self.n,
                               self.seed, noise=(eps[jj].astype(np.float32), chi), **self._pad_kw(j))
            x = np.asarray(x, np.float64)
            atm = dict(u=x[:, :nh], v=x[:, nh:2 * nh], T=x[:, 2 * nh:3 * nh], RH=x[:, 3 * nh:4 * nh],
                       t2m=x[:, 4 * nh], sp=x[:, 4 * nh + 1], rh2m=x[:, 4 * nh + 2])
            gm = float(self._pad_kw(j).get("elevation", info["ground_m"]))
            th = _core.thermo_column(_core.HEIGHTS, atm["T"], atm["RH"], atm["sp"], t_sfc=atm["t2m"], rh_sfc=atm["rh2m"], z_sfc=gm)
            atm.update(p=th["p"], rho=th["rho"], a=th["a"], w=None)
            site = api.LaunchSite(f"corridor-anchor-{j}", float(self.alat[j]), float(self.alon[j]), gm)
            built.append((j, t, info, atm, gm, site))
        self._pat = None
        cp_flag = self._corridor_pattern(built, tt, K, NL) if CORRIDOR_PATTERN is not None and K * NL > 1 else None
        if WINDOW_MEMORY is not None and self._pat is not None:
            wm_flag = "window-memory-superseded-by-s1199-corridor-pattern"
        else:
            wm_flag = self._window_memory(built, tt, K, NL) if WINDOW_MEMORY is not None and NL > 1 else None
        noise, noise_flag = self._strat_noise(built, tt) if STRAT_NOISE is not None else (None, None)
        for jj, (j, t, info, atm, gm, site) in enumerate(built):
            if noise is None:
                c, q = api._site_columns(atm, site, t, self.Z, self.seed, self.extension, self.space_weather, dict(quality=[]))
            else:
                c, q = api._site_columns(atm, site, t, self.Z, self.seed, self.extension, self.space_weather, dict(quality=[]),
                                         noise=noise[jj])
            cols.append(np.stack([np.log(c[k]) if i in LOG else c[k] for i, k in enumerate(COLS)]))   # (7, n, Z)
            quality += [f for f in q["quality"] if f not in quality]
            if jj < K:
                ground.append(gm)
                infos.append(dict(lat=float(self.alat[j]), lon=float(self.alon[j]), time_utc=info["time_utc"], ground_m=gm, aoa=info["aoa"]))
        if noise_flag is not None:
            quality.append(noise_flag)
        if wm_flag is not None:
            quality.append(wm_flag)
        if cp_flag is not None:
            quality.append(cp_flag)
        if CORRIDOR_PAD_ELEVATION:
            quality.append(f"corridor-pad-at-track-altitude-{float(self.alt[0]):.0f}m")
        self.wcols = np.stack(cols).reshape(NL, K, *cols[0].shape)   # (launches, K, 7, n, Z), p / rho as logs
        self.cols, self.ground = self.wcols[0], np.array(ground)        # cols: launch 0 (K, 7, n, Z)
        self.info = dict(anchors=infos, n=self.n, seed=self.seed, track_km=float(self.s[-1]), extension=self.extension,
                         kernel=dict(kind=self.kind or CORR_KIND, L_km=self.L_km or CORR_L_KM), quality=quality,
                         flags=[], launch_s=self.launch_s.tolist(), grid_m=(float(self.Z[0]), float(self.Z[-1]), float(self.Z[1] - self.Z[0]) if len(self.Z) > 1 else 0.0))

    def _window_memory(self, built, tt, K, NL):
        """s1.198 opt-in: re-deal u, v, T (RH with T) of every later launch hour after the previous one, per anchor, through
        tempest.output.window_memory; p, rho, a recomputed in place. -> quality flag; records self.window_memory."""
        from tempest_weather import _core
        from tempest.output import window_memory as wm
        try:
            M = wm.load(str(WINDOW_MEMORY))
        except FileNotFoundError:
            self.window_memory = None
            return "window-memory-unavailable-one-clock"
        g, rec = self.g, []
        stack = lambda a: np.stack([a["u"], a["v"], a["T"]], 1)
        for li in range(1, NL):
            lag = abs(float(self.launch_s[li] - self.launch_s[li - 1])) / 3600.0
            for j in range(K):
                jj, jp = li * K + j, (li - 1) * K + j
                _, t, info, atm, gm, site = built[jj]
                xf, _ = g.sample(float(self.alat[j]), float(self.alon[j]), t.tz_convert("UTC").tz_localize(None), self.n, self.seed + li,
                                 **self._pad_kw(j))
                xf = np.asarray(xf, np.float64)
                nh = _core.NH
                fr = np.stack([xf[:, :nh], xf[:, nh:2 * nh], xf[:, 2 * nh:3 * nh]], 1)
                idx, how = wm.order(stack(built[jp][3]), stack(atm), fr, float(self.alat[j]), lag, M)
                new = wm.redeal(atm, idx)
                gap = max(float(np.abs(np.sort(new[k], 0) - np.sort(np.asarray(atm[k], float), 0)).max()) for k in ("u", "v", "T", "RH"))
                th = _core.thermo_column(_core.HEIGHTS, new["T"], new["RH"], new["sp"], t_sfc=new["t2m"], rh_sfc=new["rh2m"], z_sfc=gm)
                new.update(p=th["p"], rho=th["rho"], a=th["a"], w=None)
                atm.clear()
                atm.update(new)
                rec.append(dict(launch=li, anchor=j, lag_h=lag, how=how, set_gap=gap))
        self.window_memory = rec
        return f"{wm.FLAG}-" + "-".join(sorted({r["how"] for r in rec}))

    def _corridor_pattern(self, built, tt, K, NL):
        """s1.199 opt-in: re-deal u, v, T (RH with T) of every anchor and launch hour by one joint draw per height pattern
        (tempest.output.corridor_pattern); p, rho, a recomputed in place; keeps the net-height members for the per-pattern
        blend half way between anchors. -> quality flag; records self.corridor_pattern."""
        from tempest_weather import _core
        from tempest.output import corridor_pattern as cp
        try:
            M = cp.load(str(CORRIDOR_PATTERN))
        except FileNotFoundError:
            self.corridor_pattern = None
            return "corridor-pattern-unavailable-one-kernel"
        g, nh = self.g, _core.NH
        stack = lambda a: np.stack([np.asarray(a["u"], float), np.asarray(a["v"], float), np.asarray(a["T"], float)], 1)
        X, W = [], []
        for jj, (j, t, info, atm, gm, site) in enumerate(built):
            xf, _ = g.sample(float(self.alat[j]), float(self.alon[j]), t.tz_convert("UTC").tz_localize(None), self.n,
                             self.seed + 7001 + jj, **self._pad_kw(j))
            xf = np.asarray(xf, np.float64)
            W.append(np.stack([xf[:, :nh], xf[:, nh:2 * nh], xf[:, 2 * nh:3 * nh]], 1))
            X.append(stack(atm))
        b = cp.belt(M, float(np.mean(np.abs(self.alat))))
        D = np.tile(gc_km(self.alat[:, None], self.alon[:, None], self.alat[None], self.alon[None]), (NL, NL))
        idx = cp.joint_order(np.stack(X), np.stack(W), D, (tt[:, None] - tt[None]) / 3600.0, b, M)
        rec, keep = [], []
        from tempest.output import window_memory as wm
        for jj, (j, t, info, atm, gm, site) in enumerate(built):
            new = wm.redeal(atm, idx[jj])
            gap = max(float(np.abs(np.sort(new[k], 0) - np.sort(np.asarray(atm[k], float), 0)).max()) for k in ("u", "v", "T", "RH"))
            th = _core.thermo_column(_core.HEIGHTS, new["T"], new["RH"], new["sp"], t_sfc=new["t2m"], rh_sfc=new["rh2m"], z_sfc=gm)
            new.update(p=th["p"], rho=th["rho"], a=th["a"], w=None)
            atm.clear()
            atm.update(new)
            keep.append(stack(atm))
            rec.append(dict(launch=jj // K, anchor=j, set_gap=gap))
        self.corridor_pattern = rec
        self._pat = dict(M=M, b=b, X=np.stack(keep).reshape(NL, K, *keep[0].shape), H=np.asarray(_core.HEIGHTS, float))
        return cp.FLAG

    def _pattern_fix(self, out, zs, j, w1, launch):
        """s1.199: add the per-pattern blend's change to the finished VP blend (u, v, T on heights zs); rho (a log) and
        sos follow the new T at the same p."""
        from tempest.output import corridor_pattern as cp
        P = self._pat
        Xa, Xb = P["X"][launch, j], P["X"][launch, j + 1]
        gnd = (1 - w1) * float(self.ground[j]) + w1 * float(self.ground[j + 1])
        c = cp.to_heights(cp.halfway(Xa, Xb, w1, P["b"], P["M"]), gnd + P["H"], zs)     # (n, 3, Zs)
        t_old = out[0].copy()
        out[5] += c[:, 0]
        out[6] += c[:, 1]
        out[0] = np.maximum(t_old + c[:, 2], 100.0)
        r = out[0] / t_old
        out[2] -= np.log(r)
        out[4] *= np.sqrt(r)
        return out

    def _strat_noise(self, built, tt):
        """s1.184 opt-in: per anchor x launch {low: (n, 42), high: {34, 35, 36: (n, 21)}} mixed vectors -> (list, flag);
        (None, flag) when the extension has no draw above 18 km or the bundles are missing."""
        from tempest_arknet import api
        from tempest.output import corridor_noise as cn
        from tempest.output.strat_ext import EXT_M
        if self.extension not in ("balloon", "balloon_msis", "balloon_msis_f1a") or self.Z[-1] <= min(b[4] for b in built) + api.TOP_AGL_M:
            return None, None
        try:
            k = cn.load(str(STRAT_NOISE))
            lsd = []
            for j, t, info, atm, gm, site in built:
                sd, ext = api._balloon_spread(site, t, atm, self.seed)
                ne = len(EXT_M)
                lsd.append(np.log(sd).mean(0)[[i * ne + m for i in range(3) for m in range(cn.LOW_LEVELS)]])
        except FileNotFoundError:
            return None, "corridor-noise-unavailable-one-seed-above-18km"
        la = np.array([b[5].lat for b in built])
        lo = np.array([b[5].lon for b in built])
        hours = np.asarray(tt, float) / 3600.0
        doy = ((self.t0.tz_convert("UTC").value / 3.6e12 + hours) / 24.0) % 365.2425
        n = len(built[0][3]["T"])
        low = cn.low(k, ext.L, la, lo, hours, doy, np.array(lsd), n, self.seed)
        high = None
        if self.extension == "balloon_msis_f1a":
            from tempest.output import upper_f1a as uf
            nz = uf.Z[uf.OUT_K].size
            high = {i: cn.high([self.seed, i], (n, nz), la, lo, hours)[0] for i in (34, 35, 36)}
        out = [dict(low=low[a], high=None if high is None else {i: high[i][a] for i in high}) for a in range(len(built))]
        return out, "s1184-corridor-noise-above-18km-mixed-between-anchors-and-launch-hours"

    def _column(self, s, zs, launch=0):
        """(7, n, len(zs)) at ground distance s (km) on heights zs (m MSL, inside the grid): the two bracketing anchors,
        each linear in height on the uniform grid, VP-blended (p, rho stay logs here)."""
        from tempest.profiles.vp_kriging import vp_blend
        zs = np.asarray(zs, float)
        K, nz = len(self.sa), len(self.Z)
        j = int(np.clip(np.searchsorted(self.sa, s, side="right") - 1, 0, max(K - 2, 0)))
        idx = [j] if K == 1 else [j, j + 1]
        if nz > 1:
            f = (zs - self.Z[0]) / (self.Z[1] - self.Z[0])
            i = np.clip(np.floor(f), 0, nz - 2).astype(int)
            f = np.clip(f - i, 0.0, 1.0)
        else:
            i, f = np.zeros(len(zs), int), np.zeros(len(zs))
        i1 = np.minimum(i + 1, nz - 1)
        cl = self.wcols[launch]
        vals = [cl[a][:, :, i] * (1 - f) + cl[a][:, :, i1] * f for a in idx]   # (7, n, Zs) each
        w1 = 0.0 if K == 1 else float(np.clip((s - self.sa[j]) / max(self.sa[j + 1] - self.sa[j], 1e-9), 0, 1))
        if K == 1 or w1 in (0.0, 1.0):
            return vals[int(w1)].copy(), idx
        nc, n, m = vals[0].shape
        out = vp_blend(np.stack([v.transpose(1, 0, 2).reshape(n, nc * m) for v in vals]), np.array([1 - w1, w1]))
        out = out.reshape(n, nc, m).transpose(1, 0, 2).copy()
        out[3] = np.clip(out[3], 0, 100)
        if getattr(self, "_pat", None) is not None:
            out = self._pattern_fix(out, zs, j, w1, launch)
        return out, idx

    def _point(self, s, alt, launch=0):
        """(7, n) at ground distance s (km) and altitude alt (m MSL): VP blend of the two bracketing anchors."""
        if not (self.Z[0] - 1e-6 <= alt <= self.Z[-1] + 1e-6):
            return np.full((len(COLS), self.n), np.nan), "above-grid-top" if alt > self.Z[-1] else "below-grid-bottom"
        out, idx = self._column(s, [alt], launch)
        out = out[:, :, 0]
        flag = "below-ground" if any(alt < self.ground[a] for a in idx) else None
        out[list(LOG)] = np.exp(out[list(LOG)])
        return out, flag

    def monte_carlo_at(self, k: int, launch: int = 0):
        """api.MonteCarlo of the whole corridor column at track point k (its place and passage time), from the surface
        (the blended anchor ground, or the point if lower) up the corridor grid, with the point's own altitude added as
        a level. Feeds gram_output (Earth-GRAM trajectory mode: gram_output.gram_trajectory)."""
        from tempest_arknet import api
        k = int(k)
        if not 0 <= k < len(self.s):
            raise IndexError(f"track point {k} of {len(self.s)}")
        s, a = float(self.s[k]), float(self.alt[k])
        if not (self.Z[0] - 1e-6 <= a <= self.Z[-1] + 1e-6):
            raise ValueError(f"track point {k} at {a:.0f} m is outside the corridor grid {self.Z[0]:.0f}-{self.Z[-1]:.0f} m")
        gnd = float(np.interp(s, self.sa, self.ground)) if len(self.sa) > 1 else float(self.ground[0])
        sfc = min(gnd, a)
        zs = np.union1d(self.Z[self.Z > sfc], [sfc, a])
        c, _ = self._column(s, zs, self._launch(launch))
        c[list(LOG)] = np.exp(c[list(LOG)])
        cols = dict(zip(COLS, c))
        cols["w"] = np.full_like(cols["u"], np.nan)
        site = api.LaunchSite(f"corridor-point-{k}", float(self.lat[k]), float(self.lon[k]), sfc)
        t = self.t0 + pd.Timedelta(seconds=float(self.launch_s[launch] + self.ts[k]))
        info = dict(mode="corridor", launch=int(launch), source="global corridor (VP-blended anchors)", quality=list(self.info["quality"]),
                    flags=["point-below-anchor-ground"] if a < gnd else [], track_point=k, s_km=s)
        return api.MonteCarlo(site, t, api._mean_table(zs, cols), info, api._runs_table(zs, cols))

    def _launch(self, launch):
        launch = int(launch)
        if not 0 <= launch < len(self.launch_s):
            raise IndexError(f"launch {launch} of {len(self.launch_s)}")
        return launch

    def sample(self, launch: int = 0):
        """-> {temp, p, rho, rh, sos, u, v}: (n, S) at every track point, for launch `launch` (index into launch_s)."""
        launch = self._launch(launch)
        out = np.empty((len(COLS), self.n, len(self.s)))
        flags = set()
        for k, (s, a) in enumerate(zip(self.s, self.alt)):
            out[:, :, k], f = self._point(s, a, launch)
            if f:
                flags.add(f)
        self.info["flags"] = sorted(flags)
        return dict(zip(COLS, out))

    def sample_window(self):
        """-> {temp, ...}: (launches, n, S): the same track flown at every launch_s offset; member i of one launch is the
        coherent continuation of member i of the previous one (codes chained with exp(-|dt| / 57 h))."""
        per = [self.sample(i) for i in range(len(self.launch_s))]
        return {c: np.stack([p[c] for p in per]) for c in COLS}

    def go_window(self, rule):
        """Hold-and-recycle over the launch window. rule: {temp, p, rho, rh, sos, u, v} (n, S) of one launch -> (n,) bool
        go per member. -> dict p_go (L,) per launch, p_go_after_scrub (L, L) [a, b] = P(go at b | no-go at a) (NaN
        where no member scrubs at a, or b <= a), p_first_go (L,) P(first go at launch l), p_any (P(go somewhere)).
        Members are coherent across launches (codes chained over the window), so the conditionals carry the
        atmosphere's memory rather than treating launches as independent."""
        w = self.sample_window()
        L = len(self.launch_s)
        go = np.stack([np.asarray(rule({c: w[c][i] for c in COLS}), bool).reshape(-1) for i in range(L)])
        if go.shape != (L, self.n):
            raise ValueError(f"rule must return one bool per member ({self.n}), got {go.shape[1:]}")
        cond = np.full((L, L), np.nan)
        for a in range(L):
            nog = ~go[a]
            if nog.any():
                cond[a, a + 1:] = go[a + 1:, nog].mean(1)
        first = np.zeros(L)
        left = np.ones(self.n, bool)
        for i in range(L):
            first[i] = (left & go[i]).mean()
            left &= ~go[i]
        return dict(p_go=go.mean(1), p_go_after_scrub=cond, p_first_go=first, p_any=float(go.any(0).mean()),
                    launch_s=self.launch_s.copy(), n=self.n)

    def at(self, lat, lon, alt_m, launch: int = 0):
        """(7, n) temp, p, rho, rh, sos, u, v at one point, projected onto the track at the nearest track point (the
        anchors carry the passage times). ValueError for values that are not finite, |lat| > 90, an altitude outside the
        corridor grid (it gave silent NaN) or a point more than AT_MAX_KM from every track point (mr.17)."""
        lat, lon, alt_m = float(lat), float(lon), float(alt_m)
        if not np.isfinite([lat, lon, alt_m]).all() or abs(lat) > 90:
            raise ValueError("lat, lon, alt_m must be finite, |lat| <= 90")
        if not (self.Z[0] - 1e-6 <= alt_m <= self.Z[-1] + 1e-6):
            raise ValueError(f"altitude {alt_m:.0f} m is outside the corridor grid {self.Z[0]:.0f}-{self.Z[-1]:.0f} m (set top_m for a higher grid)")
        d = gc_km(lat, lon, self.lat, self.lon)
        k = int(np.argmin(d))
        if d[k] > AT_MAX_KM:
            raise ValueError(f"({lat}, {lon}) is {d[k]:.0f} km from the nearest track point, over the {AT_MAX_KM:.0f} km limit: build a corridor through it")
        out, _ = self._point(self.s[k], float(alt_m), self._launch(launch))
        return out
