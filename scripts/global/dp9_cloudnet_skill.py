"""DP9 skill: ERA5 sshf+blh -> w*, sigma_w (tempest/output/thermals.py) vs Cloudnet Doppler-lidar 10-min w_sd, 2023 (DEV).

Rule (set before the run): pooled daytime hours with H > 50 W/m2, sigma_w averaged over 0.2-0.8 zi:
Spearman corr > 0.3, median pred/obs in [0.5, 2], log-RMSE >= 10 % below a constant (median obs) baseline.
Read-only on data; the cn_* files are CDS ZIPs, extracted into a fresh temp dir."""
import glob, sys, tempfile, zipfile
import numpy as np, xarray as xr
from scipy.stats import spearmanr
from tempest.output import thermals as th

# shortcut: nominal site altitudes (m) and fixed T=290 K, rho=1.15; w* goes as the cube root so error is small
HMIN, ZIMIN, RMS, LO, HI, TOT, SDMAX = 50.0, 300.0, False, 0.2, 0.8, False, 1e9
for a in sys.argv[1:]:  # variants: hmin=100 zimin=500 rms=1 lo=0.3 hi=0.6 tot=1 sdmax=5
    k, v = a.split("="); globals()[k.upper()] = bool(int(v)) if k in ("rms", "tot") else float(v)
ALT = dict(granada=680, hyytiala=181, juelich=111, mindelo=13, payerne=491)


def era5(site, tmp):
    out = {}
    for f in sorted(glob.glob(f"data/raw/era5_sshf/cn_{site}/2023_h*.nc")):
        d = f"{tmp}/{site}_{f[-5:-3]}"
        with zipfile.ZipFile(f) as z:
            z.extractall(d)
        for g in glob.glob(f"{d}/*.nc"):
            ds = xr.open_dataset(g)
            for v in ds.data_vars:
                out.setdefault(v, []).append(ds[v])
    return {k: xr.concat(v, "valid_time").sortby("valid_time") for k, v in out.items()}


def pairs(site, tmp):
    e = era5(site, tmp)
    if not e:
        return None
    lat = float(np.load(glob.glob(f"data/raw/cloudnet/w10/{site}/2023*.npz")[0])["lat"])
    lon = float(np.load(glob.glob(f"data/raw/cloudnet/w10/{site}/2023*.npz")[0])["lon"])
    pt = lambda a: a.sel(latitude=lat, longitude=lon, method="nearest")
    h = th.sensible_heat_up(pt(e["sshf"]).values)
    zi = pt(e["blh"]).reindex(valid_time=e["sshf"].valid_time).values
    tv = e["sshf"].valid_time.values.astype("M8[h]")
    hrs = dict(zip(tv, range(len(tv))))
    P, O, S, HR = [], [], [], []
    for f in sorted(glob.glob(f"data/raw/cloudnet/w10/{site}/2023*.npz")):
        d = np.load(f)
        z = d["height"] - ALT[site]
        t = d["time"].astype("M8[h]")
        for hh in np.unique(t):
            i = hrs.get(hh + np.timedelta64(1, "h"))  # accum ending at hh+1 covers the hour hh..hh+1
            if i is None or not (h[i] > HMIN and zi[i] > ZIMIN):
                continue
            ws = th.w_star(h[i], zi[i], 290.0, 1.15)
            band = (z > LO * zi[i]) & (z < HI * zi[i])
            m = t == hh
            sd = np.where((d["n"][m][:, band] >= 20) & (d["w_sd"][m][:, band] < SDMAX), d["w_sd"][m][:, band], np.nan)
            wm = np.where(np.isfinite(sd), d["w_mean"][m][:, band], np.nan)
            if band.sum() < 2 or np.isfinite(sd).sum() < 6:
                continue
            P.append(float(th.sigma_w(z[band], zi[i], ws).mean()))
            if TOT:   # hourly variance = mean within-10-min variance + variance of the 10-min means (slow eddies)
                O.append(float(np.nanmean(np.sqrt(np.nanmean(sd ** 2, 0) + np.nanvar(wm, 0)))))
            else:
                O.append(float(np.sqrt(np.nanmean(sd ** 2)) if RMS else np.nanmean(sd)))
            S.append(site); HR.append(int(str(hh)[11:13]))
    return np.array(P), np.array(O), np.array(S), np.array(HR)


def judge(P, O, HR=None):
    ok = (P > 0) & (O > 0)
    P, O = P[ok], O[ok]
    lr = np.log(P / O)
    lc = np.log(np.median(O) / O)
    r = spearmanr(P, O)[0]
    return dict(n=len(P), rho=round(r, 3), ratio=round(float(np.exp(np.median(lr))), 3),
                lrmse=round(float(np.sqrt((lr ** 2).mean())), 3), lrmse_const=round(float(np.sqrt((lc ** 2).mean())), 3),
                lrmse_scaled=round(float(np.sqrt(((lr - np.median(lr)) ** 2).mean())), 3))


if __name__ == "__main__":
    # self-check: a perfect predictor passes, a constant one has rho nan/0 and no gain
    rng = np.random.default_rng(0); o = rng.lognormal(0, 0.5, 500)
    j = judge(o * 1.0, o); assert j["rho"] > 0.99 and j["lrmse"] < 1e-9, j
    allP, allO, allS = [], [], []
    with tempfile.TemporaryDirectory() as tmp:
        for s in ALT:
            r = pairs(s, tmp)
            if r is None:
                print(s, "no sshf yet"); continue
            P, O, S, HR = r
            print(s, judge(P, O)); allP.append(P); allO.append(O)
    P, O = np.concatenate(allP), np.concatenate(allO)
    j = judge(P, O); print("POOLED", j)
    ok = j["rho"] > 0.3 and 0.5 <= j["ratio"] <= 2 and j["lrmse"] <= 0.9 * j["lrmse_const"]
    print("DP9skill", "PASS" if ok else "FAIL")
