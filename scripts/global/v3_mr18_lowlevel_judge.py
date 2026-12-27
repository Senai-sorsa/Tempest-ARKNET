"""mr.18: low-level judge at 2 / 10 / 30 / 100 / 200 m against surface stations and tall towers (judging only, never training).

    PY scripts/global/v3_mr18_lowlevel_judge.py truth --out data/kit/v3/mr18/truth_v1.npz
    PY scripts/global/v3_mr18_lowlevel_judge.py draw  --truth T.npz --pt NET.pt --ztrop TAB.npz --out data/kit/rebuild/ll_NAME.npz
    PY scripts/global/v3_mr18_lowlevel_judge.py score --truth T.npz --base ll_A.npz [--arm ll_B.npz] --out OUT.json

Case = site x calendar month x 3-h bin (reports within .75 h of 0, 3, .. 21 UTC; named by the solar hour it falls on). One year of 2019-21 per site and month (rotated), months with
6 or more of the 8 bins. The net draws 199 raw members for day 15; the truth is every report of that month in the bin. Each sensor is judged at its
own height: wind held at its 10 m value below 10 m and linear in u, v between model heights (the tool's form); T linear from
t2m (2 m) to T at 10 m, then between model heights.
Own-past reference: the site's own 2014-18 reports of the same month and bin (199 quantiles). It shows how good a
climatology fitted on the site itself is, so it is the practical ceiling for a net without site data.
Sites: GHCNh stations with role "judge" and land towers; all outside the locked places (tempest.geo.holdout.locked_mask).
Groups: land (stations, no sea cell next to them), coast (stations), tower (open ground), tower_forest (> 50 % closed or open
forest within 500 m in CGLS-LC100: low sensors stand in or just above the canopy), tower_coast.
Licences: GHCNh CC0; Tall Tower CC BY-NC 4.0 (judging only, D-20); CGLS-LC100 CC BY 4.0.
"""
import argparse
import csv
import glob
import io
import json
import os
import re
import sys
import time
import zipfile
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.dirname(os.path.abspath(__file__))]
from v3_s1217_judge import boot, crps_many, harm, hdist, peak  # noqa: E402

YEARS, PAST = (2019, 2020, 2021), (2014, 2015, 2016, 2017, 2018)
BANDS = (2, 10, 30, 100, 200)                                        # nominal sensor heights, m
W_RANGE = ((1, 0), (7, 15), (20, 45), (75, 135), (140, 260))         # wind sensor heights accepted per band ((1, 0) = none)
T_RANGE = ((1, 5), (8, 17), (20, 45), (75, 135), (140, 260))
BIN_H = np.arange(0, 24, 3, dtype=float)
DAY, NIGHT = (3, 4, 5), (7, 0, 1)                                    # bins 9, 12, 15 h and 21, 0, 3 h solar time
CALM = 1.5                                                           # m/s; US-type reports write anything under 3 kt as 0
MIN_N = 10                                                           # reports a case needs
MIN_BINS = 6                                                         # bins of the day a site and month needs (some stations skip a night report)
MH = np.array([10.0, 50.0, 100.0, 150.0, 200.0, 300.0])              # model heights kept by draw
NQ = 199
T0 = 273.15                                                          # T is stored minus T0 (float16 step .03 K)
OKQ = "('0','1','4','5')"                                            # GHCNh quality codes kept (null too); 2, 3, 6, 7 are flagged values
TT, GH = os.path.join(ROOT, "data/raw/tall_towers"), os.path.join(ROOT, "data/raw/ghcnh")
LC = os.path.join(ROOT, "data/raw/cgls_lc100/lc100_v301_2018_class.tif")


def phase(lon):
    """solar hour of a site's bin centres minus BIN_H (within 1.5 h): the bins sit on 0, 3, .. 21 UTC, when 3-hourly stations report"""
    return (np.asarray(lon, float) / 15.0 + 1.5) % 3 - 1.5


def solar_bin(t, lon):
    """UTC times, longitude -> bin index (BIN_H + phase(lon) = its solar hour), inside .75 h of the bin's UTC hour"""
    t = pd.DatetimeIndex(t)
    h = (t.hour + t.minute / 60.0).to_numpy(float)
    k = np.round(h / 3)
    b = np.round((3 * k + float(lon) / 15.0 - phase(lon)) / 3).astype(int) % 8
    return b, np.abs(h - 3 * k) <= .75


def case_time(year, month, b, lon):
    """UTC time on day 15 of a bin centre"""
    return pd.Timestamp(year, month, 15) + pd.Timedelta(hours=int(round((BIN_H[b] + phase(lon) - float(lon) / 15.0) % 24)) % 24)


def station_rows(a):
    """one GHCNh station -> (t, W (n, 5), T (n, 5) in K)"""
    sid, years = a
    import duckdb
    fs = [p for p in (f"{GH}/{y}/{sid}.parquet" for y in years) if os.path.exists(p)]
    if not fs:
        return None
    con = duckdb.connect(); con.execute("set threads=1")
    d = con.execute(f"""select try_cast("DATE" as timestamp) t,
        case when wind_speed_Quality_Code is null or cast(wind_speed_Quality_Code as varchar) in {OKQ} then try_cast(wind_speed as double) end w,
        case when temperature_Quality_Code is null or cast(temperature_Quality_Code as varchar) in {OKQ} then try_cast(temperature as double) end tc
        from read_parquet(?, union_by_name=true)""", [fs]).df()
    d = d[d.t.notna()].drop_duplicates("t")
    d = d[d.t.dt.year.isin(years)]
    w, tc = d.w.to_numpy(float, copy=True), d.tc.to_numpy(float, copy=True)
    w[~((w >= 0) & (w < 60))] = np.nan
    tc[~((tc > -90) & (tc < 60))] = np.nan
    W, T = np.full((len(d), 5), np.nan), np.full((len(d), 5), np.nan)
    W[:, 1], T[:, 0] = w, tc + T0
    return d.t.to_numpy(), W, T


def tower_sensors(names, years):
    """zip names -> {"w"|"T": [folder and height per band or None]}: the sensor nearest the nominal height, then most months"""
    n = {}
    for f in names:
        m = re.search(r"/((windagl|taagl)([\dp.]+)S\d+)/[^/]*_(\d{4})(\d\d)\.nc$", f)
        if m and int(m[4]) in years:
            k = ("w" if m[2] == "windagl" else "T", f.rsplit("/", 1)[0], float(m[3].replace("p", ".")))
            n[k] = n.get(k, 0) + 1
    out = {}
    for v, R in (("w", W_RANGE), ("T", T_RANGE)):
        out[v] = []
        for z, (lo, hi) in zip(BANDS, R):
            c = sorted((round(abs(np.log(h / z)), 3), -k, d, h) for (vv, d, h), k in n.items() if vv == v and lo <= h <= hi)
            out[v].append((c[0][2], c[0][3]) if c else None)
    return out


def tower_rows(a):
    """one mast -> (t, W, T, wind heights, T heights); on-the-hour samples of sub-hourly records, hourly records as they are"""
    path, years = a
    import h5py
    zf = zipfile.ZipFile(path); names = zf.namelist()
    sens = tower_sensors(names, YEARS)
    frames, hz = [], {"w": np.full(5, np.nan), "T": np.full(5, np.nan)}
    for v in ("w", "T"):
        for b, s in enumerate(sens[v]):
            if s is None:
                continue
            hz[v][b] = s[1]; col = s[0].rsplit("/", 1)[1]; ts, xs = [], []
            for f in names:
                if f.rsplit("/", 1)[0] != s[0] or not f.endswith(".nc") or int(f[-9:-5]) not in years:
                    continue
                with h5py.File(io.BytesIO(zf.read(f)), "r") as g:
                    x, hr = g[col][:].astype(float).ravel(), g["time"][:].astype(float)
                x[(x < 0) | (x > (75 if v == "w" else 340)) | ((x < 180) if v == "T" else False)] = np.nan
                if len(hr) > 1 and np.median(np.diff(hr)) < .9:
                    k = np.abs(hr - np.round(hr)) < .02 if (np.abs(hr - np.round(hr)) < .02).any() else np.r_[True, np.floor(hr[1:]) > np.floor(hr[:-1])]
                    x, hr = x[k], hr[k]
                ts.append(pd.Timestamp(int(f[-9:-5]), int(f[-5:-3]), 1) + pd.to_timedelta(np.round(hr * 60), unit="min")); xs.append(x)
            if ts:
                t = np.concatenate([i.to_numpy() for i in ts])
                q = pd.Series(np.concatenate(xs), index=t, name=f"{v}{b}")
                frames.append(q[~q.index.duplicated()])
    if not frames:
        return None
    d = pd.concat(frames, axis=1).sort_index()
    d = d.reindex(columns=[f"{v}{b}" for v in "wT" for b in range(5)]).dropna(how="all")
    x = d.to_numpy(float)
    return d.index.to_numpy(), x[:, :5], x[:, 5:], hz["w"], hz["T"]


def site_cases(t, W, T, lon, k):
    """reports of one site -> cases [(year, month, bin)], rows (case number, W, T), own-past quantiles (cases, 2, 5, NQ)"""
    t = pd.DatetimeIndex(t); b, ok = solar_bin(t, lon)
    ok &= np.isfinite(W).any(1) | np.isfinite(T).any(1)
    y, mo, q = t.year.to_numpy(), t.month.to_numpy(), (np.arange(NQ) + .5) / NQ
    cases, rows, past = [], [], []
    for m in range(1, 13):
        for s in range(3):                                           # the rotated year; the next one when it has too few reports
            yr = YEARS[(k + m + s) % 3]
            sel = [np.flatnonzero(ok & (y == yr) & (mo == m) & (b == j)) for j in range(8)]
            if sum(len(i) >= MIN_N for i in sel) >= MIN_BINS:
                break
        else:
            continue                                                 # the day cycle needs most of the day
        for j, i in enumerate(sel):
            if len(i) < MIN_N:
                continue
            p = np.flatnonzero(ok & (y <= PAST[-1]) & (mo == m) & (b == j))
            o = np.full((2, 5, NQ), np.nan, np.float32)
            for v, X in enumerate((W, T)):
                for z in range(5):
                    x = X[p, z]; x = x[np.isfinite(x)]
                    if len(x) >= 5 * MIN_N:
                        o[v, z] = np.quantile(x, q)
            rows.append((np.full(len(i), len(cases)), W[i], T[i])); past.append(o); cases.append((yr, m, j))
    if not cases:
        return None
    return cases, [np.concatenate(c) for c in zip(*rows)], np.stack(past)


def forest_share(lat, lon, half=5, path=LC):
    """share of CGLS-LC100 forest pixels (classes 111-126) within +-half pixels (100 m each) of a place"""
    import tifffile
    with tifffile.TiffFile(path) as f:
        p = f.pages[0]; H, W = p.shape[:2]
        dx, dy = p.tags["ModelPixelScaleTag"].value[:2]; tp = p.tags["ModelTiepointTag"].value
        i, j = int((tp[4] - lat) / dy), int((lon - tp[3]) / dx)
        if not (0 <= i < H and 0 <= j < W):
            return 0.0
        th, tw = (p.tilelength, p.tilewidth) if p.is_tiled else (p.rowsperstrip, W)
        n, got, cache = 0, 0, {}
        for a in range(max(i - half, 0), min(i + half + 1, H)):
            for c in range(max(j - half, 0), min(j + half + 1, W)):
                s = (a // th) * -(-W // tw) + c // tw
                if s not in cache:
                    f.filehandle.seek(p.dataoffsets[s])
                    d = p.decode(f.filehandle.read(p.databytecounts[s]), s)[0]
                    cache[s] = None if d is None else np.squeeze(d)
                if cache[s] is not None:
                    n += 1; got += 111 <= int(cache[s][a % th, c % tw]) <= 126
    return got / max(n, 1)


def etopo(lat, lon):
    import h5py
    import add_terrain_fine_feature as TF
    with h5py.File(TF.ETOPO, "r") as f:
        return [float(f["z"][int((a + 90) / TF.RES), int(((o + 180) % 360) / TF.RES)]) for a, o in zip(lat, lon)]


def fit_ids(path):
    """Stations that really have rows in the airport training file (it lists more ids than it uses)."""
    z = np.load(path); a = np.unique(z["airport_station"])
    return z["airport_ids"].astype(str)[a[a >= 0]]


def cmd_truth(a):
    from tempest.geo.holdout import locked_mask
    from tempest.geo.statics import statics
    if os.path.exists(a.out):
        raise SystemExit(f"{a.out} exists: never overwritten")
    yrs = PAST + YEARS
    st = pd.read_csv(f"{GH}/stations.csv", dtype={"id": str}); fit = getattr(a, "fit_rows", None)
    st = st[st.role == "judge" if not fit else (st.role == "fit") & st.id.isin(fit_ids(fit))].reset_index(drop=True)
    print(f"stations: {len(st)} {'judge' if not fit else 'TRAINING airports, for the learning check only'}", flush=True)
    no_z = ~(st.elev > -430)                                         # GHCNh writes -999.9 for no elevation
    st.loc[no_z, "elev"] = etopo(st.lat[no_z], st.lon[no_z]); print(f"elevation from ETOPO: {list(st.id[no_z])}", flush=True)
    miss = [f"{y}/{i}" for i in st.id for y in YEARS if not os.path.exists(f"{GH}/{y}/{i}.parquet")]
    print(f"stations {len(st)}, station years 2019-21 without a file: {len(miss)}", flush=True)
    key = lambda s: f"m0{s[1]}" if re.match(r"M\d ", s) else re.sub(r"[^a-z0-9]", "", s.lower())
    ix = {key(r["Name"]): r for r in csv.DictReader(open(f"{TT}/0-INDEX_public.csv", encoding="utf-8-sig"))}
    tw = []
    for p in sorted(glob.glob(f"{TT}/*.zip")) if not fit else ():
        n = os.path.basename(p)[:-4]; r = ix.get(re.sub(r"[^a-z0-9]", "", n.lower()))
        s = tower_sensors(zipfile.ZipFile(p).namelist(), YEARS)
        if any(s["w"]) or any(s["T"]):
            assert r is not None, f"{n}: not in the index"
            tw.append(dict(id=n, lat=float(r["Latitude"]), lon=float(r["Longitude"]), path=p))
    tw = pd.DataFrame(tw, columns=["id", "lat", "lon", "path"]); tw["elev"] = etopo(tw.lat, tw.lon)
    S = pd.concat([st.assign(kind="station")[["id", "lat", "lon", "elev", "kind"]], tw.assign(kind="tower")], ignore_index=True)
    S = S[~locked_mask(S.lat.to_numpy(), S.lon.to_numpy())].reset_index(drop=True)
    land = lambda da, do: statics(np.clip(S.lat.to_numpy() + da, -90, 90), S.lon.to_numpy() + do)["lsm"] >= .5
    sea_pt = ~land(0, 0); coast = np.any([~land(i, j) for i in (-.25, 0, .25) for j in (-.25, 0, .25)], 0)
    S["group"] = np.where(S.kind == "station", np.where(coast, "coast", "land"), np.where(coast, "tower_coast", "tower"))
    drop = (S.kind == "tower") & sea_pt                              # offshore and island masts
    print(f"towers at sea dropped: {sorted(S.id[drop])}", flush=True)
    S = S[~drop].reset_index(drop=True)
    assert S.elev.between(-430, 9000).all(), "a site has no usable elevation"
    S["forest"] = [forest_share(r.lat, r.lon) if r.kind == "tower" else 0.0 for r in S.itertuples()]
    S.loc[(S.group == "tower") & (S.forest > .5), "group"] = "tower_forest"
    if a.sites:
        S = pd.concat([g.head(a.sites) for _, g in S.groupby("group")], ignore_index=True)
    s_ix, t_ix = np.flatnonzero(S.kind == "station"), np.flatnonzero(S.kind == "tower"); R = {}
    with ProcessPoolExecutor(a.jobs) as ex:
        R.update(zip(s_ix, ex.map(station_rows, [(S.id[i], yrs) for i in s_ix])))
        R.update(zip(t_ix, ex.map(tower_rows, [(S.path[i], yrs) for i in t_ix])))
    C, oc, oW, oT, P, keep = [], [], [], [], [], []
    hW, hT = np.full((len(S), 5), np.nan), np.full((len(S), 5), np.nan)
    for i, r in enumerate(S.itertuples()):
        x = R[i]
        if x is None:
            continue
        hW[i], hT[i] = (x[3], x[4]) if len(x) == 5 else ([np.nan, 10, np.nan, np.nan, np.nan], [2, np.nan, np.nan, np.nan, np.nan])
        z = site_cases(x[0], x[1], x[2], r.lon, i)
        if z is None:
            continue
        keep.append(i)
        oc.append(z[1][0] + len(C)); oW.append(z[1][1]); oT.append(z[1][2] - T0)
        z[2][:, 1] -= T0; P.append(z[2])
        C += [(i, y, m, b, case_time(y, m, b, r.lon)) for y, m, b in z[0]]
    c = pd.DataFrame(C, columns=["site", "year", "month", "bin", "time"])
    assert c.year.between(2019, 2021).all() and pd.DatetimeIndex(c.time).year.max() <= 2022
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    np.savez_compressed(a.out, site_id=S.id.to_numpy(str), group=S.group.to_numpy(str), lat=S.lat.to_numpy(float), lon=S.lon.to_numpy(float),
                        elev=S.elev.to_numpy(float), forest=S.forest.to_numpy(float), hW=hW, hT=hT, site=c.site.to_numpy(), month=c.month.to_numpy(),
                        year=c.year.to_numpy(), bin=c.bin.to_numpy(), time=c.time.to_numpy("datetime64[m]"), obs_case=np.concatenate(oc).astype(np.int32),
                        obs_W=np.concatenate(oW).astype(np.float32), obs_T=np.concatenate(oT).astype(np.float32), past=np.concatenate(P).astype(np.float16))
    g = S.iloc[keep].groupby("group").size().to_dict()
    print(f"{len(keep)} sites {g}, {len(c)} cases, {sum(map(len, oc))} reports -> {a.out}")


def cmd_draw(a):
    from tempest.output.global_atmosphere import GlobalAtmosphere
    from tempest.scoring.score import physical_names
    import rebuild_bench as RB
    if os.path.exists(a.out):
        raise SystemExit(f"{a.out} exists: never overwritten")
    d = np.load(a.truth); s = d["site"]
    c = pd.DataFrame(dict(case=np.arange(len(s)), station=d["site_id"][s], lat=d["lat"][s], lon=d["lon"][s], elev=d["elev"][s], time_utc=pd.to_datetime(d["time"])))
    if a.limit:
        c = c.iloc[np.linspace(0, len(c) - 1, a.limit).astype(int)].reset_index(drop=True)
    if a.clim and not hasattr(RB, "swap_clim"):
        raise SystemExit("--clim needs rebuild_bench.swap_clim (record 0x90)")
    ga = GlobalAtmosphere(a.bundle)
    ga.ztab = dict(np.load(a.ztrop))
    if a.clim:
        RB.swap_clim(ga, a.clim)
    _, set_case = RB.pt_raw(ga, c, a.pt, False, False, None)
    ga.cal = None; ga.floor, ga.end = np.zeros_like(ga.floor), np.full_like(ga.end, 1e9)      # raw: no calibration, no blend
    names = physical_names()
    col = [names.index(f"{v}_{int(h)}") for v in "uvT" for h in MH] + [names.index("t2m")]
    x = np.empty((len(c), NQ, len(col)), np.float16); t0 = time.time()
    for i, r in enumerate(c.itertuples()):
        set_case(i, r)
        y, _ = ga.sample(r.lat, r.lon, r.time_utc, NQ, seed=int(r.case), elevation=float(r.elev))
        y = np.asarray(y[:, col], np.float64); y[:, 12:] -= T0; x[i] = y
        if i % 500 == 0:
            print(f"{i}/{len(c)} {time.time() - t0:.0f} s", flush=True)
    assert np.isfinite(x).all()
    np.savez(a.out, case=c.case.to_numpy(), x=x, n_truth=len(s), pt=os.path.basename(a.pt), truth=os.path.basename(a.truth))
    print(f"wrote {a.out}: {len(c)} cases, {(time.time() - t0) / len(c) * 1000:.0f} ms a case")


def at_wind(x, h):
    """members (n, 19) of draw -> speed at h m (10 m value below 10 m)"""
    j = int(np.clip(np.searchsorted(MH, h, side="right") - 1, 0, len(MH) - 2)); f = np.clip((h - MH[j]) / (MH[j + 1] - MH[j]), 0, 1)
    u, v = ((1 - f) * x[:, k + j] + f * x[:, k + j + 1] for k in (0, 6))
    return np.hypot(u, v)


def at_wind_most(x, h):
    """at_wind, with the surface-layer shape under 10 m from each member's own 2-10 m stability (B5-01, --most-safe 1)"""
    if h >= MH[0]:
        return at_wind(x, h)
    from tempest.eval.low_level_metrics import wind_below_10m
    return wind_below_10m(at_wind(x, MH[0]), x[:, 12] + T0, x[:, 18] + T0, h)


def at_temp(x, h):
    """members -> T (minus T0) at h m: t2m at 2 m, linear to the model heights"""
    z = np.r_[2.0, MH]; j = int(np.clip(np.searchsorted(z, h, side="right") - 1, 0, len(z) - 2)); f = np.clip((h - z[j]) / (z[j + 1] - z[j]), 0, 1)
    y = np.c_[x[:, 18], x[:, 12:18]]
    return (1 - f) * y[:, j] + f * y[:, j + 1]


def case_stats(d, x, cases, wind=at_wind):
    """per case, variable (wind, T) and band: n, CRPS sums (net, own past), means, calm and joint shares; x None = truth columns only"""
    n = len(cases); k = {q: np.full((n, 2, 5), np.nan) for q in ("n", "crps", "past", "obs", "mod", "crps_c")}
    k.update({q: np.full((n, 5), np.nan) for q in ("calm_o", "calm_m", "p95_o", "p95_m")})
    k.update({q: np.full(n, np.nan) for q in ("inv_o", "inv_m", "joint_o", "joint_m", "shear_o", "shear_m")})
    order = np.argsort(d["obs_case"], kind="stable"); oc = d["obs_case"][order]
    lo, hi = np.searchsorted(oc, cases), np.searchsorted(oc, cases, side="right")
    for i, c in enumerate(cases):
        r = order[lo[i]:hi[i]]; s = d["site"][c]; O = (d["obs_W"][r].astype(float), d["obs_T"][r].astype(float)); H = (d["hW"][s], d["hT"][s])
        xi = x[i].astype(np.float64); M = {}
        for v in (0, 1):
            for b in range(5):
                if not np.isfinite(H[v][b]):
                    continue
                y = O[v][:, b]; y = y[np.isfinite(y)]
                m = M[v, b] = (wind if v == 0 else at_temp)(xi, H[v][b])
                if len(y) < MIN_N:
                    continue
                k["n"][i, v, b], k["obs"][i, v, b], k["mod"][i, v, b], k["crps"][i, v, b] = len(y), y.mean(), m.mean(), crps_many(m, y).mean()
                p = d["past"][c, v, b].astype(float)
                if np.isfinite(p).all():                              # the own-past share is read on the same cases for both
                    k["past"][i, v, b], k["crps_c"][i, v, b] = crps_many(p, y).mean(), k["crps"][i, v, b]
                if v == 0:
                    k["calm_o"][i, b], k["calm_m"][i, b] = (y < CALM).mean(), (m < CALM).mean()
                    k["p95_o"][i, b], k["p95_m"][i, b] = np.quantile(y, .95), np.quantile(m, .95)
        tl = next((b for b in (0, 1) if np.isfinite(H[1][b])), None); th = next((b for b in (3, 2) if np.isfinite(H[1][b])), None)
        wl = next((b for b in (1, 2) if np.isfinite(H[0][b])), None)
        if tl is not None and th is not None:
            dt = O[1][:, th] - O[1][:, tl]; g = np.isfinite(dt)
            if g.sum() >= MIN_N:
                im = M[1, th] > M[1, tl]
                k["inv_o"][i], k["inv_m"][i] = (dt[g] > 0).mean(), im.mean()
                if wl is not None:
                    w = O[0][:, wl]; g &= np.isfinite(w)
                    if g.sum() >= MIN_N:
                        k["joint_o"][i], k["joint_m"][i] = ((dt[g] > 0) & (w[g] < CALM)).mean(), (im & (M[0, wl] < CALM)).mean()
        if np.isfinite(H[0][1]) and np.isfinite(H[0][3]):
            dw = O[0][:, 3] - O[0][:, 1]; dw = dw[np.isfinite(dw)]
            if len(dw) >= MIN_N:
                k["shear_o"][i], k["shear_m"][i] = dw.mean(), (M[0, 3] - M[0, 1]).mean()
    return k


def by_site(site, *v):
    """means per site over the cases where every column is finite -> arrays (sites, len(v))"""
    f = pd.DataFrame(dict(site=site, **{str(i): q for i, q in enumerate(v)})).dropna()
    return f.groupby("site").mean().to_numpy() if len(f) else np.zeros((0, len(v)))


def swing(site, mg, bins, obs, mod, ph):
    """per site and month group with MIN_BINS bins or more (ph = phase per case): first daily harmonic; -> per-site sums (net . obs, obs . obs) and mean harmonics"""
    f = pd.DataFrame(dict(s=site, g=mg, b=bins, o=obs, m=mod, p=ph)).dropna().groupby(["s", "g", "b"]).mean().reset_index()
    num, den, ho, hm = {}, {}, [], []
    for (s, _), q in f.groupby(["s", "g"]):
        if len(q) < MIN_BINS:
            continue
        h = BIN_H[q.b] + q.p.to_numpy(); ao, am = harm(h, q.o), harm(h, q.m)
        num[s] = num.get(s, 0) + ao @ am; den[s] = den.get(s, 0) + ao @ ao; ho.append(ao); hm.append(am)
    return np.array(list(num.values())), np.array(list(den.values())), (np.mean(ho, 0), np.mean(hm, 0)) if ho else None


def ratio(a, b, rng):
    p, lo, hi = boot(a, b, rng); return [round(float(q), 4) for q in (p, lo, hi)]


def read(d, k, cases, rng):
    """one net -> {group: {band: numbers}}"""
    site, bins = d["site"][cases], d["bin"][cases]; mg = (d["month"][cases] % 12) // 3; G = d["group"][site]; out = {}
    day, night = np.isin(bins, DAY), np.isin(bins, NIGHT)
    for g in np.unique(G):
        q = G == g; o = out[str(g)] = dict(sites=int(len(np.unique(site[q]))))
        for v, vn in ((0, "wind"), (1, "T")):
            for b, z in enumerate(BANDS):
                e = by_site(site[q], k["crps"][q, v, b], k["obs"][q, v, b], k["mod"][q, v, b])
                if len(e) < 2:
                    continue
                r = o[f"{vn}_{z}"] = dict(sites=len(e), crps=round(float(e[:, 0].mean()), 4), bias=round(float((e[:, 2] - e[:, 1]).mean()), 3), obs_mean=round(float(e[:, 1].mean()), 2))
                p = by_site(site[q], k["crps_c"][q, v, b], k["past"][q, v, b])
                if len(p) >= 2:
                    r["crps_over_own_past"] = ratio(p[:, 0], p[:, 1], rng)
                n, m, h = swing(site[q], mg[q], bins[q], k["obs"][q, v, b], k["mod"][q, v, b], phase(d["lon"][site[q]]))
                if h is not None and len(n) >= 2:
                    r["swing_share"] = ratio(n, m, rng); r["peak_h_obs_net"] = [round(peak(h[0]), 1), round(peak(h[1]), 1)]
                    r["peak_gap_h"] = round(hdist(peak(h[0]), peak(h[1])), 1); r["amp_obs_net"] = [round(float(np.hypot(*i)), 3) for i in h]
                if v == 0:
                    for nm, w in (("day", day), ("night", night)):
                        c = by_site(site[q & w], k["calm_o"][q & w, b], k["calm_m"][q & w, b])
                        if len(c) < 2:
                            continue
                        r[f"calm_{nm}_obs_net"] = [round(float(i), 4) for i in c.mean(0)]
                        miss = np.sort(np.maximum(c[:, 0] - c[:, 1], 0))[::-1]
                        if miss.sum() > 0:
                            r[f"calm_{nm}_missing_worst7"] = round(float(miss[:7].sum() / miss.sum()), 3)
                    c = by_site(site[q], k["p95_m"][q, b], k["p95_o"][q, b]); r["p95_net_over_obs"] = ratio(c[:, 0], c[:, 1], rng)
        for nm, w in (("day", day), ("night", night)):
            for s in ("inv", "joint", "shear"):
                c = by_site(site[q & w], k[f"{s}_o"][q & w], k[f"{s}_m"][q & w])
                if len(c) >= 2:
                    o[f"{s}_{nm}_obs_net"] = [round(float(i), 4) for i in c.mean(0)] + [len(c)]
    return out


def compare(d, A, B, cases, rng):
    """arm over base: CRPS change in % with a bootstrap range by site, per group and band"""
    site = d["site"][cases]; G = d["group"][site]; out = {}
    for g in np.unique(G):
        q = G == g; out[str(g)] = {}
        for v, vn in ((0, "wind"), (1, "T")):
            for b, z in enumerate(BANDS):
                e = by_site(site[q], B["crps"][q, v, b], A["crps"][q, v, b])
                if len(e) >= 2:
                    out[str(g)][f"{vn}_{z}"] = [round(100 * (i - 1), 2) for i in boot(e[:, 0], e[:, 1], rng)]
    return out


def cmd_score(a):
    if os.path.exists(a.out):
        raise SystemExit(f"{a.out} exists: never overwritten")
    d = dict(np.load(a.truth)); rep, K, first = dict(truth=os.path.basename(a.truth)), [], None
    for nm, p in (("base", a.base), ("arm", a.arm)):
        if not p:
            continue
        z = np.load(p); cases = z["case"]
        assert int(z["n_truth"]) == len(d["site"]) and str(z["truth"]) == os.path.basename(a.truth), f"{p}: drawn for another truth file"
        assert first is None or np.array_equal(first, cases), "base and arm hold different cases"
        first = cases; K.append(case_stats(d, z["x"], cases, at_wind_most if a.most_safe else at_wind))
        rep[nm] = dict(net=str(z["pt"]), read=read(d, K[-1], cases, np.random.default_rng(18)))
    if len(K) == 2:
        rep["arm_vs_base_crps_pct"] = compare(d, *K, first, np.random.default_rng(18))
    json.dump(rep, open(a.out, "w"), indent=1)
    for g, o in rep["arm" if a.arm else "base"]["read"].items():
        for b, r in o.items():
            if isinstance(r, dict):
                print(g, b, "crps", r["crps"], "own past x", r.get("crps_over_own_past", ["-"])[0], "swing", r.get("swing_share", ["-"])[0], "calm night obs/net", r.get("calm_night_obs_net", "-"))
    print("wrote", a.out)


def main():
    p = argparse.ArgumentParser(); s = p.add_subparsers(dest="cmd", required=True)
    t = s.add_parser("truth"); t.add_argument("--out", required=True); t.add_argument("--jobs", type=int, default=4); t.add_argument("--sites", type=int, default=0, help="smoke: first N sites per group"); t.add_argument("--fit-rows", help="mr.44: airport training file; reads its own stations instead of the judge sites (did the net learn what it was taught)")
    t = s.add_parser("draw"); t.add_argument("--truth", required=True); t.add_argument("--pt", required=True); t.add_argument("--ztrop", required=True); t.add_argument("--out", required=True)
    t.add_argument("--bundle", default=os.path.join(ROOT, "models", "global", "bundle_v3")); t.add_argument("--limit", type=int, default=0, help="smoke: N cases spread over the list")
    t.add_argument("--clim", help="B5-01, opt-in: climatology table for the clim_* inputs, as in rebuild_bench.py model --clim; default the bundle's")
    t = s.add_parser("score"); t.add_argument("--truth", required=True); t.add_argument("--base", required=True); t.add_argument("--arm"); t.add_argument("--out", required=True)
    t.add_argument("--most-safe", type=int, choices=(0, 1), default=0, help="B5-01: surface-layer wind shape under 10 m for both nets (0 = the 10 m value held)")
    a = p.parse_args()
    dict(truth=cmd_truth, draw=cmd_draw, score=cmd_score)[a.cmd](a)


if __name__ == "__main__":
    main()
