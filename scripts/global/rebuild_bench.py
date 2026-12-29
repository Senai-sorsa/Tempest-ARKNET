"""Local (laptop, 0 SU) bench for docs/plans/REBUILD_PLAN.md experiments. Log: docs/results/REBUILD_LOCAL_EXPERIMENTS.md.

Dev cases: the same 44 comparison stations (data/kit/global_stations.csv), IGRA soundings of 2022-23 (never 2024-26; 2025 is
no longer blind and is not used here). Fit on 2022, select on 2023. The old dev_cases.csv still holds 2024 rows (confirmation year, scored once, T39); new builds stop at 2023 (V3 s1.03).
  python scripts/global/rebuild_bench.py cases            -> data/kit/rebuild/dev_cases.csv (+ truth)
  python scripts/global/rebuild_bench.py model            -> data/kit/rebuild/dev_model.npz (bundle_v3, site elevation, 100 members)
Holdout places are never touched: the 44 stations are the comparison set, checked against configs/global_holdout.toml below."""
import argparse, os, re, sys, tomllib
import numpy as np, pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import earthgram_global as EG

OUT = os.path.join(ROOT, "data", "kit", "rebuild")
CASES = os.path.join(OUT, "dev_cases.csv")
YEARS = (2022, 2023)   # V3 s1.03: DEV only; 2024 is locked
SEL_YEARS = (2021,)   # T15 selection set (--tag sel): before DEV, never 2025/26
B5_YEARS = (2019, 2020, 2021)   # B5-lite (--tag b5): out-of-time check of a <= 2018 fine-tune; never DEV, never 2024-26
B5E_YEARS = (1995, 1996, 1997, 1998, 1999, 2000)   # 0x101 (--tag b5e): the b5 stations before the first training year of a --min-year 2001 pair
from tempest.output.site_shift import METHODS as SHIFTS
T40_SEED, T40_N = 1195, 40   # V3 s1.195 (--tag t40, opt-in): 40 new tropical stations drawn by this fixed seed, DEV years 2022-23 only


def case_files(tag):
    return (CASES, os.path.join(OUT, "dev_truth.npz")) if tag == "dev" else (os.path.join(OUT, f"{tag}_cases.csv"), os.path.join(OUT, f"{tag}_truth.npz"))


def check_not_holdout(st):
    h = tomllib.load(open(os.path.join(ROOT, "configs", "global_holdout.toml"), "rb"))
    assert not set(st.station) & set(h["igra"]), "a comparison station is a holdout IGRA site"
    from tempest.geo.holdout import locked_mask   # audit AUD-025: great-circle radius around sites AND held IGRA stations
    assert not locked_mask(st.lat, st.lon).any(), "a comparison station is within the locked holdout radius"
    for s in h["site"]:
        near = (abs(st.lat - s["lat"]) <= h["radius_deg"]) & (abs(((st.lon - s["lon"]) + 180) % 360 - 180) <= h["radius_deg"])
        assert not near.any(), f"a comparison station is within the holdout radius of {s['name']}"


GRU_VARS = ("u", "v", "T", "RH")


def gru_pick(year, ok, yr, per_year, rng):
    """Indices of the usable flights of one year, spread through it as cmd_cases does (per_year at most)."""
    idx = np.flatnonzero(ok & (year == yr))
    if not len(idx):
        return idx
    n = min(per_year, len(idx))
    return np.unique(idx[(np.linspace(0, len(idx), n, endpoint=False) + rng.integers(0, max(1, len(idx) // n))).astype(int) % len(idx)])


def gru_cases(a):
    """GR1 (opt-in, --tag gru): DEV 2022-23 GRUAN GDP flights (data/gruan_heights; RS41 before RS92, one case per station hour) at
    sites with an IGRA store point, truth = GRUAN u, v, T, RH (RH trusted aloft, unlike IGRA). Case hour = launch rounded to the
    hour. gruan_to_heights already skips holdout sites; checked again here. Never 2024-26."""
    import glob
    import gruan_pairs as GP
    from tempest.geo import global_store as gs
    from tempest.ingest.gruan_to_heights import load
    rng, pts, nh = np.random.default_rng(a.seed), gs.points(), len(EG.heights())
    rows, truth, seen = [], {v: [] for v in GRU_VARS}, set()
    gd = os.path.join(ROOT, "data", "gruan_heights")
    for f in sorted(glob.glob(os.path.join(gd, "RS41*.npz"))) + sorted(glob.glob(os.path.join(gd, "RS92*.npz"))):
        d = load(f)
        p = GP.site_point(d["wmo"], pts["igra"])
        if p < 0:
            continue
        t = pd.DatetimeIndex(np.asarray(d["time"], "datetime64[m]") + np.timedelta64(30, "m")).floor("h")
        ok = np.all([np.isfinite(d[v][:, :nh]).sum(1) >= 36 for v in EG.VARS], 0)
        for yr in (2022, 2023):
            for i in gru_pick(t.year.to_numpy(), ok, yr, a.per_year, rng):
                case = f"{pts['igra'][p]}|{t[i]:%Y-%m-%dT%H}"
                if case in seen:
                    continue
                seen.add(case)
                rows.append(dict(case=case, station=str(pts["igra"][p]), lat=float(np.ravel(d["lat"])[i] if np.ndim(d["lat"]) else d["lat"]),
                                 lon=float(np.ravel(d["lon"])[i] if np.ndim(d["lon"]) else d["lon"]),
                                 elev=float(np.ravel(d["elev"])[i] if np.ndim(d["elev"]) else d["elev"]), time_utc=f"{t[i]:%Y-%m-%d %H:00}", year=yr))
                for v in GRU_VARS:
                    truth[v].append(d[v][i, :nh])
    c = pd.DataFrame(rows)
    check_not_holdout(c)
    assert c.year.isin([2022, 2023]).all()
    fc, ft = case_files("gru")
    if os.path.exists(fc) or os.path.exists(ft):
        raise SystemExit(f"{fc} exists: never overwritten")
    c.to_csv(fc, index=False)
    np.savez_compressed(ft, case=c.case.to_numpy(str), **{v: np.asarray(truth[v], np.float32) for v in GRU_VARS})
    print(f"wrote {fc}: {len(c)} cases, {c.station.nunique()} stations, per year {c.year.value_counts().sort_index().to_dict()}")


def t40_stations(seed=T40_SEED, n=T40_N):
    """V3 s1.195: the j4_new_stations rule (docs/ideas/upper_levels_2026-12-22/scripts_flight): IGRA stations in no dev or b5 case,
    |lat| < 23, outside the locked places, >= 100 balloons of 2022-23 with u finite at > 95 % of the 0-18 km heights; n drawn by seed.
    -> DataFrame station, lat, lon (sorted by station)."""
    import glob
    from tempest.geo.holdout import locked_mask
    used = set(pd.read_csv(CASES).station) | set(pd.read_csv(os.path.join(OUT, "b5_cases.csv")).station)
    rows = []
    for f in sorted(glob.glob(os.path.join(ROOT, "data", "igra_heights", "*.npz"))):
        s = os.path.basename(f)[:-4]
        if s in used:
            continue
        d = dict(np.load(f))
        if not len(d["time"]):
            continue
        la, lo = float(np.ravel(d["lat"])[0]), float(np.ravel(d["lon"])[0])
        if abs(la) >= 23 or locked_mask(np.array([la]), np.array([lo])).any():
            continue
        y = d["time"].astype("M8[Y]").astype(int) + 1970; k = (y == 2022) | (y == 2023)
        if not k.any():
            continue
        h = d["heights"]; ok = (d["u"][k][:, (h >= 0) & (h <= 18000)] > -9000).mean(1) > .95
        if ok.sum() >= 100:
            rows.append(dict(station=s, lat=la, lon=lo))
    st = pd.DataFrame(rows)
    pick = np.sort(np.random.default_rng(seed).choice(len(st), min(n, len(st)), replace=False))
    return st.iloc[pick].reset_index(drop=True), len(st)


def cmd_cases(a):
    if a.tag == "gru":
        return gru_cases(a)
    assert a.tag not in ("cn", "arm", "armfit"), "cn / arm cases come from scripts/global/dp5_cloudnet_cases.py"
    rng = np.random.default_rng(a.seed)
    if a.tag == "t40":   # V3 s1.195, opt-in: new tropical stations (never the 44 dev stations or b5's)
        st, n_all = t40_stations(); print(f"t40: {len(st)} of {n_all} stations below 23 deg (seed {T40_SEED})")
    elif a.tag == "b5n":   # V3 mr.36, opt-in: 120 stations in no older case set, 2019-21; the list is written first (v3_mr36_newstations.py list)
        import json
        if not a.stations:
            raise SystemExit("--tag b5n needs --stations (the list of v3_mr36_newstations.py)")
        q = json.load(open(a.stations, encoding="utf-8"))
        assert not q["smoke"], "a smoke list makes no case set"
        st = pd.DataFrame(q["stations"])
    else:
        st = pd.read_csv(os.path.join(EG.KIT, "global_stations.csv"))
    check_not_holdout(st)
    rows, truth = [], {v: [] for v in EG.VARS}
    for r in st.itertuples():
        t, la, lo, el, p = EG.load_station(os.path.join(ROOT, "data", "igra_heights", r.station + ".npz"))
        k = EG.good(p)
        for yr in (YEARS if a.tag.startswith("dev") or a.tag == "t40" else B5_YEARS if a.tag in ("b5", "b5n") else B5E_YEARS if a.tag == "b5e" else SEL_YEARS):
            idx = np.flatnonzero(k & (t.year == yr))
            if len(idx) == 0:
                continue
            n = min(a.per_year, len(idx))
            take = idx[(np.linspace(0, len(idx), n, endpoint=False) + rng.integers(0, max(1, len(idx) // n))).astype(int) % len(idx)]
            for i in np.unique(take):
                rows.append(dict(case=f"{r.station}|{t[i]:%Y-%m-%dT%H}", station=r.station, lat=float(la[i]), lon=float(lo[i]),
                                 elev=float(el[i]), time_utc=f"{t[i]:%Y-%m-%d %H:00}", year=yr))
                for v in EG.VARS:
                    truth[v].append(p[v][i])
    c = pd.DataFrame(rows)
    if a.tag == "b5e":      # old rows carry their own coordinates: a moved station must not sit in a holdout circle, and no launch may reach 2001
        check_not_holdout(c)
        assert c.year.isin(B5E_YEARS).all() and (pd.to_datetime(c.time_utc).dt.year == c.year).all(), "b5e holds 1995-2000 only"
    assert c.year.isin(YEARS).all() if a.tag.startswith("dev") or a.tag == "t40" else (c.year <= 2021).all()   # V3 s1.03: no 2024 rows in a rebuilt bench
    os.makedirs(OUT, exist_ok=True)
    fc, ft = case_files(a.tag)
    if os.path.exists(fc) or os.path.exists(ft):   # V3 s1.03: the old dev bench (with its 2024 rows) is never overwritten either; use a new --tag
        raise SystemExit(f"{fc} exists: never overwritten")
    c.to_csv(fc, index=False)
    np.savez_compressed(ft, case=c.case.to_numpy(str), **{v: np.asarray(truth[v], np.float32) for v in EG.VARS})
    print(f"wrote {fc}: {len(c)} cases, {c.station.nunique()} stations, per year {c.year.value_counts().sort_index().to_dict()}")


OBS_SCEN = dict(pad=(10.0, 0.0), quad=(400.0, 0.0), sonde=(1e9, 0.67))   # RA77: observed up to this height (m), age (1 = ~3 h; 0.67 = 2 h)


def obs_case(y, i, scen, H):
    """RA77: case i's observed u / v / T profile (truth + instrument error + age error, seeded by case and scenario; the obs_draw
    error model of tempest/generator/train.py) -> {v: (nh,) values, NaN where unobserved}, age."""
    from tempest.generator.train import OBS_AGE_SD, OBS_SD
    ztop, age = OBS_SCEN[scen]
    rng = np.random.default_rng([i, list(OBS_SCEN).index(scen)])
    o = {}
    for v in EG.VARS:
        e = rng.normal(0, OBS_SD[v], len(H)) + age * rng.normal(0, OBS_AGE_SD[v])
        o[v] = np.where(np.asarray(H) <= ztop, y[v][i] + e, np.nan)
    return o, age


def obs_file_case(tab, case, H):
    """RA77r: a real 10 m observation row of a pairing CSV (case, u, v, T; ra77_asos_pairs.py) -> obs_case's form, or None if unpaired."""
    if case not in tab.index:
        return None
    o = {v: np.full(len(H), np.nan) for v in EG.VARS}
    for v in EG.VARS:
        o[v][0] = tab.at[case, v]
    return o, 0.0


DRAWN_FIRST_YEAR = 1991   # first year a daily index value may be drawn from (--drivers-drawn)
DRAWN_STREAM = 7341       # rng stream of the driver draws: apart from the noise stream, so a drawn bench keeps the noise of the observed one


def drawn_origin(t, lead):
    """Last month known when the case at time t is planned `lead` months ahead."""
    return pd.Timestamp(t).to_period("M").to_timestamp() - pd.DateOffset(months=lead)


def drawn_monthly(ga, t, lead, n, rng):
    """(n, 4) oni, wwv, qbo30, qbo50 at t, drawn from the ridge forecast law fitted on months <= t - lead (never the realised values)."""
    from tempest.ingest import index_forecast
    return index_forecast.draw(ga.table, drawn_origin(t, lead), lead, n, rng)[:, [0, 3, 1, 2]]


def drawn_daily(look, names, t, lead, n, rng):
    """(n, len(names)) daily index inputs, one past year per member at the same calendar day, all columns from that one year (their joint law).
    Years DRAWN_FIRST_YEAR .. last full year before the planning date. look(name, times) -> values; a year with a gap in any column is left out."""
    t = pd.Timestamp(t)
    years = np.arange(DRAWN_FIRST_YEAR, drawn_origin(t, lead).year)
    days = [t.replace(year=int(y), day=28 if (t.month, t.day) == (2, 29) else t.day) for y in years]
    bank = np.stack([np.asarray(look(k, pd.DatetimeIndex(days).to_numpy()), float) for k in names], 1)
    bank = bank[np.isfinite(bank).all(1)]
    if len(bank) < 10:
        raise ValueError(f"{t}: only {len(bank)} past years hold all of {names}")
    return bank[rng.integers(len(bank), size=n)]


def pt_raw(ga, c, pt, site_elev_input=False, ix_fill0=False, drawn=None):
    """D1b (2026-12-10): the --pt setup of cmd_model, shared with the opt-in runtime (tempest/output/stack_atmosphere.py).
    Replaces ga.raw with the local .pt generator and its extra inputs for the cases c -> (sampler, set_case); set_case(i, r) loads
    case i's extra inputs (r = c row) before ga.sample and returns True if a missing index day took 0 (ix_fill0)."""
    site_e = [0.0]
    import torch
    from tempest.calibrate import spread
    from tempest.generator.sample import Sampler
    smp = Sampler(pt)
    extra = smp.cond_names[len(ga.names):]   # T34: a model trained with the vx50 vortex input appends it after the bundle's columns
    from tempest.ingest.vortex import TABLES, lookup, parse
    assert smp.cond_names[:len(ga.names)] == ga.names, "the .pt inputs differ from the bundle's"
    cw = [n for n in extra if n.startswith("cw_")]      # T54: station wind-climatology columns (clim_global.wind_inputs)
    if cw:
        from tempest.geo import clim_global as cg
        cwtab = cg.load(os.path.join(ROOT, "models", "global", "clim_1deg_le2020.npz"))   # the table add_clim_wind_feature used
        cwv = cg.wind_inputs(cwtab, c.lat.to_numpy(), c.lon.to_numpy(), pd.to_datetime(c.time_utc).to_numpy(), cw)   # all cases at once
    of = [n for n in extra if n.startswith(("of_", "ofx_"))]   # I5: flow-frame orography (add_oro_flow_feature; ofx_ = permuted-wind control)
    if of:
        import add_oro_flow_feature as OF
        assert of in (OF.NAMES, OF.CONTROL_NAMES), of
        from tempest.geo import clim_global as cg
        oftab = cg.load(os.path.join(ROOT, "models", "global", "clim_1deg_le2020.npz"))
        ofv = OF.values(c.lat.to_numpy(), c.lon.to_numpy(), pd.to_datetime(c.time_utc).to_numpy(), oftab, control=of == OF.CONTROL_NAMES)
    if "eesc" in extra:                                 # I9: halogen load by date (add_eesc_feature, NOAA ODGI table)
        import add_eesc_feature as EE
        eev = EE.values(pd.to_datetime(c.time_utc).to_numpy())
        if EE.POL in extra:                             # I9b: EESC x polar spring weight, as add_eesc_feature --polar
            eev_pol = ((eev - 1500.0) * EE.polar_weight(c.lat.to_numpy(), pd.to_datetime(c.time_utc).to_numpy())).astype(np.float32)
    cc = [n for n in extra if n.startswith("cc_")]      # I4 v3: cloud / boundary-layer climatology (add_cloud_clim_feature)
    if cc:
        import add_cloud_clim_feature as CC
        assert cc == CC.CC_NAMES, cc
        ccv = CC.values(dict(np.load(os.path.join(ROOT, "models", "global", "cloud_clim_le2020.npz"))), c.lat.to_numpy(), c.lon.to_numpy(), pd.to_datetime(c.time_utc).to_numpy())
    st = [n for n in extra if n.startswith("st_")]      # V3 E7: 10-100 m shear-exponent / veer climatology (add_stability_clim_feature)
    if st:
        import add_stability_clim_feature as ST
        assert st == ST.ST_NAMES, st
        stv = ST.values(dict(np.load(os.path.join(ROOT, "models", "global", "stab_clim_le2020.npz"))), c.lat.to_numpy(), c.lon.to_numpy(), pd.to_datetime(c.time_utc).to_numpy())
    tf = [n for n in extra if n.startswith("tf_")]      # I5 v2: station-scale terrain from ETOPO 2022 30" (add_terrain_fine_feature)
    if tf:
        import add_terrain_fine_feature as TF
        assert tf == TF.TF_NAMES, tf
        tfv = TF.values(c.lat.to_numpy(), c.lon.to_numpy())
    tfd = [n for n in extra if n.startswith("tfd_")]    # I5d: directional slope (add_terrain_fine_feature TFD_NAMES)
    if tfd:
        import add_terrain_fine_feature as TF
        assert tfd in (TF.TFD_NAMES, TF.TFD25_NAMES, TF.TFD_NAMES + TF.TFD25_NAMES), tfd   # I5e: +-25 km scale (opt-in)
        tfdv = np.concatenate([TF.dir_values(c.lat.to_numpy(), c.lon.to_numpy(), k) for g, k in ((TF.TFD_NAMES, 8.0), (TF.TFD25_NAMES, 25.0)) if g[0] in tfd], 1)
    tfu = [n for n in extra if n.startswith("tfu_")]    # I5g: climatological wind x slope (add_terrain_fine_feature TFU_NAMES)
    if tfu:
        import add_terrain_fine_feature as TF
        from tempest.geo import clim_global as cg
        assert tfu == TF.TFU_NAMES, tfu
        tfuv = TF.upslope_values(c.lat.to_numpy(), c.lon.to_numpy(), pd.to_datetime(c.time_utc).to_numpy(), cg.load(os.path.join(ROOT, "models", "global", "clim_1deg_le2020.npz")))
    tfh = [n for n in extra if n.startswith("tfh_")]    # I5h: slope-tensor diagonal term + 25 km TPI (add_terrain_fine_feature TFH_NAMES)
    if tfh:
        import add_terrain_fine_feature as TF
        assert tfh == TF.TFH_NAMES, tfh
        tfhv = TF.hess_values(c.lat.to_numpy(), c.lon.to_numpy())
    ss = [n for n in extra if n.startswith("ss_")]      # GX-CS1: station balloon 0-1 km anomaly shape (add_station_shape_feature; bench = full bank)
    if ss:
        import add_station_shape_feature as SS
        assert ss == [n for n in SS.NAMES if n in ss], ss   # 0iu: an ordered subset (e.g. quantiles only) is allowed
        ssv = SS.values(c.station.astype(str).to_numpy(), pd.to_datetime(c.time_utc).to_numpy(), loo=False)[:, [SS.NAMES.index(n) for n in ss]]
    sty = [n for n in extra if n.startswith("sty_")]   # V3 s1.104a: sonde-type one-hot (add_sonde_type_feature; code carried forward past 2020)
    if sty:
        import add_sonde_type_feature as STY
        assert sty == STY.NAMES, sty
        styv = STY.values(c.station.astype(str).to_numpy(), pd.to_datetime(c.time_utc).to_numpy())
    ohl = [n for n in extra if n == "ohl1"]             # V3 s1.105: last year's ozone-hole area south of 50 S (add_ozone_hole_feature)
    if ohl:
        import add_ozone_hole_feature as OHL
        ot = pd.DatetimeIndex(pd.to_datetime(c.time_utc)); ok = np.asarray(ot.year <= 2023)   # the dev case set runs to 2024; 2024 rows are never scored (v3_e_score keeps 2022-23) and would need the 2023 hole: they take 0
        ohlv = np.zeros((len(c), 1), np.float32); ohlv[ok] = OHL.values(c.lat.to_numpy()[ok], ot[ok])
    i8 = [n for n in extra if n.startswith("i8b_")]    # V3 s1.33: leave-one-station-out neighbour climatology (add_i8b_loo_clim; own station left out, as in training)
    if i8:
        import add_i8b_loo_clim as I8
        assert i8 == I8.NAMES, i8
        i8v = I8.values(dict(np.load(I8.BANK)), c.lat.to_numpy(), c.lon.to_numpy(), pd.to_datetime(c.time_utc).to_numpy(), c.station.astype(str).to_numpy())[0]
    vtab = {n: TABLES[parse(n)[0]]() for n in extra if n not in i8 and n not in ss and n not in sty and n not in ohl and n not in cw and n not in of and n not in cc and n not in st and n not in tf and n not in tfd and n not in tfu and n not in tfh and n not in ("eesc", "eesc_pol") and not n.endswith("_nl") and not n.startswith(("sol_", "ple_"))}   # T37: any vortex / annular-mode columns (parse raises on unknown names)
    vx = np.zeros(len(extra), np.float32)               # this case's values, set in the loop below
    vdraw = [None]                                      # drawn = lead months, opt-in: rows -> (rows, columns of vtab) drawn daily indices
    vcol = [extra.index(n) for n in vtab]

    def vrows(k):
        m = np.broadcast_to(vx, (k, len(vx)))
        if vdraw[0] is not None:
            m = m.copy(); m[:, vcol] = vdraw[0](k)
        return m
    nl = [(len(ga.names) + j, ga.names.index(n[:-3])) for j, n in enumerate(extra) if n.endswith("_nl")]   # QBO1: copies of bundle inputs (add_dup_feature)
    sol = [len(ga.names) + j for j, n in enumerate(extra) if n.startswith("sol_")]   # GX14: solar columns from the bundle's own lat / doy / hour (add_solar_feature)
    if sol:
        import add_solar_feature as SOL
        sol_v2 = [extra[j - len(ga.names)] for j in sol] == SOL.NAMES_V2   # V3 s1.15: the column name says which night formula
        assert sol_v2 or [extra[j - len(ga.names)] for j in sol] == SOL.NAMES, extra
    ple = [len(ga.names) + j for j, n in enumerate(extra) if n.startswith("ple_")]   # GX19: PLE terrain columns from the bundle's own raw inputs (add_ple_feature)
    if ple:
        import json
        import add_ple_feature as PLE
        ple_e = json.loads(smp.ple_edges)
        assert [extra[j - len(ga.names)] for j in ple] == PLE.names_of(ple_e), extra
    if nl or sol or ple:
        smp0 = smp

        def smp(x):
            x = np.array(x)
            for j, i in nl:
                x[:, j] = x[:, i]
            if sol:
                x[:, sol] = SOL.from_cond(x, ga.names, night_v2=sol_v2)
            if ple:
                x[:, ple] = PLE.from_cond(x, ga.names, ple_e)
            return smp0(x)
    smp_obj = smp if isinstance(smp, Sampler) else smp0
    ga.raw = lambda cond, rng: (torch.manual_seed(int(rng.integers(2**31))),
                                smp(np.concatenate([cond, vrows(len(cond))], 1) if extra else cond))[1]
    if site_elev_input:
        es, raw0, site_e = ga.names.index("elev_site"), ga.raw, [0.0]
        ga.raw = lambda cond, rng: raw0(np.where(np.arange(cond.shape[1]) == es, np.float32(site_e[0]), cond), rng)

    def set_case(i, r):
        fill0 = False
        if extra:
            vx[:] = [0.0 if n.endswith("_nl") or n.startswith(("sol_", "ple_")) else cwv[i, cw.index(n)] if n in cw else ofv[i, of.index(n)] if n in of else eev[i] if n == "eesc" else eev_pol[i] if n == "eesc_pol" else ccv[i, cc.index(n)] if n in cc else stv[i, st.index(n)] if n in st else tfv[i, tf.index(n)] if n in tf else tfdv[i, tfd.index(n)] if n in tfd else tfuv[i, tfu.index(n)] if n in tfu else tfhv[i, tfh.index(n)] if n in tfh else ssv[i, ss.index(n)] if n in ss else styv[i, sty.index(n)] if n in sty else ohlv[i, 0] if n in ohl else i8v[i, i8.index(n)] if n in i8 else lookup(n, [r.lat], [r.time_utc], vtab[n])[0] for n in extra]
            if ix_fill0 and pd.Timestamp(r.time_utc).year >= 2024 and not np.isfinite(vx).all():
                vx[~np.isfinite(vx)] = 0.0   # GX-I17c: the index's 1991-2020 mean; 2024+ rows are never scored (DEV = 2022-23)
                fill0 = True
            assert np.isfinite(vx).all(), f"no vortex value for {r.time_utc}"
            if drawn and vtab:
                vdraw[0] = lambda k: drawn_daily(lambda n, tt: lookup(n, np.full(len(tt), float(r.lat)), tt, vtab[n]), list(vtab), r.time_utc, drawn,
                                                 k, np.random.default_rng([DRAWN_STREAM, 1, i]))
        if site_elev_input:
            site_e[0] = float(r.elev)
        return fill0
    return smp_obj, set_case


def swap_clim(ga, path):
    """V4 (0x87), opt-in: this climatology table (clim_global fit) instead of the bundle's, for the clim_* inputs, the blend and the surface
    pressure grid. The networks read scores on the served table's EOF coordinates, so a table with its own EOFs is refused."""
    from tempest.geo import clim_global
    from tempest.scoring import clim_blend as cb
    t = clim_global.load(path)
    for k in ["names"] + [f"{p}_{q}" for p in ("mu", "logvar") for q in ("eof", "mean", "scale", "m0_mean", "m0_scale", "m0_eof")]:
        if not np.array_equal(t[k], ga.ctab[k]):
            raise SystemExit(f"{path}: {k} differs from the bundle's table; refit on its coordinates (scripts/global/v3_mr14_clim.py)")
    ga.ctab = t
    ga.sp0, ga.oro_g = cb.grids(t)


ONI_MARK = re.compile(r"_onic(?=_|$)")     # D-30: the name of a bench run on the causal ONI


def oni_form(names):
    """D-30: the one ONI form of these benches; a base and an arm on different forms are refused. Climatology and Earth-GRAM files have none."""
    got = {}
    for n in names:
        with np.load(os.path.join(OUT, n + ".npz")) as z:
            got[n] = str(z["oni_form"]) if "oni_form" in z.files else "centred"
        if (got[n] == "causal") != bool(ONI_MARK.search(n)):
            raise SystemExit(f"{n}: the name and the file name different ONI forms (file: {got[n]})")
    if len(set(got.values())) > 1:
        raise SystemExit(f"mixed ONI forms, not a fair pair: {got}")
    return next(iter(got.values()))


def cmd_model(a):
    for k, v in dict(oni="centred", clim=None, site_shift=None, members=EG.M, drivers_drawn=None).items():   # callers with their own parser (rebuild_rh.py) lack the PC2 options
        vars(a).setdefault(k, v)
    from tempest.output.global_atmosphere import GlobalAtmosphere
    from tempest.scoring.score import physical_names
    c = pd.read_csv(case_files(a.tag)[0])
    n_fill0 = 0
    if (a.oni == "causal") != bool(ONI_MARK.search(a.model_out)):
        raise SystemExit(f"--oni {a.oni} with --model-out {a.model_out}: a causal bench carries _onic before the seed (NAME_onic_s101), a centred one never")
    dst = os.path.join(OUT, a.model_out + ".npz")
    if os.path.exists(dst):
        raise SystemExit(f"{dst} exists: never overwritten, pick another --model-out")
    ga = GlobalAtmosphere(a.bundle, **(dict(oni="causal") if a.oni == "causal" else {}))
    if a.ztrop:   # AUD-105 (0mg), opt-in: the ztrop_clim input from this tropopause table instead of the bundle's tropo_clim.npz
        ga.ztab = dict(np.load(a.ztrop))
    if a.clim:
        swap_clim(ga, a.clim)
    if a.pt:
        smp_obj, set_case = pt_raw(ga, c, a.pt, a.site_elev_input, a.ix_fill0, a.drivers_drawn)
        if a.qmc:   # V3 s1.100a, opt-in: Sobol noise, one scrambled set per block of M_CAL rows (Sampler.qmc_m, L3-37)
            from tempest.output.global_atmosphere import M_CAL
            smp_obj.qmc_m = M_CAL
    if a.raw:   # without --pt: v1.001's own ONNX graph raw (the fidelity check of the local mini model)
        ga.cal = None                                                        # audit AUD-067: skip calibration on this instance, not by patching spread.apply
        ga.floor, ga.end = np.zeros_like(ga.floor), np.full_like(ga.end, 1e9)   # blend weight 0 everywhere
    names = physical_names(); H = EG.heights()
    col = {v: [names.index(f"{v}_{int(h)}") for h in H] for v in EG.VARS}
    M = a.members
    out = {v: np.empty((len(c), M, len(H)), np.float32) for v in EG.VARS}
    if a.obs:   # RA77, opt-in: condition an obs_head model on a scenario's observed profile; only --obs-year rows are sampled, the rest NaN
        assert a.pt and a.obs_year in (2021, 2022, 2023), "--obs needs --pt and a DEV / selection year (never 2024-26)"
        assert getattr(smp_obj.members[0][0], "obs_head", None), "--obs needs a model trained with obs_cond"
        from tempest.generator.sample import PROFILE as SP
        zt = np.load(case_files(a.tag)[1]); assert list(zt["case"]) == c.case.tolist()
        yt = {v: zt[v].astype(float) for v in EG.VARS}
        assert 150 < np.nanmean(yt["T"]) < 320 and 150 < float(smp_obj.members[0][1]["tm"][SP.index("T") * len(H)]) < 320, "T must be K in truth and model"
        yr = pd.to_datetime(c.time_utc).dt.year.to_numpy()
        ftab = pd.read_csv(a.obs_file).set_index("case") if a.obs_file else None   # RA77r: real paired observations replace the synthetic draw
        assert ftab is None or a.obs == "pad", "--obs-file holds 10 m observations: use --obs pad"
        for v in EG.VARS:
            out[v][:] = np.nan
    for i, r in enumerate(c.itertuples()):
        if a.obs:
            if yr[i] != a.obs_year:
                continue
            oc = obs_file_case(ftab, r.case, H) if ftab is not None else obs_case(yt, i, a.obs, H)
            if oc is None:
                continue
            o, age = oc
            k = len(SP) * len(H)
            val, msk = np.full(k, np.nan), np.zeros(k)
            for v in EG.VARS:   # raw targets are height differences up from 10 m: an observed prefix gives exact differences
                j = SP.index(v) * len(H)
                ok = np.isfinite(o[v])
                pre = int(np.argmin(ok)) if not ok.all() else len(H)   # observed levels must be a prefix from the ground
                val[j:j + len(H)] = np.concatenate([o[v][:1], np.diff(o[v])])
                msk[j:j + pre] = 1.0
            smp_obj.obs = (val[None], msk[None], np.array([age])) + ((np.array(a.obs_sigma),) if a.obs_sigma else ())   # shortcut: obs heights are site AGL, the model's are grid AGL (dz = elev - grid ground ignored), fine for a rung-1 test
        if a.pt:
            n_fill0 += set_case(i, r)
        if a.drivers_drawn:   # own rng stream: the noise stays that of the observed-driver bench
            ga.drivers = lambda t, n, rng: (drawn_monthly(ga, t, a.drivers_drawn, n, np.random.default_rng([DRAWN_STREAM, 0, i])), f"drawn {a.drivers_drawn} months ahead")
        x, _ = ga.sample(r.lat, r.lon, r.time_utc, max(199, M), seed=i, elevation=float(r.elev), site_shift=a.site_shift)
        for v in EG.VARS:
            out[v][i] = x[:M, col[v]]
        if i % 200 == 0:
            print(f"{i}/{len(c)}", flush=True)
    if n_fill0:
        print(f"ix_fill0: {n_fill0} cases (years >= 2024) took index value 0 for a missing day", flush=True)
    np.savez_compressed(dst, case=c.case.to_numpy(str), **out, **(dict(oni_form=np.array("causal")) if a.oni == "causal" else {}))
    print(f"wrote {a.model_out}.npz")


def cmd_gram(a):
    """T36: Earth-GRAM 2016 (NCEP, M Monte Carlo profiles at station elevation + H) on the DEV cases -> OUT/dev_gram.npz, same layout as
    a model file so load_model("dev_gram") works. Only years <= 2023 are run; 2024 rows are NaN (the confirmation year stays untouched).
    --confirm (T39, run once): only the 2024 rows, into OUT/conf_gram.npz (2022-23 rows NaN); dev_gram.npz is not touched."""
    from concurrent.futures import ThreadPoolExecutor
    from b9_earthgram_run import COLS, run_case
    if a.gram24:  # Earth-GRAM 2024b (scripts/global/earthgram2024.py): DEV years only, never the 2024 confirmation rows
        return cmd_gram24(a)
    f = os.path.join(OUT, "conf_gram.npz" if a.confirm else "dev_gram.npz")
    if os.path.exists(f):
        raise SystemExit(f"{f} exists: never overwritten")
    c = pd.read_csv(CASES); H = EG.heights(); j = {k: i for i, k in enumerate(COLS)}
    yr = c.year.to_numpy()
    run = np.flatnonzero(yr == 2024 if a.confirm else yr <= 2023)[:a.limit or None]
    assert yr[run].max() <= 2024
    work = os.path.join(ROOT, "data", "earthgram", "runs", "rebuild_conf_ncep" if a.confirm else "rebuild_dev_ncep"); os.makedirs(work, exist_ok=True)
    with ThreadPoolExecutor(a.jobs) as ex:
        res = list(ex.map(lambda i: run_case(int(i), c.iloc[i], c.elev.iloc[i] + H, "ncep", EG.M, work), run))
    out = {v: np.full((len(c), EG.M, len(H)), np.nan, np.float32) for v in EG.VARS}
    for i, A in zip(run, res):
        for v, k in (("u", "EWpert"), ("v", "NSpert"), ("T", "Tpert")):
            out[v][i] = A[..., j[k]]
    if a.limit:
        f = f.replace(".npz", "_smoke.npz")
    np.savez_compressed(f, case=c.case.to_numpy(str), **out)
    print(f"wrote {f}: {len(run)} of {len(c)} cases run; median T {np.nanmedian(out['T']):.1f} K")


def cmd_gram24(a):
    """Earth-GRAM 2024b on the DEV cases (years <= 2023; --tag b5: the 2019-21 cases, OUT/b5_*) -> OUT/dev_gram24m.npz (MERRA-2) or dev_gram24n.npz (NCEP), the dev_gram layout."""
    from concurrent.futures import ThreadPoolExecutor
    from earthgram2024 import run_case24
    assert not a.confirm, "the 2024 confirmation year was scored once (T39): no 2024 rows for new GRAM runs"
    from earthgram2024 import SUITE
    assert a.tag in ("dev", "b5"), "--gram24 runs the dev or b5 cases only"
    g = "gram24" if SUITE == "2.1.1" else "gram26"          # EARTHGRAM_SUITE=2.2.0 (Earth-GRAM 2026) -> dev_gram26m.npz; default name unchanged
    f = os.path.join(OUT, f"{a.tag}_{g}{a.gram24[0]}{'_smoke' if a.limit else ''}.npz")
    if os.path.exists(f):
        raise SystemExit(f"{f} exists: never overwritten")
    c = pd.read_csv(case_files(a.tag)[0]); H = EG.heights(); yr = c.year.to_numpy()
    run = np.flatnonzero(yr <= 2023)[:a.limit or None]
    assert yr[run].max() <= 2023
    work = os.path.join(os.environ.get("EARTHGRAM_WORK") or os.path.join(ROOT, "data", "earthgram", "runs"), f"rebuild_{a.tag}_g{g[-2:]}{a.gram24[0]}"); os.makedirs(work, exist_ok=True)   # EARTHGRAM_WORK: outside the repo, whose temporary case files a cloud sync copies (30 MB each)
    def one(i):
        try:
            return run_case24(int(i), c.iloc[i], c.elev.iloc[i] + H, a.gram24, EG.M, work)
        except Exception as e:  # one bad case leaves NaN rows, not a dead 10-h run
            print(f"case {i} failed: {str(e)[:300]}", flush=True)
            return None
    with ThreadPoolExecutor(a.jobs) as ex:
        res = list(ex.map(one, run))
    print(f"{sum(r is None for r in res)} cases failed; NaN cells: " +
          ", ".join(f"{v} {int(sum(np.isnan(r[v]).sum() for r in res if r))}" for v in EG.VARS), flush=True)
    out = {v: np.full((len(c), EG.M, len(H)), np.nan, np.float32) for v in EG.VARS}
    for i, r in zip(run, res):
        if r is None:
            continue
        for v in EG.VARS:
            out[v][i] = r[v]
    np.savez_compressed(f, case=c.case.to_numpy(str), **out)
    print(f"wrote {f}: {len(run)} of {len(c)} cases run; median T {np.nanmedian(out['T']):.1f} K")


def load_model(name, c):
    z = np.load(os.path.join(OUT, name + ".npz")); assert list(z["case"]) == c.case.tolist()
    return {v: z[v].astype(float) for v in EG.VARS}


def load():
    """-> cases, truth {v: (n, 44)}, model {v: (n, M, 44)}, clim {v: (n, M, 44)} (station balloons 1991-2020)."""
    c = pd.read_csv(CASES)
    z = np.load(os.path.join(OUT, "dev_truth.npz")); assert list(z["case"]) == c.case.tolist()
    import wind_qc
    y = wind_qc.truth({v: z[v].astype(float) for v in EG.VARS}, years=c.year)   # E_WIND_QC=1, opt-in
    m = load_model("dev_model", c)
    f = os.path.join(OUT, "dev_clim.npz")
    if not os.path.exists(f):
        cb = EG.clim_bank(c, np.random.default_rng(1))
        np.savez_compressed(f, case=c.case.to_numpy(str), **cb)
    z = np.load(f); assert list(z["case"]) == c.case.tolist()
    cl = {v: z[v].astype(float) for v in EG.VARS}
    return c, y, m, cl


if __name__ == "__main__":
    _r = np.random.default_rng(0)
    assert gru_pick(np.array([2022] * 5 + [2023] * 3), np.array([1, 1, 0, 1, 1, 1, 1, 1], bool), 2022, 2, _r).tolist() in ([0, 3], [1, 4], [0, 4], [1, 3])
    assert gru_pick(np.array([2022, 2023]), np.array([False, True]), 2022, 5, _r).tolist() == []
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("cases", "model", "gram"))
    ap.add_argument("--per-year", type=int, default=12)
    ap.add_argument("--tag", default="dev", choices=("dev", "dev2", "sel", "b5", "gru", "cn", "arm", "armfit", "t40", "t41", "b5n", "b5e"), help="b5e = 0x101 the b5 stations in 1995-2000, only for nets trained with --min-year 2001; b5n = V3 mr.36 120 new stations 2019-21 (--stations); t40 = V3 s1.195 40 new tropical stations 2022-23 (t40_stations); armfit = DP4 ARM SGP lidar 2016-21 fit set (dp5_cloudnet_cases.py --armfit); case set: dev = 2022-24 bench (default; built before V3, never rebuilt); dev2 = 2022-23 rebuild (V3 s1.03); sel = 2021 T15 checkpoint-selection set; b5 = 2019-21 out-of-time set; gru = DEV 2022-23 GRUAN flights, GRUAN truth (GR1); cn = DP5 Cloudnet lidar sites 2022-23 (model only; cases from dp5_cloudnet_cases.py); arm = DP3 ARM SGP lidar 2022-23 (dp5_cloudnet_cases.py --arm)")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--stations", help="cases --tag b5n: station list (v3_mr36_newstations.py list)")
    ap.add_argument("--bundle", default=os.path.join(ROOT, "models", "global", "bundle_v3"))
    ap.add_argument("--model-out", default="dev_model")
    ap.add_argument("--pt", help="local .pt generator instead of the bundle's ONNX graph (T1/T2 ablations)")
    ap.add_argument("--raw", action="store_true", help="skip the spread calibration and the climatology blend (with or without --pt)")
    ap.add_argument("--site-elev-input", action="store_true", help="H1b, opt-in, with --pt: the model input elev_site = the station elevation (default: grid ground, as the runtime)")
    ap.add_argument("--obs", choices=tuple(OBS_SCEN), help="RA77, model with --pt: condition on this scenario's observed truth profile (obs_head models)")
    ap.add_argument("--obs-file", help="RA77r, with --obs pad: CSV of real 10 m observations (case, u, v, T; scripts/global/ra77_asos_pairs.py); unpaired cases stay NaN")
    ap.add_argument("--obs-sigma", type=lambda s: [float(x) for x in s.split(",")], help="RA77g, with --obs: obs-error multiplier fed to a sigma-aware obs head (obs_sigma_range models; default 1); RA77h: comma list u,v,T,RH for a per-variable head")
    ap.add_argument("--obs-year", type=int, default=2022, help="RA77: the only year sampled with --obs (2021-2023; 2024-26 refused)")
    ap.add_argument("--qmc", action="store_true", help="V3 s1.100a, opt-in, model with --pt: Sobol QMC noise (Sampler.qmc_m = M_CAL); default the usual torch.randn")
    ap.add_argument("--ix-fill0", action="store_true", help="GX-I17c, opt-in, model with --pt: a missing daily index (BoM RMM ends 2024-02-24) -> 0 (its 1991-2020 mean), case years >= 2024 only; DEV 2022-23 rows unchanged")
    ap.add_argument("--clim", help="V4 (0x87), opt-in, model: climatology table for the clim_* inputs and the blend, on the bundle table's EOF coordinates; default the bundle's")
    ap.add_argument("--ztrop", help="AUD-105, opt-in, model: tropopause table (tempest.geo.tropo_clim fit output) for the ztrop_clim input; default the bundle's")
    ap.add_argument("--site-shift", choices=SHIFTS, help="PC2 M1, opt-in, model: grid -> station height shift (tempest.output.site_shift.METHODS); default its DEFAULT")
    ap.add_argument("--oni", choices=("centred", "causal"), default="centred", help="D-30, opt-in, model: causal = the last ONI season complete before the month, for clean and V4 scoring; --model-out must then carry _onic")
    ap.add_argument("--members", type=int, default=EG.M, help="PC2, opt-in, model: members kept per case (default 100, the scorers' size; 1000 for v3_s2_score.py split-half)")
    ap.add_argument("--drivers-drawn", type=int, metavar="LEAD", help="PC2 Goal 1 headline column, opt-in, model with --pt: monthly drivers from their forecast law LEAD months ahead, daily indices from past years; default observed")
    ap.add_argument("--jobs", type=int, default=2, help="gram: parallel GRAM processes")
    ap.add_argument("--confirm", action="store_true", help="gram: the 2024 confirmation rows only -> conf_gram.npz (T39, once)")
    ap.add_argument("--gram24", choices=("merra2", "ncep"), help="gram: Earth-GRAM 2024b instead of 2016 -> dev_gram24m/n.npz (DEV years only)")
    ap.add_argument("--limit", type=int, default=0, help="gram: run only the first N DEV cases (smoke test, writes dev_gram_smoke.npz)")
    a = ap.parse_args()
    if a.members < 2 or (a.members != EG.M and a.obs):
        ap.error("--members must be >= 2 and does not combine with --obs")
    if a.drivers_drawn is not None and not (1 <= a.drivers_drawn <= 60 and a.pt):
        ap.error("--drivers-drawn needs --pt and a lead of 1 .. 60 months")
    from tempest import runinfo     # V3 0wi: run record; outputs unchanged
    with runinfo.record("bench_" + a.cmd, os.path.join(OUT, a.model_out + ".npz") if a.cmd == "model" else None,
                        inputs=(a.pt, a.ztrop, a.obs_file, a.clim), tag=a.tag, model_out=a.model_out if a.cmd == "model" else None):
        {"cases": cmd_cases, "model": cmd_model, "gram": cmd_gram}[a.cmd](a)
