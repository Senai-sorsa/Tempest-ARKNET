"""DP5 (docs/plans/DATA_PHASE_PLAN.md): Cloudnet Doppler-lidar wind truth 2022-23 as a bench case set (--tag cn).

Builds data/kit/rebuild/cn_cases.csv + cn_truth.npz in the dev layout (44 HEIGHTS AGL; u / v from the lidar mean within
+-WIN min of 00 / 12 UTC, only 0-2 km and only inside the lidar's range; T / RH NaN), plus cn_clim.npz: the climatology bank
of the nearest IGRA station (<= MAXKM, 1991-2020 balloons, EG.clim_bank), NaN where none is near.
Then: rebuild_bench.py model --pt models/rebuild/ra78h_tz1k.pt --raw --tag cn --model-out cn_ra78h_tz1k ; this script --score.
Locks: files are filtered to 2022-23 by name (DEV years); sites inside a holdout radius and holdout IGRA stations are skipped.
  python -u scripts/global/dp5_cloudnet_cases.py [--per-year 40] [--score cn_ra78h_tz1k]
DP3 (opt-in --arm): the same build / score on the ARM SGP Doppler lidar (dlprofwind4news, heights AGL) -> arm_cases.csv etc.,
tag arm; one site, so the score CI uses day blocks instead of site blocks. Files are filtered to 2022-23 by name."""
import argparse, glob, os, sys, tomllib, warnings
import numpy as np, pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import earthgram_global as EG

WIND = os.path.join(ROOT, "data", "raw", "cloudnet", "wind")
ARM = os.path.join(ROOT, "data", "raw", "arm_sgp", "sgpdlprofwind4newsC1.c1")
FIT_YEARS = (2016, 2017, 2018, 2019, 2020, 2021)   # DP4 fit set: lidar years before DEV; never 2022+
OUT = os.path.join(ROOT, "data", "kit", "rebuild")
WIN, ZTOP, MAXKM, MINFILES = 35, 2000.0, 200.0, 100
BANDS = {"0-1": (90, 1000), "1-2": (1001, 2000)}


WMAX = 150.0   # m/s; anything larger is a fill value, not wind


def holdout():
    h = tomllib.load(open(os.path.join(ROOT, "configs", "global_holdout.toml"), "rb"))
    from tempest.geo.holdout import locked_mask   # audit AUD-026: also the great-circle radius around held IGRA stations
    return h, lambda la, lo: bool(locked_mask(la, lo)) or any(abs(la - s["lat"]) <= h["radius_deg"] and abs(((lo - s["lon"]) + 180) % 360 - 180) <= h["radius_deg"] for s in h["site"])


def igra_sites():
    rows = []
    for ln in open(os.path.join(ROOT, "data", "raw", "igra_meta", "igra2-station-list.txt"), encoding="latin-1"):
        sid = ln[:11]
        if os.path.exists(os.path.join(ROOT, "data", "igra_heights", sid + ".npz")):
            rows.append((sid, float(ln[12:20]), float(ln[21:30]), float(ln[31:37])))
    return pd.DataFrame(rows, columns=["id", "lat", "lon", "elev"]).drop_duplicates("id")


def km(la1, lo1, la2, lo2):
    p = np.radians
    a = np.sin(p(la2 - la1) / 2) ** 2 + np.cos(p(la1)) * np.cos(p(la2)) * np.sin(p(lo2 - lo1) / 2) ** 2
    return 2 * 6371.0 * np.arcsin(np.sqrt(a))


def profile_at(ds, hour, alt, H):
    """mean lidar u / v within +-WIN min of hour (same file / day), on H (AGL) up to ZTOP; NaN outside the lidar range."""
    t = pd.DatetimeIndex(ds["time"].values)
    k = np.abs((t.hour * 60 + t.minute + t.second / 60.0) - hour * 60) <= WIN
    if k.sum() < 2:
        return None
    z = ds["height"].values.astype(float) - alt
    out = {}
    for v, n in (("u", "uwind"), ("v", "vwind")):
        x = ds[n].values[k].astype(float)
        x[~(np.abs(x) < WMAX)] = np.nan   # undecoded netCDF fill (9.97e36) seen in 2 Warsaw cases
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)
            m = np.where(np.isfinite(x).sum(0) >= 2, np.nanmean(x, 0), np.nan)
        ok = np.isfinite(m)
        if ok.sum() < 3:
            return None
        y = np.interp(H, z[ok], m[ok], left=np.nan, right=np.nan)
        y[(H > ZTOP) | (H < z[ok].min()) | (H > z[ok].max())] = np.nan
        out[v] = y
    return out


def build(a):
    import xarray as xr
    H = EG.heights()
    h, near = holdout()
    ig = igra_sites()
    ig = ig[~ig.id.isin(h["igra"])]
    rng = np.random.default_rng(a.seed)
    rows, truth = [], {v: [] for v in EG.VARS}
    pre = "armfit" if a.armfit else "arm" if a.arm else "cn"
    yrs = FIT_YEARS if a.armfit else (2022, 2023)
    ymd = (lambda f: os.path.basename(f).split(".")[2]) if a.arm else (lambda f: os.path.basename(f)[:10].replace("-", ""))
    for d in ([ARM] if a.arm else sorted(glob.glob(os.path.join(WIND, "*")))):
        site = "sgp_lamont" if a.arm else os.path.basename(d)
        fs = sorted(f for f in glob.glob(os.path.join(d, "*.nc")) if int(ymd(f)[:4]) in yrs)   # DEV years only (armfit: <= 2021), by name
        if len(fs) < MINFILES:
            print(f"{site}: {len(fs)} files, skipped"); continue
        with xr.open_dataset(fs[0]) as ds:
            la, lo, alt = (float(ds.lat), float(ds.lon), float(ds.alt)) if a.arm else (float(ds.latitude), float(ds.longitude), float(ds.altitude))
        if near(la, lo):
            print(f"{site}: inside a holdout radius, skipped"); continue
        dk = km(la, lo, ig.lat.to_numpy(), ig.lon.to_numpy()); j = int(np.argmin(dk))
        ref, refkm = (ig.id.iloc[j], dk[j]) if dk[j] <= MAXKM else ("", np.nan)
        n_site = 0
        for yr in yrs:
            fy = [f for f in fs if ymd(f).startswith(str(yr))]
            if not fy:
                continue
            cand = [(f, hr) for f in fy for hr in (0, 12)]
            take = rng.permutation(len(cand))
            got = 0
            for i in take:
                if got >= a.per_year:
                    break
                f, hr = cand[i]
                with xr.open_dataset(f) as ds:
                    p = profile_at(ds.rename(u="uwind", v="vwind"), hr, 0.0, H) if a.arm else profile_at(ds, hr, alt, H)   # ARM heights are AGL
                if p is None:
                    continue
                day = (lambda x: f"{x[:4]}-{x[4:6]}-{x[6:8]}")(ymd(f))
                rows.append(dict(case=f"{pre}_{site}|{day}T{hr:02d}", station=ref, site=site, lat=la, lon=lo, elev=alt,
                                 time_utc=f"{day} {hr:02d}:00", year=yr, ref_km=refkm))
                for v in EG.VARS:
                    truth[v].append(p[v] if v in p else np.full(len(H), np.nan))
                got += 1
            n_site += got
        print(f"{site}: lat {la:.2f} lon {lo:.2f} alt {alt:.0f} m, {n_site} cases, clim ref {ref or '-'} {refkm:.0f} km", flush=True)
    c = pd.DataFrame(rows).sort_values("case").reset_index(drop=True)
    order = np.argsort(pd.DataFrame(rows).case.to_numpy(), kind="stable")
    assert c.year.isin(yrs).all() and (c.year <= 2021).all() if a.armfit else c.year.isin((2022, 2023)).all()
    fc, ft, fcl = (os.path.join(a.out, f"{pre}_{k}") for k in ("cases.csv", "truth.npz", "clim.npz"))
    for f in (fc, ft, fcl):
        if os.path.exists(f):
            raise SystemExit(f"{f} exists: never overwritten")
    c.to_csv(fc, index=False)
    np.savez_compressed(ft, case=c.case.to_numpy(str), **{v: np.asarray(truth[v], np.float32)[order] for v in EG.VARS})
    cr = c[c.station != ""].reset_index()
    cb = EG.clim_bank(cr.assign(station=cr.station), np.random.default_rng(1))
    full = {v: np.full((len(c), EG.M, len(H)), np.nan, np.float32) for v in EG.VARS}
    for v in EG.VARS:
        full[v][cr["index"].to_numpy()] = cb[v]
    np.savez_compressed(fcl, case=c.case.to_numpy(str), **full)
    print(f"wrote {fc}: {len(c)} cases, {c.site.nunique()} sites, {(c.station != '').mean():.0%} with a clim ref")


def score(a):
    H = EG.heights()
    pre = "arm" if a.arm else "cn"
    c = pd.read_csv(os.path.join(a.out, f"{pre}_cases.csv"), keep_default_na=False)
    z = np.load(os.path.join(a.out, f"{pre}_truth.npz")); assert list(z["case"]) == c.case.tolist()
    m = np.load(os.path.join(a.out, a.score + ".npz")); assert list(m["case"]) == c.case.tolist()
    cl = np.load(os.path.join(a.out, f"{pre}_clim.npz")); assert list(cl["case"]) == c.case.tolist()
    rng = np.random.default_rng(0)
    sites = c.site.to_numpy() if c.site.nunique() > 1 else c.time_utc.str[:10].to_numpy()   # one site: day blocks
    us = np.unique(sites)
    if a.drop_sites:   # opt-in: leave out sites with a known truth fault (e.g. lidar heading offset, DP5 dig 0gn)
        us = np.array([s_ for s_ in us if s_ not in a.drop_sites.split(",")])
    for v in ("u", "v"):
        for b, (lo_, hi_) in BANDS.items():
            hk = (H >= lo_) & (H <= hi_)
            y = z[v][:, hk].astype(float)
            y[~(np.abs(y) < WMAX)] = np.nan   # cn_truth.npz built before the fill mask; never overwritten, so mask at load
            cm, cc = EG.crps(m[v][:, :, hk].astype(float), y), EG.crps(cl[v][:, :, hk].astype(float), y)
            ok = np.isfinite(cm) & np.isfinite(cc)
            ok &= np.isin(sites, us)[:, None]
            sm = np.array([np.nansum(np.where(ok, cm, np.nan)[sites == s]) for s in us])
            sc = np.array([np.nansum(np.where(ok, cc, np.nan)[sites == s]) for s in us])
            bt = []
            for _ in range(2000):
                k = rng.integers(0, len(us), len(us))
                bt.append(sm[k].sum() / sc[k].sum())
            r = sm.sum() / sc.sum()
            lo95, hi95 = np.percentile(bt, [2.5, 97.5])
            per = "  ".join(f"{s}:{x / y:.2f}" for s, x, y in zip(us, sm, sc) if y > 0) if c.site.nunique() > 1 else f"{len(us)} day blocks"
            print(f"{v} {b} km: Tempest/clim CRPS {r:.3f} [{lo95:.3f},{hi95:.3f}]  n={ok.sum()} pairs  | {per}", flush=True)


def selfcheck():
    assert abs(km(0, 0, 0, 1) - 111.19) < 0.1
    import xarray as xr
    t = pd.date_range("2022-01-01 11:30", periods=7, freq="10min")
    ds = xr.Dataset({"uwind": (("time", "height"), np.tile(np.arange(5.0), (7, 1))), "vwind": (("time", "height"), np.ones((7, 5)))},
                    coords=dict(time=t, height=np.array([600.0, 700, 900, 1500, 2600])))
    H = EG.heights()
    p = profile_at(ds, 12, 500.0, H)
    j = list(H).index(1000.0)
    assert abs(p["u"][j] - 3.0) < 1e-9 and np.isnan(p["u"][list(H).index(50.0)]) and np.isnan(p["u"][H > ZTOP]).all()
    assert profile_at(ds, 0, 500.0, H) is None
    ds["uwind"].values[3, 3] = 9.969209968386869e36   # one fill sample must be dropped, not averaged in
    assert abs(profile_at(ds, 12, 500.0, H)["u"][j] - 3.0) < 1e-9
    print("selfcheck ok")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--per-year", type=int, default=40)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--arm", action="store_true", help="DP3: ARM SGP lidar instead of Cloudnet (writes / scores arm_*)")
    ap.add_argument("--armfit", action="store_true", help="DP4: ARM SGP lidar cases in FIT_YEARS (<= 2021, fit set) -> armfit_* (tag armfit)")
    ap.add_argument("--score", help="model npz name in --out (e.g. cn_ra78h_tz1k): print Tempest / clim CRPS ratios")
    ap.add_argument("--drop-sites", default="", help="with --score: comma list of sites left out (default none)")
    a = ap.parse_args()
    a.arm = a.arm or a.armfit
    selfcheck()
    score(a) if a.score else build(a)
