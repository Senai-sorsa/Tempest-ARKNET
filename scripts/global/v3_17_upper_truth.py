"""V3-17: truth check of the layers above the model top (18 km) against ERA5 model levels (stage 2 data, 2023).

Truth: ERA5 L137 levels 1-62 (data/raw/era5_ml/2023), heights from tempest/ingest/era5_ml.py anchored to ERA5 z at
100 hPa (data/raw/era5_ml_z/2023.grib; 1 hPa check: mean |dz| 10 m). 2023 only: strat_ext trained on 1991-2022 and used
2023 as its validation year, MSIS is not trained on ERA5. Near-sea-level points only (surface pressure > 950 hPa), so the
model's heights above ground ~ heights above sea level. Every arm is given the TRUE 16-18 km state (oracle top), so the
scores measure the extension alone, not the base model.

Temperature arms, 19-78 km:
  E0  std76 shape with the 18 km offset (api extension="std76", the default)
  E1  strat_ext mean 19-34 km, then std76 shape from 34 km (extension="balloon")
  E2  NRLMSIS 2.1 shape with the 18 km offset (mean space-weather preset; T below 80 km barely depends on it)
  E3  MSIS + (T18 - MSIS18) exp(-(z - 18 km) / H)
  E4  strat_ext to 34 km, then MSIS + (T34 - MSIS34) exp(-(z - 34 km) / H)
  E5  strat_ext to 34 km, then the MSIS shape with the 34 km offset
  H for E3 / E4 picked on January-June from {2, 5, 10, 20, 40} km; all arms scored on July-December.
Wind arms, 19-34 km: W0 held at the 18 km value (default), W1 strat_ext mean. strat_ext ensemble CRPS (20 members) also given.

Rules (fixed before the run), July-December 2023, time-block bootstrap (400 draws), CI on the MAE ratio:
  R1  strat_ext confirmed if E1 beats E0 on T MAE 19-34 km AND W1 beats W0 on wind MAE 19-34 km, both CI < 0.
  R2  "lower the MSIS splice" if the best of E2-E5 beats the current std76 continuation above 34 km (that is E1 for
      the balloon path and E0 for the default) on 36-70 km T MAE by >= 10 % with CI < 0 in both comparisons.
      A pass is a design verdict only; any served change is a separate opt-in item with its own test.
"""
import os
import sys

import numpy as np
import pandas as pd

R = sys.argv[1]; os.chdir(R); sys.path.insert(0, R); sys.path.insert(0, os.path.join(R, "scripts", "global"))
from tempest.ingest import era5_ml as E  # noqa: E402
from tempest.output.strat_ext import StratExt, EXT_M  # noqa: E402
from tempest_arknet.api import std_temperature  # noqa: E402
import strat_ext as SX  # noqa: E402  (qbo_table / qbo_at)

H_KM = np.r_[16, 17, 18, np.arange(19, 31), 32, 34, np.arange(36, 79, 2)].astype(float)
ZH = H_KM * 1e3
NPT = 160                                   # sampled near-sea-level points per time
HGRID = (2.0, 5.0, 10.0, 20.0, 40.0)
BANDS = {"19-22": (19, 22), "23-26": (23, 26), "27-30": (27, 30), "32-34": (32, 34), "36-50": (36, 50),
         "52-70": (52, 70), "72-78": (72, 78)}


def z_anchor(path):
    import eccodes as ec
    z = {}
    with open(path, "rb") as f:
        while (g := ec.codes_grib_new_from_file(f)) is not None:
            k = (int(ec.codes_get(g, "level")), int(ec.codes_get(g, "dataDate")), int(ec.codes_get(g, "dataTime")))
            z[k] = np.asarray(ec.codes_get_values(g), float).reshape(ec.codes_get(g, "Nj"), ec.codes_get(g, "Ni"))
            ec.codes_release(g)
    return z


def truth_month(path, z, rng):
    d = E.read(path)
    keys = [(int(str(t)[:10].replace("-", "")), int(str(t)[11:13]) * 100) for t in d["time"]]
    it = [i for i, k in enumerate(keys) if (100,) + k in z]
    ph = E.half_pressure(d["a"], d["b"], np.exp(d["lnsp"][it]), d["level"])
    phi = E.anchor(E.full_geopotential(d["t"][it], ph), ph, np.stack([z[(100,) + keys[i]] for i in it]), 10000.0)
    zg = E.geometric_height(phi)
    out = []
    lat2, lon2 = np.meshgrid(d["lat"], d["lon"], indexing="ij")
    for j, i in enumerate(it):
        ok = np.flatnonzero((np.exp(d["lnsp"][i]) > 95000.0).ravel())
        pick = rng.choice(ok, min(NPT, len(ok)), replace=False)
        ia, io = np.unravel_index(pick, lat2.shape)
        zz = zg[j][:, ia, io].T[:, ::-1]                              # (n, nl) increasing height
        prof = {}
        for v in ("t", "u", "v"):
            xx = d[v][i][:, ia, io].T[:, ::-1]
            prof[v] = np.stack([np.interp(ZH, zz[r], xx[r], left=np.nan, right=np.nan) for r in range(len(pick))])
        out.append(dict(time=np.full(len(pick), d["time"][i]), lat=lat2[ia, io], lon=lon2[ia, io], **prof))
    return {k: np.concatenate([o[k] for o in out]) for k in out[0]}


def msis_T(time, lat, lon):
    from pymsis import msis
    n, k = len(time), len(H_KM)
    dt = np.repeat(np.asarray(time, "datetime64[s]"), k)
    o = msis.calculate(dt, np.repeat(lon, k), np.repeat(lat, k), np.tile(H_KM, n), np.full(n * k, 150.0),
                       np.full(n * k, 150.0), np.full((n * k, 7), 4.0), version=2.1)
    return np.asarray(o, float)[:, 10].reshape(n, k)


def band_idx(b):
    lo, hi = BANDS[b]
    return np.flatnonzero((H_KM >= lo) & (H_KM <= hi))


def boot(a, b, tkey, nb=400):
    """MAE ratio a / b - 1 (%) with a time-block bootstrap; a, b per-profile absolute errors (n,)."""
    ut, inv = np.unique(tkey, return_inverse=True)
    sa, sb = np.bincount(inv, a), np.bincount(inv, b)
    out = []
    for j in range(nb):
        k = np.random.default_rng(11 + j).integers(0, len(ut), len(ut))
        out.append(100 * (sa[k].sum() / sb[k].sum() - 1))
    return 100 * (a.sum() / b.sum() - 1), np.percentile(out, [2.5, 97.5])


def fair_crps(x, y):
    m = x.shape[1]
    return np.abs(x - y[:, None]).mean(1) - np.abs(x[:, :, None] - x[:, None, :]).sum((1, 2)) / (2 * m * (m - 1))


ZMAXC = sys.argv[sys.argv.index("--zmax-complete") + 1] if "--zmax-complete" in sys.argv else None
FILL16 = "--fill16" in sys.argv
TAG = ("d" if FILL16 else "c") if ZMAXC else ""


def main():
    rng = np.random.default_rng(0)
    cache = "data/kit/v3/v3_17_truth_cache.npz"            # the loaded 2023 truth (slow GRIB read); rebuilt if absent
    if os.path.exists(cache):
        with np.load(cache) as c:
            d = {k: c[k] for k in c.files}
        print(f"  truth from cache {cache}", flush=True)
    else:
        z = z_anchor("data/raw/era5_ml_z/2023.grib")
        parts = []
        for mth in range(1, 13):
            p = f"data/raw/era5_ml/2023/2023-{mth:02d}.grib"
            parts.append(truth_month(p, z, rng)); print(f"  2023-{mth:02d}: {len(parts[-1]['lat'])} profiles", flush=True)
        d = {k: np.concatenate([q[k] for q in parts]) for k in parts[0]}
        np.savez(cache, **d)
    if FILL16:                                              # --fill16 (run d): 16 km lies below model level 62 in the tropics -> 2 x17 - x18 where missing
        for k in ("t", "u", "v"):
            m = np.isnan(d[k][:, 0]); d[k][m, 0] = 2 * d[k][m, 1] - d[k][m, 2]
        print(f"  16 km extrapolated from 17-18 km in {int(m.sum())} profiles ({np.mean(np.abs(d['lat'][m]) < 23.5):.0%} tropical)")
    zc = float(ZMAXC) if ZMAXC else 1e9                   # --zmax-complete KM: complete only up to KM (run c: 70, keeps the tropics; 72-78 by nanmean)
    kc = H_KM <= zc
    ok = np.all(np.isfinite(d["t"][:, kc]), 1) & np.all(np.isfinite(d["u"][:, kc]), 1) & np.all(np.isfinite(d["v"][:, kc]), 1)
    print(f"profiles {ok.size}, complete 16-{min(zc, H_KM[-1]):g} km {ok.sum()} ({ok.mean():.1%}); dropped by |lat| < 23.5: "
          f"{np.sum(~ok & (np.abs(d['lat']) < 23.5))}")
    d = {k: v[ok] for k, v in d.items()}
    n = len(d["lat"]); t = pd.DatetimeIndex(d["time"])
    T, U, V = d["t"], d["u"], d["v"]
    i16, i18 = 0, 2
    ie = np.array([int(np.flatnonzero(ZH == h)[0]) for h in EXT_M])
    i34 = int(np.flatnonzero(ZH == 34e3)[0])
    # strat_ext with the true 16-18 km state
    ext = StratExt()
    top = {"u": U[:, :3], "v": V[:, :3], "T": T[:, :3]}
    qbo = SX.qbo_at(SX.qbo_table(), d["time"])
    from tempest.output.strat_ext import features
    mu, sd = ext.predict(features(d["lat"], d["lon"], d["time"], np.zeros(n), top, qbo))
    ne = len(EXT_M)
    sm = {v: top[v][:, -1:] + mu[:, i * ne:(i + 1) * ne] for i, v in enumerate(("u", "v", "T"))}
    ens = [ext.sample(d["lat"], d["lon"], d["time"], np.zeros(n), top, qbo, seed=s) for s in range(20)]
    print("  MSIS ...", flush=True)
    Ms = msis_T(d["time"], d["lat"], d["lon"])
    std = std_temperature(ZH)
    arms = {}
    arms["E0"] = T[:, [i18]] + (std - std[i18])[None]
    e1 = arms["E0"].copy(); e1[:, ie] = sm["T"]; e1[:, i34 + 1:] = sm["T"][:, -1:] + (std[i34 + 1:] - std[i34])[None]
    arms["E1"] = e1
    arms["E2"] = T[:, [i18]] + Ms - Ms[:, [i18]]

    def e3(H):
        return Ms + (T[:, [i18]] - Ms[:, [i18]]) * np.exp(-np.clip(H_KM - 18.0, 0, None) / H)[None]

    def e4(H):
        x = e1.copy(); off = sm["T"][:, -1:] - Ms[:, [i34]]
        x[:, i34 + 1:] = Ms[:, i34 + 1:] + off * np.exp(-(H_KM[i34 + 1:] - 34.0) / H)[None]
        return x
    e5 = e1.copy(); e5[:, i34 + 1:] = sm["T"][:, -1:] + (Ms[:, i34 + 1:] - Ms[:, [i34]])
    arms["E5"] = e5
    tune = np.asarray(t.month <= 6); sc = ~tune
    hi = np.flatnonzero(H_KM >= 36)
    mae = lambda x, m, cols: np.nanmean(np.abs(x[m][:, cols] - T[m][:, cols]))  # noqa: E731
    h3 = min(HGRID, key=lambda H: mae(e3(H), tune, np.flatnonzero(H_KM >= 19)))
    h4 = min(HGRID, key=lambda H: mae(e4(H), tune, hi))
    print(f"  H picked on Jan-Jun: E3 {h3} km, E4 {h4} km")
    arms["E3"], arms["E4"] = e3(h3), e4(h4)
    arms = {k: arms[k] for k in ("E0", "E1", "E2", "E3", "E4", "E5")}
    tk = d["time"][sc]
    print("\n== T MAE (K), July-December 2023, by band (oracle 16-18 km state)")
    print("  band    " + "".join(f"{a:>8}" for a in arms))
    for b in BANDS:
        c = band_idx(b)
        print(f"  {b:7s} " + "".join(f"{mae(arms[a], sc, c):8.2f}" for a in arms))
    ce = band_idx("19-22").tolist() + band_idx("23-26").tolist() + band_idx("27-30").tolist() + band_idx("32-34").tolist()
    ce = np.array(ce)
    err = lambda x, cols: np.abs(x[sc][:, cols] - T[sc][:, cols]).mean(1)  # noqa: E731
    d1, c1 = boot(err(arms["E1"], ce), err(arms["E0"], ce), tk)
    print(f"\n  R1 T 19-34: E1 vs E0 {d1:+.2f} % (CI {c1[0]:+.2f} .. {c1[1]:+.2f})")
    ws_t = np.hypot(U, V)
    w0 = np.hypot(U[sc][:, ie] - U[sc][:, [i18]], V[sc][:, ie] - V[sc][:, [i18]]).mean(1)
    w1 = np.hypot(U[sc][:, ie] - sm["u"][sc], V[sc][:, ie] - sm["v"][sc]).mean(1)
    dw, cw = boot(w1, w0, tk)
    print(f"  R1 wind vector error 19-34: W1 vs W0 {dw:+.2f} % (CI {cw[0]:+.2f} .. {cw[1]:+.2f}); W0 {w0.mean():.2f} m/s, W1 {w1.mean():.2f} m/s")
    for v, X in (("T", T), ("u", U), ("v", V)):
        xs = np.stack([e[v] for e in ens], 1)[sc]                     # (n, 20, ne)
        cr = np.mean([fair_crps(xs[:, :, j], X[sc][:, ie[j]]).mean() for j in range(ne)])
        base = (np.abs(X[sc][:, ie] - X[sc][:, [i18]]) if v != "T" else np.abs(arms["E0"][sc][:, ie] - X[sc][:, ie])).mean()
        print(f"  strat_ext 20-member CRPS {v}: {cr:.3f} vs default (deterministic MAE) {base:.3f}")
    r1 = c1[1] < 0 and cw[1] < 0
    c70 = band_idx("36-50").tolist() + band_idx("52-70").tolist(); c70 = np.array(c70)
    best = min(("E2", "E3", "E4", "E5"), key=lambda a: err(arms[a], c70).mean())
    dA, cA = boot(err(arms[best], c70), err(arms["E0"], c70), tk)
    dB, cB = boot(err(arms[best], c70), err(arms["E1"], c70), tk)
    print(f"  R2 36-70 km: best MSIS arm {best} vs E0 {dA:+.2f} % (CI {cA[0]:+.2f} .. {cA[1]:+.2f}); vs E1 {dB:+.2f} % (CI {cB[0]:+.2f} .. {cB[1]:+.2f})")
    r2 = dA <= -10 and dB <= -10 and cA[1] < 0 and cB[1] < 0
    lat = np.abs(d["lat"][sc])
    for lo, hh in ((0, 23.5), (23.5, 50), (50, 90)):
        k = (lat >= lo) & (lat < hh)
        if k.any():
            print(f"  |lat| {lo:4.1f}-{hh:4.1f} (n {k.sum()}): 36-70 km MAE E0 {err(arms['E0'], c70)[k].mean():.2f}  E1 "
                  f"{err(arms['E1'], c70)[k].mean():.2f}  {best} {err(arms[best], c70)[k].mean():.2f}")
    print(f"\nR1 {'PASS' if r1 else 'FAIL'} (strat_ext 19-34 km)   R2 {'PASS' if r2 else 'FAIL'} (lower MSIS splice; best {best})")
    np.savez(f"data/kit/v3/v3_17{TAG}_upper_truth.npz", heights_km=H_KM, **{f"mae_{a}": np.nanmean(np.abs(arms[a][sc] - T[sc]), 0) for a in arms},
             h3=h3, h4=h4, best=best, n=sc.sum())


if __name__ == "__main__":
    main()
