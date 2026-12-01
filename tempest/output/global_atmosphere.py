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

M_CAL = 199          # the spread calibration and the blend fit both use blocks of 199 samples per query
ELEV_RANGE = (-450.0, 9000.0)   # m above MSL accepted for elevation= (Dead Sea shore .. above Everest)
DZ_NOTE = 1000.0     # m: |site - grid| above this is an extrapolation of the shift; flagged in info, not refused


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


def blend_block(x, q, r, floor, end, col_band):
    """x (m, D) calibrated members, q (m, D) sorted table quantiles, r = DI / thr, floor / end (B,) -> (blended, w (B,))."""
    from tempest.scoring import clim_blend as cb
    w = np.array([float(cb.rule_w([r], f, e)[0]) for f, e in zip(floor, end)])
    return cb.blend(x[None], q[None], w[col_band][None])[0], w


class GlobalAtmosphere:
    def __init__(self, bundle="models/global/bundle_v3", indices_root="data/raw/indices", threads=4):
        from tempest.export_onnx import session
        from tempest.generator import features as feat
        from tempest.generator import sample
        from tempest.scoring import clim_blend as cb
        if not os.path.isdir(bundle):
            raise FileNotFoundError(f"no global bundle at {bundle}: copy models/global/bundle_v3 (and data/raw/era5_static) from the cluster")
        j = lambda n: os.path.join(bundle, n)  # noqa: E731
        g = json.load(open(j("gates.json")))
        if not g.get("pass_all"):
            raise SystemExit(f"{bundle}: export gates did not pass ({g.get('pass')}); not a usable bundle")
        self.names, self.K = [str(x) for x in g["cond_names"]], int(g["members"])
        self.noise_dim, self.nu, self.chi_dims, self.sp_offset = int(g["noise_dim"]), float(g["nu"]), int(g["chi_dims"]), g["sp_offset"]
        cal = glob.glob(j("*.calib*.npz"))
        if len(cal) != 1:
            raise SystemExit(f"{bundle}: expected one spread calibration file, found {cal}")
        self.cal = dict(np.load(cal[0]))
        if "m" in self.cal and int(self.cal["m"]) != M_CAL:
            raise SystemExit(f"{cal[0]}: fitted with m = {int(self.cal['m'])}, the blend with m = {M_CAL}")
        self.aoa = dict(np.load(j("aoa_v3.npz")))
        if [str(x) for x in self.aoa["cond_names"]] != self.names:
            raise SystemExit("aoa_v3.npz input columns differ from the model's")
        self.ctab, self.ztab = dict(np.load(j("clim_2deg.npz"))), dict(np.load(j("tropo_clim.npz")))
        if [str(x) for x in self.ctab["names"][-3:]] != ["t2m", "sp", "rh2m"]:
            raise SystemExit("clim_2deg.npz: last columns are not t2m, sp, rh2m")
        cv = np.load(j("curve.npz"))
        self.floor, self.end = cv["floor"].astype(float), cv["end"].astype(float)
        self.col_band, self.bands = band_columns([str(x) for x in cv["bands"]]), [str(x) for x in cv["bands"]]
        self.sp0, self.oro_g = cb.grids(self.ctab)
        feat.set_active(self.names)                      # positional inputs: the model's exact column list
        sample.set_rh_target("dpd")                      # v3 targets are dew-point depressions (g4.sh --rh-target dpd)
        self.sess = session(j("generator_int8.onnx"), threads)
        from tempest.ingest import indices
        tab = indices.load(indices_root).dropna(subset=["oni", "qbo30", "qbo50", "wwv"])
        self.table = tab[tab.index < "2026-01-01"]       # G stages never read 2026 (the laptop's copy runs into 2026): later months are forecast

    def drivers(self, t, n, rng):
        """(n, 4) oni, wwv, qbo30, qbo50 for t's month: the record when known, else ridge forecast draws (as output.atmosphere)."""
        from tempest.ingest import index_forecast
        month, last = t.to_period("M").to_timestamp(), self.table.index[-1]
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

    def raw(self, cond, rng):
        """(N, F) -> (N, 179) raw targets with the sp offset (Sampler.__call__ with the ONNX graph)."""
        from tempest.generator.sample import standard_pressure
        n = len(cond)
        pad = -n % self.K                                 # the graph interleaves rows over K members: whole cycles only
        c = np.concatenate([cond, cond[:pad]]) if pad else cond
        e = rng.standard_normal((len(c), self.noise_dim)).astype(np.float32)
        x = (rng.chisquare(self.nu, (len(c), self.chi_dims)) if self.nu else np.ones((len(c), 1))).astype(np.float32)
        out = self.sess.run(None, {"cond": c, "eps": e, "chi": x})[0][:n]
        if self.sp_offset is not None:
            j, ec = self.sp_offset
            out[:, j] += standard_pressure(cond[:, ec].astype(np.float64)).astype(np.float32)
        return out

    def sample(self, lat, lon, when, n=M_CAL, seed=0, elevation=None, site_shift=None):
        """-> (n, 179) physical samples and info (AOA r / flag, blend weight per band, drivers, ground height).
        elevation (m above MSL, default None = heights above the grid ground, unchanged output): heights above this site
        instead, by tempest.output.site_shift method site_shift (default site_shift.DEFAULT) after the blend."""
        from tempest.calibrate import spread
        from tempest.generator.sample import to_physical
        from tempest.scoring import clim_blend as cb
        from tempest.scoring.spatial import FLAGS, aoa_di
        if not (-90 <= lat <= 90 and -180 <= lon <= 360):
            raise ValueError(f"({lat}, {lon}) is not a place")
        if n < 1:
            raise ValueError("n must be >= 1")
        from tempest.output import site_shift as ss
        if elevation is not None:
            elevation = float(elevation)
            if not (np.isfinite(elevation) and ELEV_RANGE[0] <= elevation <= ELEV_RANGE[1]):
                raise ValueError(f"elevation {elevation} m is not a place on Earth (finite, {ELEV_RANGE[0]:g} .. {ELEV_RANGE[1]:g} m above MSL)")
        method = ss.DEFAULT if site_shift is None else site_shift
        if method not in ss.METHODS:
            raise ValueError(f"site_shift must be one of {ss.METHODS}, got {site_shift!r}")
        t = pd.Timestamp(when)
        t = t.tz_convert("UTC").tz_localize(None) if t.tzinfo is not None else t   # naive = UTC
        rng = np.random.default_rng(seed)
        blocks = -(-n // M_CAL)
        drv, note = self.drivers(t, blocks * M_CAL, rng)
        cond, z0 = self.cond(lat, lon, t, drv)
        x = spread.apply(self.cal, to_physical(self.raw(cond, rng)).reshape(blocks, M_CAL, -1))
        q = cb.table_quantiles(self.ctab, self.sp0, self.oro_g, np.array([lat], float), np.array([lon], float),
                               np.array([z0]), np.array([np.datetime64(t)]), M_CAL)[0]
        r = (aoa_di(self.aoa, cond) / float(self.aoa["thr"])).reshape(blocks, M_CAL)
        rb = np.median(r, 1)                              # shortcut: one r per block (forecast driver draws move DI a little); per-row weights if that matters
        out, ws = [], []
        for b in range(blocks):
            y, w = blend_block(x[b], q, rb[b], self.floor, self.end, self.col_band)
            out.append(y), ws.append(w)
        out = np.concatenate(out)[:n].astype(np.float32)
        dz = None if elevation is None else elevation - z0
        if dz:                                            # None or 0: no shift, the same numbers as without elevation
            out = ss.apply(out.astype(np.float64), dz, method).astype(np.float32)
        r_all = float(np.median(rb))
        flag = str(FLAGS[int(r_all > 1) + int(r_all > 1.5)])
        info = dict(lat=lat, lon=lon, time_utc=str(t), ground_m=z0, n=n, drivers=note, aoa_r=r_all, aoa=flag,
                    blend_w=dict(zip(self.bands, np.mean(ws, 0).round(3).tolist())),
                    elevation_m=elevation, grid_elevation_m=z0, dz_m=dz, heights_above="grid" if elevation is None else "site",
                    site_shift=method if dz else None)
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
    a = ap.parse_args(argv)
    from tempest.scoring.score import physical_names
    x, info = GlobalAtmosphere(a.bundle).sample(a.lat, a.lon, a.when, a.n, a.seed, elevation=a.elevation, site_shift=a.site_shift)
    print(json.dumps(info, indent=1))
    if a.out:
        np.savez(a.out, samples=x, names=np.array(physical_names()), info=json.dumps(info))
        print(f"wrote {a.out}: {x.shape}")


if __name__ == "__main__":
    main()
