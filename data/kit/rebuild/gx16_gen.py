"""GX16 step 2: does the opt-in CHAIN_MIX kernel give better-calibrated member CHANGES than the OU chain, on decoded profiles?
Rule (set before the run): per series (6 D29 sites x u/v/T x ~850/500/250 hPa heights), change spread/skill
sr(L) = sqrt(mean member var of x(t0+L) - x(t0)) / rmse(mean change - true ERA5 change); MIX PASS if |log sr| is smaller
than OU's in >= 60 % of series at 1 h and at 3 h, and the pooled change CRPS is not worse than OU by > 1 % at any lag.
DEV only: base times drawn in 2022-23. Truth = ERA5 centre point on the pressure level (model at the standard height of that
level above the grid ground: same mismatch for both kernels, so the comparison is paired). usage: gx16_gen.py [nt=40] [n=50]"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
import numpy as np, pandas as pd, xarray as xr
from tempest.output import global_atmosphere as ga
from tempest.scoring.score import physical_names

SITES = ["canaveral", "fairbanks", "hilo", "lamont", "saltlake", "vandenberg"]
LEV_Z = {850.0: 1460.0, 500.0: 5570.0, 250.0: 10360.0}   # m MSL, standard atmosphere
LAGS, MIX = [1, 3, 12], (0.4, 30.0, 31.0)
NAMES = physical_names(); HS = np.array([int(s.split("_")[1]) for s in NAMES if s.startswith("u_")])


def crps_ens(x, y):   # x (m,), y scalar
    return np.mean(np.abs(x - y)) - 0.5 * np.mean(np.abs(x[:, None] - x[None, :]))


def _check():
    x = np.array([0.0, 1.0]); assert abs(crps_ens(x, 0.5) - 0.25) < 1e-12
    assert np.isclose(crps_ens(np.zeros(4), 1.0), 1.0)


def main(nt, n):
    g = ga.GlobalAtmosphere(); rng = np.random.default_rng(16)
    res = {}   # (site, var, lev, lag, kernel) -> list of (member var, (mean d - z)^2, crps)
    for site in SITES:
        tru = {v: xr.open_zarr(f"data/raw/era5_g2_{site}/{v}.zarr") for v in "uvt"}
        d0 = tru["u"]; lat = float(d0.latitude[len(d0.latitude) // 2]); lon = float(d0.longitude[len(d0.longitude) // 2])
        lon = lon - 360 if lon > 180 else lon
        cen = {v: tru[v][v].sel(latitude=lat, longitude=lon % 360 if float(d0.longitude.max()) > 180 else lon, method="nearest")
               .sel(valid_time=slice("2022-01-01", "2023-12-31T23"), pressure_level=list(LEV_Z)).load() for v in "uvt"}
        tt = cen["u"].valid_time.to_index()
        base = tt[rng.choice(len(tt) - 24, nt, replace=False)]
        for t0 in base:
            for L in LAGS:
                t1 = t0 + pd.Timedelta(hours=L)
                for kname, mix in (("ou", None), ("mix", MIX)):
                    ga.CHAIN_MIX = mix; ch = {}
                    x0, info = g.sample(lat, lon, str(t0), n=n, seed=int(t0.value % 2**31), chain=ch)
                    x1, _ = g.sample(lat, lon, str(t1), n=n, seed=int(t0.value % 2**31), chain=ch)
                    ground = info["ground_m"]
                    for v, pre in (("u", "u_"), ("v", "v_"), ("t", "T_")):
                        for lev, zs in LEV_Z.items():
                            h = HS[np.argmin(np.abs(HS - (zs - ground)))]; j = NAMES.index(f"{pre}{h}")
                            d = (x1[:, j] - x0[:, j]).astype(float)
                            z = float(cen[v].sel(valid_time=t1, pressure_level=lev) - cen[v].sel(valid_time=t0, pressure_level=lev))
                            res.setdefault((site, v, lev, L, kname), []).append((d.var(), (d.mean() - z) ** 2, crps_ens(d, z)))
        print(f"{site} done", flush=True)
    ga.CHAIN_MIX = None
    ok = True
    for L in LAGS:
        better, tot, c = 0, 0, {"ou": [], "mix": []}
        for site in SITES:
            for v in "uvt":
                for lev in LEV_Z:
                    sr = {}
                    for k in ("ou", "mix"):
                        a = np.array(res[(site, v, lev, L, k)]); sr[k] = np.sqrt(a[:, 0].mean() / a[:, 1].mean()); c[k].append(a[:, 2].mean())
                    better += abs(np.log(sr["mix"])) < abs(np.log(sr["ou"])); tot += 1
                    if L == 1 and v == "u" and lev == 500.0: print(f"  {site} u500 1h sr ou {sr['ou']:.2f} mix {sr['mix']:.2f}")
        dc = 100 * (np.mean(c["mix"]) / np.mean(c["ou"]) - 1)
        lagok = dc <= 1.0 and (L == 12 or better / tot >= 0.6); ok &= lagok
        print(f"lag {L:2d} h: MIX sr closer to 1 in {better}/{tot} series; change CRPS MIX vs OU {dc:+.2f} %  {'ok' if lagok else 'FAIL'}")
    print(f"GX16 generator check: {'PASS' if ok else 'FAIL'}")


if __name__ == "__main__":
    _check()
    a = dict(x.split("=", 1) for x in sys.argv[1:])
    main(int(a.get("nt", 40)), int(a.get("n", 50)))
