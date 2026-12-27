"""T59a: balloon fine-tune dataset. One row per balloon_pairs sounding (IGRA, already matched to the store's one hour per day
within +-1 h), with cond rebuilt exactly as tempest.generator.build_global builds it at that (store day, point), plus the
vf50 / ad vortex columns when the base dataset has them. Target = the store's ERA5 profile plus the balloon - ERA5 departure
of u, v, T interpolated along height (constant below the lowest observed height, fading to 0 over the 2 km above the highest),
so no ERA5 / balloon seam enters the vertical structure; RH and t2m / sp / rh2m stay ERA5. Years <= --last-year only.

Self-check (always run): at the soundings whose (point, hour) is also a base-dataset row, the rebuilt cond and the ERA5-only
target must equal the base dataset's. Never overwrites.

    python scripts/global/build_balloon_ft.py --base data/train/rebuild_g4v3_1M_vfad.npz --out data/train/rebuild_balloon_ft.npz
"""
import argparse
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from tempest.generator import features as feat  # noqa: E402
from tempest.generator.build_global import CLIM_INPUTS, SFC_INPUTS, STATICS, sfc_inputs, sp0_grid, targets  # noqa: E402
from tempest.geo import global_store as gs  # noqa: E402
from tempest.ingest import indices  # noqa: E402
from tempest.profiles.to_heights import HEIGHTS, PROFILE  # noqa: E402

MAX_DEP = {"u": 30.0, "v": 30.0, "T": 15.0, "RH": 50.0}    # |balloon - ERA5| above this is treated as a bad report (RH: %, H5d opt-in via --vars)


def max_h_per_var(spec, default=None):
    """H5e: "RH:5000,T:8000" -> {"RH": 5000.0, "T": 8000.0}; variables not named keep `default` (the --max-h value)."""
    out = {}
    for part in filter(None, (spec or "").split(",")):
        v, h = part.split(":")
        if v not in MAX_DEP:
            raise SystemExit(f"--max-h-var: unknown variable {v!r}")
        out[v] = float(h)
    return lambda v: out.get(v, default)


def st_elev(pts, points, igra_dir=os.path.join(ROOT, "data", "igra_heights")):
    """H1b: (n_points,) float, NaN off-station; the IGRA station elevation (m) at each balloon point.
    shortcut: one median elevation per station (relocations ignored), upgrade to per-sounding elev if Δz matters past ~50 m."""
    e = np.full(len(pts["lat"]), np.nan)
    for p in points:
        z = np.load(os.path.join(igra_dir, f"{pts['igra'][p]}.npz"))["elev"]
        e[p] = np.nanmedian(np.where(z > -500, z, np.nan))          # IGRA missing = -9999 / -998.8
    assert np.isfinite(e[points]).all(), "station without an elevation"
    return e


def to_grid_agl(obs, dz):
    """AUD-E2: (n, 44) balloon values on heights above the station, (n,) dz = station elev - grid orography (m) ->
    the same values on heights above the grid orography (as the ERA5 profile): value at grid height g = balloon at g - dz.
    Grid heights below the station (g < dz) become NaN; blend() then holds the lowest departure."""
    h = np.asarray(HEIGHTS, float)
    out = np.full(obs.shape, np.nan)
    for i in range(len(obs)):
        ok = np.isfinite(obs[i])
        if ok.sum() < 2:
            out[i] = obs[i] if dz[i] == 0 else np.nan
            continue
        g = h - dz[i]
        inside = (g >= h[ok].min()) & (g <= h[ok].max())
        out[i, inside] = np.interp(g[inside], h[ok], obs[i, ok])
    return out


def blend(era, obs, fade_m=2000.0):
    """(n, 44) ERA5 and balloon values of one variable -> ERA5 + height-interpolated departure (see module doc)."""
    h = np.asarray(HEIGHTS, float)
    out = era.astype(np.float64).copy()
    for i in range(len(era)):
        ok = np.isfinite(obs[i]) & np.isfinite(era[i])   # audit S6-003: an ERA5 NaN (above the store top) spread through np.interp into valid heights
        if not ok.any():
            continue
        d = np.interp(h, h[ok], (obs[i] - era[i])[ok])
        out[i] += d * np.clip(1.0 - (h - h[ok].max()) / fade_m, 0.0, 1.0)
    return out.astype(np.float32)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--base", required=True, help="the training dataset whose layout (cond_names) the rows copy")
    ap.add_argument("--out", required=True)
    ap.add_argument("--pairs", default="data/train/balloon_pairs.npz")
    ap.add_argument("--clim", default="data/pack_home/x/results_G4_v3_generator_global_v3_20261130/models/global/clim_2deg.npz", help="the table the base dataset was built with")
    ap.add_argument("--ztrop", default="data/pack_home/x/results_G4_v3_generator_global_v3_20261130/models/global/tropo_clim.npz")
    ap.add_argument("--koppen", default="data/pack_home/x/results_G4_v3_generator_global_v3_20261130/models/global/koppen.npz")
    ap.add_argument("--indices", default="data/raw/indices")
    ap.add_argument("--store", default=gs.STORE)
    ap.add_argument("--last-year", type=int, default=2021)
    ap.add_argument("--min-low", type=int, default=2, help="keep a sounding only if u, v and T each have this many valid values at <= 1 km")
    ap.add_argument("--vars", default="u,v,T", help="which balloon departures enter the target (others stay ERA5); H5d opt-in: add RH")
    ap.add_argument("--max-h", type=float, default=None, help="use balloon values only up to this height (m); the departure then fades to 0 over the next 2 km")
    ap.add_argument("--max-h-var", default=None, help="H5e, opt-in: per-variable height caps, e.g. RH:5000 (others use --max-h)")
    ap.add_argument("--true-elev", action="store_true", help="H1b, opt-in: elev_site = the IGRA station elevation (data/igra_heights/<id>.npz elev) "
                    "instead of the grid orography, so elev_site - elev_grid is the true station offset; default unchanged")
    ap.add_argument("--agl-frame", action="store_true", help="AUD-E2, opt-in: move balloon heights (above the IGRA station) to heights above "
                    "the grid orography before the departure, using the IGRA station elevation; default unchanged")
    ap.add_argument("--wind-qc", action="store_true", help="wind_qc.py, opt-in: soundings whose 10 m wind (> 60 m/s) the levels at 50-200 m do not support "
                    "lose u and v at 10-200 m; default unchanged")
    ap.add_argument("--wind-gap-fill", default=None, help="wind_gap_fill.py, opt-in (iss.54): file of balloon_wind_gaps.py; u and v at 100-300 m that were only a "
                    "straight line between two reported winds get the bend of ERA5; default unchanged")
    a = ap.parse_args(argv)
    if a.wind_gap_fill and a.agl_frame:
        raise SystemExit("--wind-gap-fill works in the balloon's own frame; not together with --agl-frame")
    if a.last_year > 2021:
        raise SystemExit("T59a fine-tune data stops at 2021 (2022-23 = generator DEV)")
    if os.path.exists(a.out):
        raise SystemExit(f"{a.out} exists: never overwritten")

    base = np.load(a.base, mmap_mode="r")
    names = [str(x) for x in base["cond_names"]]
    vort = [n for n in names if n in ("vf50", "ad")]
    if names[:len(names) - len(vort)] != list(feat.BASE_FEATURES) + STATICS + ["ztrop_clim"] + CLIM_INPUTS + SFC_INPUTS:
        raise SystemExit(f"{a.base}: cond_names are not the g4 V3 layout (+ vf50 / ad); this builder rebuilds only that layout")
    if str(base["rh_target"]) != "dpd" or len(base["held_igra"]):
        raise SystemExit("base must be a dpd build without held-out IGRA sites")
    feat.set_active(names[:len(names) - len(vort)])   # as build_global: features() returns the whole active list

    pr = np.load(a.pairs)
    yr = pr["time"].astype("datetime64[Y]").astype(int) + 1970
    seen = np.unique(np.asarray(base["row_point"]))
    keep = (yr <= a.last_year) & np.isin(pr["point"], seen)
    low = np.asarray(HEIGHTS) <= 1000
    for v in ("u", "v", "T"):
        keep &= np.isfinite(pr["obs"][:, PROFILE.index(v)][:, low]).sum(1) >= a.min_low
    print(f"{keep.sum():,} of {len(keep):,} soundings kept (<= {a.last_year}, training points, >= {a.min_low} low u/v/T values)", flush=True)

    pts = gs.points(a.store)
    site = st_elev(pts, np.unique(pr["point"][keep])) if a.true_elev else None
    z_st = (site if site is not None else st_elev(pts, np.unique(pr["point"][keep]))) if a.agl_frame else None
    from tempest.geo.statics import statics
    from tempest.geo.tropo_clim import lookup as ztrop_lookup
    from tempest.geo.clim_global import inputs as clim_inputs
    from tempest.geo import koppen
    st_all = statics(pts["lat"], pts["lon"])
    tab, ctab = dict(np.load(a.ztrop)), dict(np.load(a.clim))
    sp0 = sp0_grid(ctab, pts["lat"], pts["lon"], st_all["oro_m"])
    kop = koppen.lookup(dict(np.load(a.koppen)), pts["lat"], pts["lon"]).astype(np.int16)
    tbl = indices.load(a.indices)

    cap = max_h_per_var(a.max_h_var, a.max_h)
    month = pr["time"].astype("datetime64[M]").astype(str)
    parts = []
    if a.wind_qc:
        import wind_qc
        n_bad = 0
    if a.wind_gap_fill:
        import wind_gap_fill
        gaps, n_fill = wind_gap_fill.load(a.wind_gap_fill, pr["point"], pr["time"]), 0
    for name in sorted(set(month[keep])):
        sel = np.flatnonzero(keep & (month == name))
        m = gs.month(name, a.store)
        day = np.searchsorted(m["valid_time"].astype("datetime64[h]"), pr["time"][sel])
        assert (m["valid_time"].astype("datetime64[h]")[day] == pr["time"][sel]).all(), f"{name}: pair time not a store hour"
        p_all = pr["point"][sel]
        up, inv = np.unique(p_all, return_inverse=True)
        prof, rh2m = gs.profiles(m, pts, up, oro_m=st_all["oro_m"][up])
        era = {k: v[day, inv] for k, v in prof.items()}
        mix = dict(era)
        obs = pr["obs"][sel]
        if a.wind_qc:                                # 10-200 m, not only 10 m: those levels are interpolated from the faulty report, and blend() would carry 50 m down to 10 m
            iu, iv, h_ = PROFILE.index("u"), PROFILE.index("v"), np.asarray(HEIGHTS, float)[:pr["obs"].shape[2]]
            bad = wind_qc.flag(obs[:, iu], obs[:, iv], h_); obs = obs.copy(); n_bad += int(bad.sum())
            for q in (iu, iv):
                obs[np.ix_(bad, [q], h_ <= wind_qc.HI)] = np.nan
        for v in a.vars.split(","):
            o = obs[:, PROFILE.index(v)].astype(np.float64)
            if a.wind_gap_fill and v in ("u", "v"):
                o, k = wind_gap_fill.fill(o, era[v], *(gaps[q][sel] for q in ("lo", "hi", "gap")), HEIGHTS, gaps["heights"])
                n_fill += k
            if z_st is not None:
                o = to_grid_agl(o, z_st[p_all] - st_all["oro_m"][p_all])
            o[np.abs(o - era[v]) > MAX_DEP[v]] = np.nan
            if cap(v) is not None:
                o[:, np.asarray(HEIGHTS) > cap(v)] = np.nan
            mix[v] = blend(era[v], o)
            if v == "RH":                            # H5d: the blended RH (%) must stay a valid RH before targets() turns it into dpd
                mix[v] = np.clip(mix[v], 0.0, 100.0)
        t2m, sp = m["t2m"][day, p_all], m["sp"][day, p_all]
        tgt, tops = targets(mix, rh2m[day, inv], t2m, sp)
        tgt_era, _ = targets(era, rh2m[day, inv], t2m, sp)
        tt = pd.DatetimeIndex(m["valid_time"][day])
        lat, lon = pts["lat"][p_all], pts["lon"][p_all]
        sh = (tt.hour.to_numpy() + lon / 15.0) % 24
        oni, qbo30, qbo50, wwv = indices.at(tbl, tt).T
        extra = {k: st_all[k][p_all] for k in STATICS}
        extra["ztrop_clim"] = ztrop_lookup(tab, lat, lon, tt.month.to_numpy())
        extra.update(zip(CLIM_INPUTS, clim_inputs(ctab, lat, lon, tt.to_numpy()).T))
        extra.update(zip(SFC_INPUTS, sfc_inputs(ctab, lat, lon, tt.to_numpy(), st_all["oro_m"][p_all], sp0).T))
        cond = feat.features(lat, lon, st_all["oro_m"][p_all] if site is None else site[p_all], st_all["oro_m"][p_all], tt.dayofyear.to_numpy(), sh, tt.year.to_numpy(),
                             oni, wwv, qbo30, qbo50, **indices.feature_extras(feat.BASE_FEATURES, tbl, None, tt), **extra)
        parts.append(dict(cond=cond.astype(np.float32), target=tgt, target_era=tgt_era, year=tt.year.to_numpy().astype(np.int16),
                          fill_top_idx=tops, row_point=p_all.astype(np.int32), row_time=tt.to_numpy().astype("datetime64[h]"),
                          row_group=kop[p_all]))
        if name.endswith("-12"):
            print(f"{name}: {sum(len(q['year']) for q in parts):,} rows", flush=True)
    if a.wind_qc:
        print(f"wind filter: {n_bad} soundings without their wind at 10-200 m", flush=True)
    if a.wind_gap_fill:
        print(f"wind gaps: {n_fill:,} u and v values at 100-300 m got the bend of ERA5", flush=True)
    out = {k: np.concatenate([q[k] for q in parts]) for k in parts[0]}
    if vort:
        from tempest.ingest.vortex import TABLES, lookup
        lat = out["cond"][:, names.index("lat")]
        out["cond"] = np.concatenate([out["cond"]] + [np.nan_to_num(lookup(n, lat, out["row_time"], TABLES[n]()), nan=0.0)[:, None] for n in vort], 1)   # as the vfad build: days before the table = 0 (anomaly mean)

    # self-check against the base dataset at shared (point, hour) rows
    bkey = pd.MultiIndex.from_arrays([np.asarray(base["row_point"]), np.asarray(base["row_time"])])
    pos = bkey.get_indexer(pd.MultiIndex.from_arrays([out["row_point"], out["row_time"]]))
    mi = np.flatnonzero(pos >= 0)
    order = np.argsort(pos[mi])
    mi, bi = mi[order], pos[mi][order]
    bc, bt = np.asarray(base["cond"][bi]), np.asarray(base["target"][bi])
    dc = np.abs(out["cond"][mi] - bc).max(0)
    if site is not None:                         # H1b: elev_site differs from the base on purpose; the base must have elev_site == elev_grid
        es, eg = names.index("elev_site"), names.index("elev_grid")
        assert np.abs(bc[:, es] - bc[:, eg]).max() <= 1e-3, "base rows have elev_site != elev_grid"
        print(f"true elev: |elev_site - elev_grid| median {np.median(np.abs(out['cond'][:, es] - out['cond'][:, eg])):.0f} m, max {np.abs(out['cond'][:, es] - out['cond'][:, eg]).max():.0f} m", flush=True)
        dc[es] = 0.0
    dt = np.abs(out["target_era"][mi] - bt).max()
    print(f"self-check on {len(mi):,} shared rows: max |cond diff| {dc.max():.2e} ({names[int(dc.argmax())]}), max |ERA5 target diff| {dt:.2e}", flush=True)
    if len(mi) < 100 or not (dc.max() <= 1e-3 and dt <= 1e-3):   # NaN fails too
        raise SystemExit("self-check failed: rebuilt rows do not match the base dataset; nothing written")
    ok = np.isfinite(out["target"]).all(1) & np.isfinite(out["cond"]).all(1)
    print(f"dropping {(~ok).sum():,} rows with missing values", flush=True)
    del out["target_era"]
    with open(a.out, "wb") as fh:
        np.savez(fh, **{k: v[ok] for k, v in out.items()}, cond_names=np.array(names), target_names=base["target_names"],
                 rh_target=np.array("dpd"), held_igra=np.array([], np.int32), group_kind=base["group_kind"],
                 correction=np.array(f"T59: ERA5 + balloon {a.vars} departure (height-interpolated, max_h {a.max_h}{', per var ' + a.max_h_var if a.max_h_var else ''}), IGRA soundings at training points"
                                     + (", elev_site = IGRA station elevation (H1b)" if site is not None else "")
                                     + (", balloon heights moved to the grid-orography frame (AUD-E2)" if z_st is not None else "")
                                     + (", wind gaps at 100-300 m filled with the bend of ERA5 (iss.54)" if a.wind_gap_fill else "")))
    print(f"wrote {a.out}: {ok.sum():,} rows, {len(names)} inputs", flush=True)


if __name__ == "__main__":
    main()
