"""CMP Mode F inputs for any DEV-bench year (from scratchpad rk2_modef.py, --src gfs path): GFS deterministic profile at each case
(data/raw/dl_gfs_gram_d3, 13 levels, bilinear, runtime conversion), then the residual mu / sd of the shipped bundles, run through the
GlobalForecast ONNX sessions exactly as GlobalForecast.correct (moment-matched members; rep_sd not added: the bundles carry none).
  v1: models/global/modeF_v1 -> mu1, sd1;  v2: models/global/modeF_v2 -> mu2, sd2.
Self-check (--year 2023): must reproduce final_combo/mf_shipped (v1) and mf_mf2r_rec_ens2 (v2) mu / sd (max abs < 1e-3) and fc.
-> data/kit/cmp/mf_fc_{year}.npz: idx (dev_cases row), lead, fc (n,176), mu1, sd1, mu2, sd2. Never overwritten.
  python scripts/global/cmp_modef_fc.py ROOT --year 2023|2024 [--limit N]"""
import os, re, sys
R = sys.argv[1]; os.chdir(R); sys.path.insert(0, R)
import numpy as np, pandas as pd, eccodes
from tempest.forecast import modeF_global as mf
from tempest.forecast.modeF_global_eval import lead_bin_index
from tempest.geo import global_store as gs
from tempest.geo.statics import statics
from tempest.output.global_forecast import GlobalForecast
from tempest.profiles.to_heights import HEIGHTS, PROFILE
M, NH, D = 100, len(HEIGHTS), mf.D
LIM = int(sys.argv[sys.argv.index("--limit") + 1]) if "--limit" in sys.argv else None
SRC = "gfs"    # gfs: the GFS file GRAM-UF uses, cut to the 13 training levels
assert SRC in ("hres", "gfs"), SRC
LEV13 = [1000, 925, 850, 700, 600, 500, 400, 300, 250, 200, 150, 100, 50]
DIR = {"hres": "data/raw/dl_hres_cases_d3", "gfs": "data/raw/dl_gfs_gram_d3"}[SRC]
YEAR = int(sys.argv[sys.argv.index("--year") + 1])
assert YEAR in (2023, 2024), "DEV bench years with GFS files; 2022 has none"
OUT = f"data/kit/cmp/mf_fc_{YEAR}{'_smoke' if LIM else ''}.npz"


def read_grib(path):
    f = {}; geo = None
    with open(path, "rb") as fh:
        while (h := eccodes.codes_grib_new_from_file(fh)) is not None:
            try:
                g = tuple(eccodes.codes_get(h, k) for k in ("Ni", "Nj", "iDirectionIncrementInDegrees", "jDirectionIncrementInDegrees",
                                                             "latitudeOfFirstGridPointInDegrees", "longitudeOfFirstGridPointInDegrees"))
                assert geo is None or g == geo, path; geo = g
                n, lt, lev = (eccodes.codes_get(h, k) for k in ("shortName", "typeOfLevel", "level"))
                f[(n, lev) if lt == "isobaricInhPa" else n] = eccodes.codes_get_values(h).reshape(g[1], g[0])
            finally:
                eccodes.codes_release(h)
    return f, geo


def bilinear(a, geo, lat, lon):
    """a (Nj, Ni), grid N->S from lat0, lon0 eastward, global in lon -> values at (lat, lon)."""
    ni, nj, di, dj, la0, lo0 = geo
    assert la0 == 90.0 and abs(ni * di - 360) < 1e-6, geo
    y = (la0 - np.asarray(lat, float)) / dj; x = ((np.asarray(lon, float) - lo0) % 360) / di
    j0 = np.clip(np.floor(y).astype(int), 0, nj - 2); wy = np.clip(y - j0, 0, 1)
    i0 = np.floor(x).astype(int) % ni; i1 = (i0 + 1) % ni; wx = x - np.floor(x)
    return ((1 - wy) * ((1 - wx) * a[j0, i0] + wx * a[j0, i1]) + wy * ((1 - wx) * a[j0 + 1, i0] + wx * a[j0 + 1, i1]))


def selfcheck():
    geo = (900, 451, 0.4, 0.4, 90.0, 180.0)
    lat_g = 90 - 0.4 * np.arange(451)[:, None]; lon_g = (180 + 0.4 * np.arange(900))[None, :] % 360
    a = 3 * lat_g + np.cos(np.radians(lon_g)) * 0 + 0 * lon_g
    assert np.allclose(bilinear(a, geo, [10.2, -33.3], [5.0, 359.9]), [30.6, -99.9])
    b = np.broadcast_to(np.radians(lon_g) * 0 + (lon_g % 360 < 180), a.shape).astype(float)
    assert np.isclose(bilinear(b, geo, [0.0], [180.0])[0], 0.0) and np.isclose(bilinear(b, geo, [0.0], [179.8])[0], 0.5)
    print("selfcheck ok")


def main():
    if os.path.exists(OUT):
        raise SystemExit(f"{OUT} exists: never overwritten")
    gfs_ = [GlobalForecast("models/global/modeF_v1"), GlobalForecast("models/global/modeF_v2")]
    assert all(g.rep_sd is None and not g.mix for g in gfs_)
    c = pd.read_csv("data/kit/rebuild/dev_cases.csv")
    t = pd.to_datetime(c.time_utc).dt.strftime("%Y%m%d%H").to_numpy()
    pat = re.compile(rf"^{SRC}_(\d{{10}})_f(\d{{3}})_valid(\d{{10}})\.grib2$")
    files = sorted(f for f in os.listdir(DIR) if pat.match(f) and pat.match(f).group(3).startswith(str(YEAR)))
    jobs = [(f, int(pat.match(f).group(2)), np.flatnonzero((t == pat.match(f).group(3)) & (c.year.to_numpy() == YEAR))) for f in files]
    jobs = [j for j in jobs if len(j[2])][:LIM or None]
    print(len(jobs), "files,", sum(len(j[2]) for j in jobs), "case-leads", flush=True)
    keep = {k: [] for k in ("idx", "lead", "fc", "mu1", "sd1", "mu2", "sd2")}
    for f, lead, idx in jobs:
        g, geo = read_grib(os.path.join(DIR, f))
        lat, lon = c.lat.to_numpy()[idx], c.lon.to_numpy()[idx]
        lev = np.array(sorted({k[1] for k in g if isinstance(k, tuple)} & set(LEV13) if SRC == "gfs" else {k[1] for k in g if isinstance(k, tuple)}), float)
        assert SRC == "hres" or len(lev) == 13, lev
        col = lambda n: np.stack([bilinear(g[(n, int(l))], geo, lat, lon) for l in lev])[None]          # (1, L, P)
        tt = col("t")
        r = gs.q_to_rh(col("q"), tt, lev[None, :, None], mixed=False) if SRC == "hres" else np.clip(col("r"), 0, None)   # hres_month default; GFS serves RH
        one = lambda n: bilinear(g[n], geo, lat, lon)[None]
        oro = statics(lat, lon)["oro_m"].astype(float)
        m = mf.levels_to_store(lev, col("u"), col("v"), tt, r, col("gh") * 9.80665,
                               dict(u10=one("10u"), v10=one("10v"), t2m=one("2t"), sp=np.full((1, len(idx)), np.nan)), oro)
        p, _ = gs.profiles(m, dict(lat=lat, lon=lon), np.arange(len(idx)), slice(0, 1), oro_m=oro)
        fc = np.concatenate([p[v][0] for v in PROFILE], -1).astype(np.float32)                              # (P, 176)
        vt = np.datetime64(pd.Timestamp(c.time_utc.iloc[idx[0]]).to_datetime64(), "h")
        X = mf.inputs(dict(fc=fc, lat=lat, lon=lon, oro=oro, valid=np.full(len(idx), vt), lead_h=np.full(len(idx), lead)))
        keep["idx"].append(idx); keep["lead"].append(np.full(len(idx), lead)); keep["fc"].append(fc)
        for k, gf in enumerate(gfs_, 1):
            mu, sd = net(gf, X); keep[f"mu{k}"].append(mu); keep[f"sd{k}"].append(sd)
        print(f, lead, len(idx), "finite fc", int(np.isfinite(fc).all(1).sum()), flush=True)
    out = {k: np.concatenate(a) for k, a in keep.items()}
    assert (c.year.to_numpy()[out["idx"]] == YEAR).all()
    if YEAR == 2023 and not LIM:
        check_2023(out)
    np.savez(OUT + ".tmp.npz", **out); os.replace(OUT + ".tmp.npz", OUT)
    print("wrote", OUT, len(out["idx"]), "rows", flush=True)


def net(gf, X):
    """batched GlobalForecast.correct without rep_sd: (P, F) inputs -> mu, sd (P, D) float32."""
    x = ((X - gf.xm) / gf.xs).astype(np.float32)
    os_ = [s.run(None, {"x": x})[0] for s in [gf.sess, *gf.members]]
    mus = np.stack([o[:, :D] * gf.ys for o in os_]); sds = np.stack([np.exp(np.clip(o[:, D:], -7, 5)) * gf.ys for o in os_])
    return mus.mean(0).astype(np.float32), np.sqrt((sds ** 2).mean(0) + mus.var(0)).astype(np.float32)


def check_2023(out):
    """the same case-leads, fc, and net outputs as the files the 2023 DEV verdicts used."""
    K = "data/kit/rebuild/final_combo/"
    for k, f in (("1", "mf_shipped.npz"), ("2", "mf_mf2r_rec_ens2.npz")):
        r = np.load(K + f); o = np.lexsort((r["lead"], r["idx"])); p = np.lexsort((out["lead"], out["idx"]))
        assert np.array_equal(r["idx"][o], out["idx"][p]) and np.array_equal(r["lead"][o], out["lead"][p])
        dfc = np.nanmax(np.abs(r["fc"][o] - out["fc"][p])); dm = np.nanmax(np.abs(r["mu"][o] - out["mu" + k][p])); ds = np.nanmax(np.abs(r["sd"][o] - out["sd" + k][p]))
        print(f"check vs {f}: max |d fc| {dfc:.2e} |d mu| {dm:.2e} |d sd| {ds:.2e}", flush=True)
        assert dfc < 1e-3 and dm < 1e-3 and ds < 1e-3, f"does not reproduce {f}"


if __name__ == "__main__":
    selfcheck()
    if "--selfcheck" not in sys.argv:
        main()
