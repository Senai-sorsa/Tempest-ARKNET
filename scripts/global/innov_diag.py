"""Innovation-programme diagnostics (MASTER_PLAN §4.5 I-series; docs/plans/INNOVATIVE_IDEAS.md). Read-only on the DEV bench files.
  python scripts/global/innov_diag.py sat  ARM [ARM ...]   I1: share of obs vs members at / near saturation, per band (DEV 2022-23)
  python scripts/global/innov_diag.py day  ARM [ARM ...]   I2: model - balloon T mean residual 0-30 km, day vs night launches (solar elev.)
ARM = an npz name in data/kit/rebuild (sat: rh_<arm>, day: <arm>). 2024 rows are NaN in the truth files and drop out."""
import os, sys
import numpy as np, pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import earthgram_global as EG
import rebuild_bench as RB

H = np.asarray(EG.heights())


def solar_elev(lat, lon, t):
    """Solar elevation (deg), NOAA low-precision formula; good to ~0.5 deg, enough for a day/night split."""
    t = pd.DatetimeIndex(pd.to_datetime(t))
    doy, hr = t.dayofyear.to_numpy(), (t.hour + t.minute / 60).to_numpy()
    g = 2 * np.pi / 365 * (doy - 1 + (hr - 12) / 24)
    dec = 0.006918 - 0.399912 * np.cos(g) + 0.070257 * np.sin(g) - 0.006758 * np.cos(2 * g) + 0.000907 * np.sin(2 * g)
    eqt = 229.18 * (0.000075 + 0.001868 * np.cos(g) - 0.032077 * np.sin(g) - 0.014615 * np.cos(2 * g) - 0.040849 * np.sin(2 * g))
    ha = np.radians(((hr * 60 + eqt + 4 * lon) / 4) - 180)
    la = np.radians(lat)
    return np.degrees(np.arcsin(np.sin(la) * np.sin(dec) + np.cos(la) * np.cos(dec) * np.cos(ha)))


def bands(edges):
    return [(lo, hi, (H >= lo) & (H < hi)) for lo, hi in edges]


def cmd_sat(arms):
    y = np.load(os.path.join(RB.OUT, "dev_truth_rh.npz"))["RH"]
    print("I1 saturation frequency, DEV 2022-23 (obs vs members).  cols: band | obs>=99.5 | obs>=97 | n_obs | then per arm mem>=99.5 / mem>=97 / mem==100")
    for lo, hi, k in bands([(0, 1000), (1000, 5000), (5000, 12000)]):
        yy = y[:, k]; ok = np.isfinite(yy)
        row = f"{lo/1e3:4.0f}-{hi/1e3:<3.0f}km  obs {np.mean(yy[ok] >= 99.5):.4f} {np.mean(yy[ok] >= 97):.4f} n={ok.sum():6d}"
        for a in arms:
            x = np.load(os.path.join(RB.OUT, f"rh_{a}.npz"))["RH"][:, :, k]
            xx = x.transpose(0, 2, 1)[ok]          # members of the rows with an observation
            row += f" | {a}: {np.mean(xx >= 99.5):.4f} {np.mean(xx >= 97):.4f} {np.mean(xx >= 99.999):.4f}"
        print(row)
    # conditional: when the obs is at saturation, how much member mass is there? (the censored-CRPS target)
    for a in arms:
        x = np.load(os.path.join(RB.OUT, f"rh_{a}.npz"))["RH"]
        for lo, hi, k in bands([(0, 1000), (1000, 5000)]):
            yy = y[:, k]; xx = x[:, :, k].transpose(0, 2, 1)
            s = np.isfinite(yy) & (yy >= 99.5)
            if s.any():
                print(f"  {a} {lo/1e3:.0f}-{hi/1e3:.0f} km | obs saturated (n={s.sum()}): member mean RH {xx[s].mean():.1f}, share >=97 {np.mean(xx[s] >= 97):.3f}")


def cmd_day(arms):
    c = pd.read_csv(RB.CASES)
    el = solar_elev(c.lat.to_numpy(), c.lon.to_numpy(), c.time_utc)
    day, night = el > 10, el < -6                  # civil twilight and the low-sun band are left out
    y = np.load(os.path.join(RB.OUT, "dev_truth.npz"))["T"]
    print(f"I2 T residual (ens mean - balloon), DEV 2022-23; day n={day.sum()} night n={night.sum()} (solar elev >10 / <-6 deg)")
    for a in arms:
        x = np.load(os.path.join(RB.OUT, f"{a}.npz"))["T"].mean(1)
        r = x - y
        print(f"  {a}")
        for lo, hi, k in bands([(0, 1000), (1000, 5000), (5000, 12000), (12000, 18001), (18001, 31000)]):
            d, n = np.nanmean(r[day][:, k]), np.nanmean(r[night][:, k])
            # station-matched: day - night per station, so the site mix cannot fake a solar signal
            dd = []
            for s in c.station.unique():
                m = (c.station == s).to_numpy()
                if (m & day).sum() >= 5 and (m & night).sum() >= 5:
                    dd.append(np.nanmean(r[m & day][:, k]) - np.nanmean(r[m & night][:, k]))
            dd = np.asarray(dd)
            se = dd.std(ddof=1) / np.sqrt(len(dd)) if len(dd) > 1 else np.nan
            print(f"    {lo/1e3:4.0f}-{hi/1e3:<4.0f}km day {d:+.2f} night {n:+.2f} K | station-matched day-night {np.nanmean(dd):+.2f} +- {se:.2f} K (n_st={len(dd)})")


def _selftest():
    # equinox, lon 0: noon sun at 90 - |lat|, midnight below the horizon
    t = pd.Series(["2022-03-20 12:00", "2022-03-21 00:00"])
    e = solar_elev(np.array([40.0, 40.0]), np.array([0.0, 0.0]), t)
    assert abs(e[0] - 50) < 2 and e[1] < -40, e


if __name__ == "__main__":
    _selftest()
    {"sat": cmd_sat, "day": cmd_day}[sys.argv[1]](sys.argv[2:])
