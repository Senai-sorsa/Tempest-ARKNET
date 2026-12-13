"""DP9: physics check of tempest/output/thermals.py with ERA5 sshf (D22) at the 6 GX boxes, DEV years 2022-23.

No ERA5 blh exists for these boxes on disk, so z_i comes from a dry-parcel estimate on the box's pressure-level
temperature (era5_g2_<box>): the lowest height where theta exceeds the 2 m theta + 0.5 K. Coarse (pressure levels
are ~0.7 km apart above 850 hPa); good enough for a physics PASS/FAIL, not a skill score.
Reads only; writes nothing but stdout. Usage: python scripts/global/dp9_thermals_check.py [--self-check] [--night-gate]
--night-gate (V2): w* = 0 where the sun is below ELEV_MIN degrees (stable / night gate, any surface).
"""
import sys
import numpy as np
import xarray as xr
from tempest.output.thermals import sensible_heat_up, w_star, sigma_w

BOXES = ("lamont", "saltlake", "fairbanks", "hilo", "canaveral", "vandenberg")
COAST = ("hilo", "canaveral", "vandenberg")
YEARS = (2022, 2023)
KAPPA, EXCESS = 0.2857, 0.5
ELEV_MIN = 0.0
NIGHT_GATE = "--night-gate" in sys.argv


def solar_elev(tt, lat, lon):
    """Approximate solar elevation (deg) at UTC times tt (datetime64) and lat, lon (deg)."""
    doy = (tt.astype("datetime64[D]") - tt.astype("datetime64[Y]")).astype(int) + 1
    dec = np.radians(23.44) * np.sin(2 * np.pi * (284 + doy) / 365.0)
    hrs = (tt - tt.astype("datetime64[D]")) / np.timedelta64(1, "h")
    ha = np.radians(15.0 * ((hrs + lon / 15.0) % 24 - 12.0))
    la = np.radians(lat)
    return np.degrees(np.arcsin(np.sin(la) * np.sin(dec) + np.cos(la) * np.cos(dec) * np.cos(ha)))


def parcel_zi(theta_s, theta_lv, h_lv):
    """theta_s (n,), theta_lv (n, L) and h_lv (n, L) heights AGL (NaN below ground) -> z_i (n,): first height where
    theta >= theta_s + EXCESS, linear between the surface (0, theta_s) and the levels above ground."""
    n = len(theta_s)
    zi = np.full(n, np.nan)
    for i in range(n):
        ok = np.isfinite(h_lv[i]) & (h_lv[i] > 0) & np.isfinite(theta_lv[i])   # audit AUD-117
        h = np.r_[0.0, h_lv[i][ok]]
        th = np.r_[theta_s[i], theta_lv[i][ok]]
        o = np.argsort(h)
        h, th = h[o], th[o]
        tgt = theta_s[i] + EXCESS
        k = np.nonzero(th >= tgt)[0]
        k = k[k > 0]
        if len(k):
            k = k[0]
            zi[i] = h[k - 1] + (tgt - th[k - 1]) / (th[k] - th[k - 1]) * (h[k] - h[k - 1])
    return zi


def cell(box, iy, ix):
    """Hourly 2022-23 H, w*, z_i and local solar hour at grid cell (iy, ix) of a box."""
    g = rf"data/raw/era5_g2_{box}"
    sl = slice(f"{YEARS[0]}-01-01", f"{YEARS[-1]}-12-31T23")
    t = xr.open_zarr(f"{g}/t.zarr").t.isel(latitude=iy, longitude=ix).sel(valid_time=sl).load()
    z = xr.open_zarr(f"{g}/z.zarr").z.isel(latitude=iy, longitude=ix).sel(valid_time=sl).load()
    t2 = xr.open_zarr(f"{g}/t2m.zarr").t2m.isel(latitude=iy, longitude=ix).sel(valid_time=sl).load()
    sp = xr.open_zarr(f"{g}/sp.zarr").sp.isel(latitude=iy, longitude=ix).sel(valid_time=sl).load()
    zs = float(xr.open_zarr(f"{g}/t.zarr").z_sfc.values[iy, ix]) / 9.80665
    lsm = float(xr.open_zarr(f"{g}/t.zarr").lsm.values[iy, ix])
    lon = float(t.longitude)
    sh = xr.concat([xr.open_dataset(f"data/raw/era5_sshf/{box}/{y}.nc").sshf.isel(latitude=iy, longitude=ix)
                    for y in YEARS], "valid_time").load()
    tt = np.intersect1d(t.valid_time.values, sh.valid_time.values)
    t, z, t2, sp, sh = (a.sel(valid_time=tt) for a in (t, z, t2, sp, sh))
    p = t.pressure_level.values[None, :]
    theta = t.values * (1000.0 / p) ** KAPPA
    h_lv = z.values / 9.80665 - zs
    h_lv = np.where(p * 100.0 < sp.values[:, None], h_lv, np.nan)  # levels below ground out
    th_s = t2.values * (1e5 / sp.values) ** KAPPA
    zi = parcel_zi(th_s, theta, h_lv)
    H = sensible_heat_up(sh.values)
    rho = sp.values / (287.05 * t2.values)
    ws = w_star(H, np.nan_to_num(zi), t2.values, rho)
    if NIGHT_GATE:
        ws = np.where(solar_elev(tt, float(t.latitude), lon) < ELEV_MIN, 0.0, ws)
    hrs = (tt - tt.astype("datetime64[D]")) / np.timedelta64(1, "h")
    solar = (hrs + lon / 15.0) % 24
    mon = tt.astype("datetime64[M]").astype(int) % 12 + 1
    return dict(H=H, zi=zi, ws=ws, solar=solar, mon=mon, lsm=lsm, zs=zs)


def self_check():
    # well-mixed layer to 1000 m then +5 K/km: zi = 1000 + 0.5 K / 5 K/km = 1100 m
    th = np.array([[300.0, 300.0, 305.0, 310.0]])
    h = np.array([[500.0, 1000.0, 2000.0, 3000.0]])
    zi = parcel_zi(np.array([300.0]), th, h)
    assert abs(zi[0] - 1100.0) < 1e-6, zi
    # sigma_w / w* at 0.5 zi (Lenschow form) is ~0.51
    r = sigma_w(np.array([500.0]), np.array([1000.0]), np.array([1.0]))[0, 0]
    assert 0.5 <= r <= 0.7, r
    assert w_star(-50.0, 1000.0, 300.0, 1.2) == 0.0
    # Lamont at solar noon in June: elevation ~ 90 - 36.6 + 23.4 = 76.8; at local midnight below 0
    e = solar_elev(np.array(["2022-06-21T18:30", "2022-06-21T06:30"], "datetime64[m]"), 36.6, -97.5)
    assert 74 < e[0] < 79 and e[1] < 0, e
    print("self-check ok", round(float(r), 3))


def main():
    self_check()
    ok = []
    print(f"{'box':11s} {'lsm':>4s} {'night H>0':>9s} {'night w*>0':>10s} {'JJA day w* med':>14s} {'zi med':>7s}"
          f" {'peak solar h':>12s}")
    for b in BOXES:
        c = cell(b, 4, 4)
        night = (c["solar"] < 4) | (c["solar"] >= 22)
        day = (c["solar"] >= 11) & (c["solar"] < 16)
        jja = np.isin(c["mon"], (6, 7, 8)) if b != "hilo" else np.ones_like(day)
        if b in COAST and c["lsm"] < 0.5:
            c["ws"] = np.zeros_like(c["ws"])  # ocean gate
        prof = [np.nanmedian(c["ws"][np.floor(c["solar"]) == hh]) for hh in range(24)]
        med = float(np.nanmedian(c["ws"][day & jja]))
        print(f"{b:11s} {c['lsm']:4.2f} {np.mean(c['H'][night] > 0):9.3f} {np.mean(c['ws'][night] > 0):10.3f}"
              f" {med:14.2f} {np.nanmedian(c['zi'][day & jja]):7.0f} {int(np.nanargmax(prof)):12d}")
        if b == "lamont":
            ok.append(("lamont JJA day median w* in 1-3 m/s", 1.0 <= med <= 3.0))
            ok.append(("lamont night w*>0 share < 5 %", np.mean(c["ws"][night] > 0) < 0.05))
        if b in ("lamont", "saltlake"):
            ok.append((f"{b} w* peak at solar 10-16 h", 10 <= int(np.nanargmax(prof)) <= 16))
    # ocean gate: nearest pure-ocean cell (lsm < 0.1) of each coastal box, ungated w* for information
    for b in COAST:
        m = xr.open_zarr(f"data/raw/era5_g2_{b}/t.zarr").lsm.values
        iy, ix = np.argwhere(m < 0.1)[np.argmin(((np.argwhere(m < 0.1) - 4) ** 2).sum(1))]
        c = cell(b, int(iy), int(ix))
        day = (c["solar"] >= 11) & (c["solar"] < 16)
        print(f"ocean {b:10s} cell ({iy},{ix}) lsm {c['lsm']:.2f}: ungated day w* median {np.nanmedian(c['ws'][day]):.2f},"
              f" day H median {np.nanmedian(c['H'][day]):.0f} W/m2 -> gate sets w*=0")
    r = sigma_w(np.array([500.0]), np.array([1000.0]), np.array([1.0]))[0, 0]
    ok.append(("sigma_w/w* at 0.5 zi in 0.5-0.7", 0.5 <= r <= 0.7))
    for k, v in ok:
        print(("PASS " if v else "FAIL ") + k)
    print("DP9 verdict:", "PASS" if all(v for _, v in ok) else "FAIL")


if __name__ == "__main__":
    self_check() if "--self-check" in sys.argv else main()
