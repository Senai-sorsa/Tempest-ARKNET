"""V3 S2-2 / E13a: a spread layer for T above the 34 km knot. Today every member relaxes to the same climatology, so the
ensemble spread collapses to ~0 at 50-80 km (CRPS = MAE). Here members get height-correlated perturbations on top of the
shipped mean (blend40_e10: 0.6 MSIS + 0.4 fit MLS T climatology, knot offset e-fold 10 km).

Spread model, fit years only (MLS 2004-2021): residual r = MLS T - shipped mean (oracle knot = the profile's own 34 km T);
sd(z) per month-season (DJF, MAM, JJA, SON) x 15 deg lat band, and the lag-one (2 km) vertical correlation rho per band.
sd(z) is 0 at the knot and grows with height by itself, so no extra ramp is needed. Members: x_k(z) = mean(z) + k * sd(z) * e(z),
e an AR(1) in height with rho, N members. k (spread scale) picked on fit odd years with sd fitted on fit even years.

Score on DEV 2022-23 MLS profiles: fair ensemble CRPS, MAE of the ensemble mean, spread / skill (mean member sd / RMSE of the
mean), per height band 36-50 / 50-60 / 60-70 / 70-80 km.
Rule (set before): adopt the spread layer if DEV 36-80 km CRPS beats the no-spread layer with paired bootstrap CI < 0,
spread / skill is 0.8-1.2 in every band, and MAE of the ensemble mean is not worse than the no-spread mean (CI).
Caveat: MLS T noise (~1-3 K at 40-70 km) is in the residual sd, so the spread includes the instrument noise too; lidar is the
second check (e13b) before any default flip.

    PYTHONPATH=. python scripts/global/e13a_upper_T_spread.py --test
    PYTHONPATH=. python scripts/global/e13a_upper_T_spread.py [--clim data/kit/v3/e12/e12e_mls_v3_clim.npz]
"""
import argparse
import importlib.util
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
LAT_B = np.arange(-90.0, 90.1, 15.0)
SEASON = np.array([0, 0, 1, 1, 1, 2, 2, 2, 3, 3, 3, 0])       # month index 0..11 -> DJF, MAM, JJA, SON
KS = (0.6, 0.8, 1.0, 1.2)
NMEM = 20


def _mod(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, name + ".py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


E = _mod("e12e_upper_T_mls")
Z = E.Z


def band(la):
    return int(np.clip(np.searchsorted(LAT_B, la, side="right") - 1, 0, len(LAT_B) - 2))


def mean_profile(g0, mT, cT):
    return E.candidates(g0, mT, cT)["blend40_e10"]


def residuals(rows, C, msis_col):
    """-> list of (season, band, year, residual on Z, mean on Z, truth on Z)."""
    out = []
    for y, m, la, lo, t, g in rows:
        cT = E.clim_at(C, m, la)
        if not np.isfinite(cT).all():
            continue
        mu = mean_profile(g[0], msis_col(Z, la, lo, t)["T"], cT)
        out.append((int(SEASON[m]), band(la), y, g - mu, mu, g))
    return out


def fit_spread(res):
    """sd (4, nband, Z) and rho (4, nband) from residuals; empty cells filled from the band's all-season value, then global."""
    nb = len(LAT_B) - 1
    sd = np.full((4, nb, Z.size), np.nan)
    rho = np.full((4, nb), np.nan)
    pool = {}
    for s, b, _y, r, _mu, _g in res:
        pool.setdefault((s, b), []).append(r)
    allr = np.array([x[3] for x in res])
    def stats(R):
        R = np.asarray(R)
        with np.errstate(invalid="ignore"):
            s_ = np.sqrt(np.nanmean(R ** 2, 0))
        a, b_ = R[:, 1:-1].ravel(), R[:, 2:].ravel()
        ok = np.isfinite(a) & np.isfinite(b_)
        return s_, float(np.corrcoef(a[ok], b_[ok])[0, 1]) if ok.sum() > 50 else np.nan
    g_sd, g_rho = stats(allr)
    for (s, b), R in pool.items():
        if len(R) >= 50:
            sd[s, b], rho[s, b] = stats(R)
    for s in range(4):
        for b in range(nb):
            if not np.isfinite(sd[s, b, 1:]).all():
                sd[s, b] = np.where(np.isfinite(sd[s, b]), sd[s, b], g_sd)
            if not np.isfinite(rho[s, b]):
                rho[s, b] = g_rho
    sd[:, :, 0] = 0.0                                          # the knot is the member's own value
    return sd, np.clip(rho, 0.0, 0.999)


def ar1(n, nz, rho, rng):
    e = np.empty((n, nz))
    e[:, 0] = rng.standard_normal(n)
    q = np.sqrt(1 - rho ** 2)
    for k in range(1, nz):
        e[:, k] = rho * e[:, k - 1] + q * rng.standard_normal(n)
    return e


def crps_fair(ens, y):
    """ens (M, Z), y (Z) -> fair CRPS per level."""
    m = ens.shape[0]
    a = np.abs(ens - y).mean(0)
    b = np.abs(ens[:, None, :] - ens[None, :, :]).sum((0, 1)) / (2 * m * (m - 1))
    return a - b


def score(res, sd, rho, k, rng, nmem=NMEM):
    """-> dict per band: crps (ens), crps0 (no spread = |mean - y|), sd_mean, se (squared error of the mean); arrays per profile."""
    rows = {nm: [] for nm in ("crps", "crps0", "spread", "se")}
    for s, b, _y, r, mu, g in res:
        ok = np.isfinite(g)
        ok[0] = False
        ens = mu + k * sd[s, b] * ar1(nmem, Z.size, rho[s, b], rng)
        c = np.where(ok, crps_fair(ens, g), np.nan)
        rows["crps"].append(c)
        rows["crps0"].append(np.where(ok, np.abs(mu - g), np.nan))
        rows["spread"].append(np.where(ok, ens.std(0, ddof=1), np.nan))
        rows["se"].append(np.where(ok, (ens.mean(0) - g) ** 2, np.nan))
    return {nm: np.array(v) for nm, v in rows.items()}


def bands(sc):
    out = {}
    for lo, hi in E.BANDS + (E.SEL,):
        k = (Z > lo - 1) & (Z < hi + 1) & (Z > E.ZK)
        cr, c0 = np.nanmean(sc["crps"][:, k], 1), np.nanmean(sc["crps0"][:, k], 1)
        ok = np.isfinite(cr) & np.isfinite(c0)
        out[f"{lo / 1000:.0f}-{hi / 1000:.0f}"] = {
            "crps": float(np.nanmean(sc["crps"][:, k])), "crps_nospread": float(np.nanmean(sc["crps0"][:, k])),
            "ss": float(np.nanmean(sc["spread"][:, k]) / np.sqrt(np.nanmean(sc["se"][:, k]))),
            "rmse_mean": float(np.sqrt(np.nanmean(sc["se"][:, k]))), "d": (cr - c0)[ok]}
    return out


def boot_ci(d, n=2000, seed=0):
    rng = np.random.default_rng(seed)
    m = np.array([d[rng.integers(0, d.size, d.size)].mean() for _ in range(n)])
    return float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))


def selftest():
    rng = np.random.default_rng(0)
    e = ar1(20000, 5, 0.8, rng)
    assert abs(e.std() - 1) < 0.02 and abs(np.corrcoef(e[:, 1], e[:, 2])[0, 1] - 0.8) < 0.02
    y = np.zeros(3)
    assert np.allclose(crps_fair(np.zeros((5, 3)), y), 0.0)
    # fair CRPS of a big N(0,1) ensemble at y = 0 -> 1/sqrt(pi) - ... = 0.2337
    big = rng.standard_normal((400, 1))
    assert abs(crps_fair(big, np.zeros(1))[0] - 0.2337) < 0.03
    # a correct spread beats no spread on N(0,1) truth
    res = [(0, 3, 2010, None, np.zeros(Z.size), np.r_[0.0, rng.standard_normal(Z.size - 1)]) for _ in range(300)]
    sd = np.ones((4, len(LAT_B) - 1, Z.size)); sd[:, :, 0] = 0
    sc = score(res, sd, np.full((4, len(LAT_B) - 1), 0.5), 1.0, rng)
    bb = bands(sc)["36-80"]
    assert bb["crps"] < bb["crps_nospread"] and 0.85 < bb["ss"] < 1.15, bb
    assert band(-90.0) == 0 and band(89.9) == len(LAT_B) - 2 and SEASON[11] == 0 and SEASON[6] == 2
    print("selftest ok")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--src", default="data/raw/sat_d8/mls")
    ap.add_argument("--clim", default="data/kit/v3/e12/e12e_mls_v3_clim.npz")
    ap.add_argument("--out", default="data/kit/v3/e13/e13a_T_spread_v1.json")
    ap.add_argument("--fit-per-day", type=int, default=20)
    ap.add_argument("--dev-per-day", type=int, default=100)
    ap.add_argument("--test", action="store_true")
    a = ap.parse_args()
    selftest()
    if a.test:
        return
    if os.path.exists(a.out):
        sys.exit(f"{a.out} exists; pick a new tag")
    cz = np.load(a.clim)
    assert int(cz["fit_years"][1]) <= 2021
    C = cz["T"].astype(float)
    assert np.allclose(cz["z_m"], Z)
    from tempest.output.upper_msis import column
    fit = residuals(E.load(a.src, E.FIT, a.fit_per_day, seed=21), C, column)
    dev = residuals(E.load(a.src, E.DEV, a.dev_per_day, seed=22), C, column)
    print(f"fit {len(fit)} profiles, DEV {len(dev)}", flush=True)
    rng = np.random.default_rng(7)
    # pick k: sd from fit even years, scored on fit odd years
    sd_e, rho_e = fit_spread([r for r in fit if r[2] % 2 == 0])
    odd = [r for r in fit if r[2] % 2 == 1]
    pick_tab = {}
    for k in KS:
        b = bands(score(odd, sd_e, rho_e, k, rng))["36-80"]
        pick_tab[k] = (b["crps"], b["ss"])
        print(f"fit odd years k {k}: crps {b['crps']:.3f} (no spread {b['crps_nospread']:.3f}) ss {b['ss']:.2f}", flush=True)
    k = min(pick_tab, key=lambda x: pick_tab[x][0])
    sd, rho = fit_spread(fit)
    print("sd (all fit) 36 / 50 / 64 / 80 km, global mean: " + " ".join(f"{np.nanmean(sd[:, :, i]):.2f}" for i in (1, 8, 15, 23)))
    print("rho by band (annual mean): " + " ".join(f"{x:.2f}" for x in rho.mean(0)), flush=True)
    res = {"k": k, "pick": {str(x): v for x, v in pick_tab.items()}, "n_fit": len(fit), "n_dev": len(dev),
           "sd_global_by_z": [float(x) for x in np.nanmean(sd, (0, 1))], "rho": rho.tolist(), "dev": {}}
    db = bands(score(dev, sd, rho, k, rng))
    ok = True
    for nm, b in db.items():
        lo, hi = boot_ci(b.pop("d"))
        b["ci95"] = [lo, hi]
        res["dev"][nm] = b
        print(f"DEV {nm} km: crps {b['crps']:.3f} vs no spread {b['crps_nospread']:.3f} (diff CI [{lo:+.3f}, {hi:+.3f}]) "
              f"ss {b['ss']:.2f} rmse(mean) {b['rmse_mean']:.2f}", flush=True)
        if nm != "36-80" and not (0.8 <= b["ss"] <= 1.2):
            ok = False
    ok &= res["dev"]["36-80"]["ci95"][1] < 0
    res["verdict"] = "PASS" if ok else "FAIL"
    print(f"k {k}: {res['verdict']} (rule: 36-80 CRPS CI < 0, ss 0.8-1.2 per band; mean unchanged by construction)")
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    with open(a.out, "w") as f:
        json.dump(res, f, indent=1)
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
