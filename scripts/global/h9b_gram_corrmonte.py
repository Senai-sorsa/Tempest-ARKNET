"""H9b (MASTER_PLAN §4.3b, OPEN-05 gate): Earth-GRAM 2024b CorrMonte on the same IGRA lag pairs as H9a.

GRAM's EarthCorrMonte.exe runs a nominal profile at t0, then N profiles at t0 + CorrDeltaHours whose small-scale perturbations
are correlated with the nominal's (large-scale perturbations are shared exactly, the mean is NOT moved to t0 + lag: checked,
Temperature_K identical). Member differences x(t0 + lag) - x(t0) are scored like H9a (ensemble CRPS of the observed difference,
spread ratio). Two GRAM arms:
  gram       CorrMonte as shipped;
  gram_dmean + the change of the GRAM mean from the t0 to the t1 MERRA-2 slot (one plain EarthGRAM run at t1), GRAM's best case.
Members: SEEDS CorrMonte calls x PER samples, so the difference ensemble mixes SEEDS nominals (one nominal alone would score the
conditional, not the pair, distribution). GRAM heights are station elevation + the 44 AGL heights, MERRA-2 source.
Pairs: h9a_lag_pairs.find_pairs with the same arguments (years <= 2021, no holdout). GRAM runs go to data/earthgram/runs (git-ignored).
    python scripts/global/h9b_gram_corrmonte.py --lag 6 [--pairs 400] [--out results/H9/h9b_lag6.csv]
"""
import argparse, os, shutil, subprocess, sys
import numpy as np, pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global"), os.path.join(ROOT, "new_plan_kit")]
import earthgram_global as EG
import earthgram2024 as E
from h9a_lag_pairs import BANDS, crps_ens, find_pairs
from b9_earthgram_run import geocentric

SEEDS, PER = 10, 10
CM_EXE = os.path.join(E.GRAM, "Windows", "EarthCorrMonte.exe")


def call(exe, wd, nl, hts, lat, lon, files):
    """one GRAM call -> {file: DataFrame}; heights checked."""
    with open(os.path.join(wd, "trj.txt"), "w") as f:
        for z in hts:
            f.write(f"{0.0:10.3f} {z / 1000:10.4f} {lat:10.4f} {lon:10.4f}\n")
    with open(os.path.join(wd, "nl.txt"), "w") as f:
        f.write(nl)
    for fn in files:
        if os.path.exists(os.path.join(wd, fn)):
            os.remove(os.path.join(wd, fn))
    r = subprocess.run([exe, "-file", "nl.txt"], capture_output=True, text=True, cwd=wd, timeout=600)
    if r.returncode or not all(os.path.exists(os.path.join(wd, fn)) for fn in files):
        raise RuntimeError(f"GRAM failed (rc {r.returncode}): {(r.stdout + r.stderr)[-400:]}")
    out = {fn: pd.read_csv(os.path.join(wd, fn)) for fn in files}
    for d in out.values():
        assert np.allclose(d["Height_km"].to_numpy().reshape(-1, len(hts)), hts / 1000, atol=1e-3)
    return out


def gram_year(y):
    """GRAM 2024b SPICE kernels start in 2000: older years fail ('one way light time', checked 1945-1999). The mean is the MERRA-2
    climatology, so the year only moves sun geometry; shortcut: same-leap-phase proxy 2000-2003, fine for <= 18 km."""
    return y if y >= 2000 else 2000 + y % 4


def cols(d, c, nh):
    return pd.to_numeric(d[c], errors="coerce").to_numpy(float).reshape(-1, nh)


def pair_members(wd, t0, lag, lat, lon, hts, k):
    """-> (D, dmean): D (SEEDS * PER, 3, nh) member differences (NaN where GRAM gives NaN), dmean (3, nh) mean change t0 -> t1."""
    nh = len(hts)
    fmt = lambda t, seed, mc: E.NAMELIST.format(gram=E.GRAM.replace("\\", "/"), base=E.BASE.replace("\\", "/"), mn=t.month, day=t.day,
                                                yr=gram_year(t.year), hr=t.hour, seed=seed, mc=mc, ncep=0)
    D = []
    for s in range(SEEDS):
        nl = fmt(t0, 1000 + 7919 * k + 104729 * s, PER).replace(" $END", f"  CorrMonte = 1\n  CorrDeltaHours = {lag}\n  CorrMean = 0\n $END")
        o = call(CM_EXE, wd, nl, hts, lat, lon, ["Nominal_out.csv", "out.csv"])
        D.append(np.stack([cols(o["out.csv"], c, nh) - cols(o["Nominal_out.csv"], c, nh) for c in E.OUTCOLS.values()], 1))
    mean_cols = ["EWWind_ms", "NSWind_ms", "Temperature_K"]                         # unperturbed GRAM mean, same order as OUTCOLS
    m0 = np.stack([cols(o["Nominal_out.csv"], c, nh)[0] for c in mean_cols])
    o1 = call(E.EXE, wd, fmt(t0 + pd.Timedelta(hours=lag), 1, 1), hts, lat, lon, ["out.csv"])
    m1 = np.stack([cols(o1["out.csv"], c, nh)[0] for c in mean_cols])
    return np.concatenate(D), m1 - m0


def summary(obs, crps, sd, H, arms):
    rows = []
    for vi, v in enumerate(EG.VARS):
        for lo, hi in BANDS:
            b = (H >= lo) & (H < hi)
            o = obs[:, vi, b]
            rms = float(np.sqrt(np.nanmean(o ** 2)))
            for a in arms:
                ok = np.isfinite(o) & np.isfinite(crps[a][:, vi, b])                # shortcut: GRAM NaN heights dropped, not retried
                rows.append(dict(var=v, band=f"{lo // 1000}-{hi // 1000} km", arm=a, n=int(ok.sum()),
                                 crps=float(crps[a][:, vi, b][ok].mean()), sd_ratio=float(sd[a][:, vi, b][ok].mean()) / rms, obs_rms=rms))
    return pd.DataFrame(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lag", type=int, default=6)
    ap.add_argument("--pairs", type=int, default=400)
    ap.add_argument("--per-station", type=int, default=2)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    dst = a.out or os.path.join(ROOT, "results", "H9", f"h9b_lag{a.lag}.csv")
    if os.path.exists(dst):
        raise SystemExit(f"{dst} exists: never overwritten")
    if not os.path.exists(CM_EXE):
        raise SystemExit(f"EarthCorrMonte not found at {CM_EXE}: set EARTHGRAM2024_DIR")
    from tempest.geo import holdout
    from tempest.ingest.igra_to_heights import load
    H = EG.heights(); nh = len(H)
    P = find_pairs(a.lag, a.pairs, a.per_station, a.seed)                          # same call as H9a -> same pairs
    holdout.check(lat=np.array([p[3] for p in P]), lon=np.array([p[4] for p in P]),
                  times=np.array([np.datetime64(p[5]) for p in P]), what="H9b pairs")
    print(f"{len(P)} pairs, lag {a.lag} h, {SEEDS} x {PER} GRAM members", flush=True)
    wd = os.path.join(ROOT, "data", "earthgram", "runs", f"h9b_lag{a.lag}")
    os.makedirs(wd, exist_ok=True)
    arms = ["gram", "gram_dmean"]
    obs = np.full((len(P), 3, nh), np.nan)
    crps = {r: np.full((len(P), 3, nh), np.nan) for r in arms}
    sd = {r: np.full((len(P), 3, nh), np.nan) for r in arms}
    cache, fails = {}, 0
    for k, (f, i0, i1, lat, lon, t0) in enumerate(P):
        d = cache.get(f) or load(f)
        cache = {f: d}
        obs[k] = np.stack([d[v][i1, :nh] - d[v][i0, :nh] for v in EG.VARS])
        try:
            D, dm = pair_members(wd, t0, a.lag, geocentric(lat), ((lon + 180) % 360) - 180, float(d["elev"][i0]) + H, k)
        except RuntimeError as err:                                                 # a GRAM crash costs one pair, logged
            fails += 1
            print(f"pair {k}: {err}", flush=True)
            continue
        for r, X in (("gram", D), ("gram_dmean", D + dm)):
            crps[r][k] = crps_ens(X, obs[k])
            sd[r][k] = X.std(0)
        if k % 50 == 0:
            print(f"{k}/{len(P)}", flush=True)
            if k:
                summary(obs[:k], {r: c[:k] for r, c in crps.items()}, {r: s[:k] for r, s in sd.items()}, H, arms).to_csv(
                    dst.replace(".csv", "_partial.csv"), index=False)
    df = summary(obs, crps, sd, H, arms)
    df.to_csv(dst, index=False)
    shutil.rmtree(wd, ignore_errors=True)
    print(f"{fails} pairs failed")
    print(df.pivot_table(index=["var", "band"], columns="arm", values="crps", sort=False).round(3).to_string())
    print(df.pivot_table(index=["var", "band"], columns="arm", values="sd_ratio", sort=False).round(2).to_string())
    print("wrote", dst)


if __name__ == "__main__":
    assert [gram_year(y) for y in (1996, 1999, 2000, 2021)] == [2000, 2003, 2000, 2021]   # leap phase kept
    main()
