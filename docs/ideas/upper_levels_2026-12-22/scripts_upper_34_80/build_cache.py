"""Collocate SABER and MLS (<= 3 h from a MERRA-2 00/12 UTC column, nearest 2 x 2.5 deg cell) and lidar (<= 1.5 h) with
MERRA-2. One file per source and year. Years given on the command line, never after 2023. No fitting here."""
import glob
import sys
import time

from common import *  # noqa: F401,F403
from common import CD, RD, ZX, np, os, uf
import xarray as xr
import f1a_lidar_judge as LJ
import f1a_mls_judge as J

D6, E = J.D6, J.E
RE = 6_356_766.0
DAY = np.timedelta64(1, "D")


def put(o, col, la, lo, date, h, lst, T, lr):
    y = int(str(date)[:4])
    assert y <= 2023
    doy = (date - np.datetime64(f"{y}-01-01")).astype(int)
    row = dict(X=col.astype(np.float32), lat=np.float32(la), lon=np.float32(lo), month=int(str(date)[5:7]) - 1,
               doy=np.float32(doy), hour=int(h), year=y, lst=np.float32(lst), T=T.astype(np.float32),
               lnrho=lr.astype(np.float32), day=int(date.astype(int)))
    for k, v in row.items():
        o.setdefault(k, []).append(v)


def interp(h, x):
    ok = np.isfinite(h) & np.isfinite(x)
    h, x = h[ok], x[ok]
    if len(h) < 8:
        return np.full(len(ZX), np.nan)
    o = np.argsort(h)
    return np.interp(ZX, h[o], x[o], left=np.nan, right=np.nan)


def save(k, y, o):
    p = os.path.join(CD, f"{k}_{y}.npz")
    if o and not os.path.exists(p):
        np.savez(p, **{a: np.array(b) for a, b in o.items()})
        print(os.path.basename(p), len(o["year"]), flush=True)


def sat(y, per=110):
    if os.path.exists(os.path.join(CD, f"mls_{y}.npz")):
        return
    rng = np.random.default_rng(y)
    osab, omls = {}, {}
    for f in sorted(glob.glob(f"data/raw/sat_d8/saber/{y}_*.npz")):
        doy = int(f[-7:-4])
        date = np.datetime64(f"{y}-01-01") + (doy - 1) * DAY
        p2 = "data/raw/merra2_d6/" + str(date).replace("-", "") + ".nc4"
        if not os.path.exists(p2):
            continue
        t0 = date.astype("datetime64[s]")
        with xr.open_dataset(p2) as ds:
            hh = [(t - t0).astype(float) / 3600 for t in ds["time"].values.astype("datetime64[s]")]
        res, lat, lon = D6.read_day(p2)

        def one(o, la, lo, hr, T, lr):
            dt = [abs(hr - a) for a in hh]
            k = int(np.argmin(dt))
            col = res[k][[0, 1, 2, 3, 5]][:, :, J.nearest(lat, lon, la, lo)]
            if dt[k] <= 3 and np.isfinite(col[:, uf.IN_K]).all() and np.isfinite(T[:22]).sum() > 15:
                put(o, col, la, lo, date, hh[k], (hr + lo / 15) % 24, T, lr)

        with np.load(f, allow_pickle=False) as z:
            d = {k: z[k] for k in ("T", "lnrho_cm3", "z_km", "lat", "lon", "yyyyddd", "sec")}
        hr = d["sec"] / 3600
        near = np.min([np.abs(hr - a) for a in hh], 0) < 3
        ok = np.flatnonzero((d["yyyyddd"] == y * 1000 + doy) & (hr < 24) & near)
        h = RE * d["z_km"] * 1e3 / (RE + d["z_km"] * 1e3)
        for i in rng.permutation(ok)[:per]:
            T = d["T"][i].astype(float)
            T = np.where((T > 100) & (T < 380), T, np.nan)
            lr = d["lnrho_cm3"][i].astype(float) + np.log(28.9647e-3 / 6.02214076e23 * 1e6)
            one(osab, float(d["lat"][i]), float((d["lon"][i] + 180) % 360 - 180), hr[i], interp(h, T), interp(h, lr))
        m = f.replace("saber", "mls")
        if not os.path.exists(m):
            continue
        with np.load(m, allow_pickle=False) as z:
            if "T" not in z.files:
                continue
            d = {k: z[k] for k in z.files}
        t = (E.TAI93 + d["time_tai93"].astype("timedelta64[s]") - t0).astype("timedelta64[s]").astype(float) / 3600
        near = np.min([np.abs(t - a) for a in hh], 0) < 3
        for i in rng.permutation(np.flatnonzero(E.screen(d) & near))[:per]:
            g, T = d["gph_m"][i].astype(float), d["T"][i].astype(float)
            T = np.where((d["T_prec"][i] > 0) & (T > 120) & (T < 360), T, np.nan)
            lr = np.log(d["p_hpa"].astype(float) * 100) - np.log(RD * T)
            one(omls, float(d["lat"][i]), float(d["lon"][i]), t[i], interp(g, T), interp(g, lr))
    save("saber", y, osab)
    save("mls", y, omls)


def lidar(y, z):
    if os.path.exists(os.path.join(CD, f"lidar_{y}.npz")):
        return
    o, cache = {}, {}
    ys = z["time"].astype("datetime64[Y]").astype(int) + 1970
    st = np.append(z["prof_start"], len(z["z_m"]))
    for i in np.flatnonzero(ys == y):
        t = z["time"][i].astype("datetime64[s]")
        date, s = t.astype("datetime64[D]"), str(z["site"][i])
        p = f"data/raw/merra2_d6l/{s}_{str(date).replace('-', '')}.nc4"
        if not os.path.exists(p):
            continue
        if p not in cache:
            with xr.open_dataset(p) as ds:
                h = ds["time"].values.astype("datetime64[s]")
            cache = {p: (h,) + D6.read_day(p)}
        m2h, res, la_g, lo_g = cache[p]
        dt = np.abs((m2h - t).astype(float)) / 3600
        k = int(np.argmin(dt))
        if dt[k] > 1.5:
            continue
        la, lo = float(z["lat"][i]), float((z["lon"][i] + 180) % 360 - 180)
        col = res[k][[0, 1, 2, 3, 5]][:, :, J.nearest(la_g, lo_g, la, lo)]
        if not np.isfinite(col[:, uf.IN_K]).all():
            continue
        T = LJ.lidar_on_gph(z["z_m"][st[i]:st[i + 1]], z["T_K"][st[i]:st[i + 1]], ZX)
        if np.isfinite(T[:22]).sum() < 5:
            continue
        hr = (t - date.astype("datetime64[s]")).astype(float) / 3600
        hm = (m2h[k] - m2h[k].astype("datetime64[D]").astype("datetime64[s]")).astype(float) / 3600
        put(o, col, la, lo, date, hm, (hr + lo / 15) % 24, T, np.full(len(ZX), np.nan))
    save("lidar", y, o)


if __name__ == "__main__":
    os.makedirs(CD, exist_ok=True)
    t0, L = time.time(), None
    for y in range(int(sys.argv[1]), int(sys.argv[2]) + 1):
        assert y <= 2023
        sat(y)
        if y >= 2019:
            if L is None:
                with np.load("data/raw/ndacc_lidar_T.npz", allow_pickle=False) as q:
                    L = {k: q[k] for k in q.files}
            lidar(y, L)
        print(y, round(time.time() - t0), "s", flush=True)
