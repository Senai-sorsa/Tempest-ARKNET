"""Scorecard: generator vs climatology on the held-out years, in physical units.

    python -m tempest.scoring.score --model models/generator_pilot.pt --data data/train/pilot.npz
                                    [--rows 5000] [--m 50] [--device cpu]

For each held-out row (the last `val_years` years, as in training) it draws m samples four ways:
- climatology: real training-year rows from the same grid point, calendar month and 2-hour solar-time bin
- gauss: monthly mean + correlated bell-curve spread per grid point, the way NASA Earth-GRAM / Range Reference
  Atmospheres build dispersions (the tool aerospace uses today; the bar to clear)
  (per grid point x month x 2-hour bin; month only where a bin has < 600 training rows)
- recent climatology (headline only): as climatology but from the 15 years before the test, so warming is in the bar
The HEADLINE table gives skill, best-guess error (median) and 99 % coverage with 95 % day-block bootstrap intervals.
- generator, drivers known: ONI, WWV, QBO as observed (upper bound, like a perfect seasonal forecast)
- generator, drivers unknown: drivers copied from random training rows of the same group (what a query
  years ahead gets: the model's spread then also covers ENSO/QBO uncertainty)
Per column: CRPS (lower is better), 90 % interval coverage (should be ~0.90) and skill = 1 - CRPS / CRPS_clim
(> 0 beats climatology). Variogram score (p = 0.5, Scheuerer & Hamill 2015) per variable checks profile shape:
shear and differences between heights, which CRPS per value cannot see. Truth is ERA5, not radiosondes: coverage against real soundings will be lower until the
phase 6 correction. Writes <model>.score.csv (every column), prints a summary by variable and height band, and saves
charts + tables in <model>_report/ (see scoring.report).
"""
import argparse
import os

import numpy as np
import pandas as pd

from tempest import par
from tempest.generator.features import FEATURES, drivers
from tempest.generator.sample import SURFACE, Sampler, clip_ranges, to_physical
from tempest.scoring import diag
from tempest.scoring.report import report
from tempest.profiles.to_heights import HEIGHTS, PROFILE

DRIVERS = ["oni", "wwv", "qbo30", "qbo50"]
BANDS = [(0, 1000), (1000, 5000), (5000, 12000), (12000, 18001)]


def crps_ensemble(x, y):
    """x (N, m, D) samples, y (N, D) truth -> (N, D) CRPS, exact for the m-member ensemble (sorted formula)."""
    x = np.sort(x, axis=1)
    m = x.shape[1]
    i = np.arange(1, m + 1)[None, :, None]
    return 2 / m ** 2 * ((x - y[:, None]) * (m * (y[:, None] < x) - i + 0.5)).sum(1)


def crps_fair(x, y):
    """AU-1: fair ensemble CRPS (Ferro 2014), spread term over m (m - 1) pairs instead of m^2: an ensemble of m values
    is no longer charged ~1/m of its CRPS, so a 75-row climatology pool and 199 model draws are judged alike. Same shapes."""
    x = np.sort(x, axis=1)
    m = x.shape[1]
    i = np.arange(1, m + 1)[None, :, None]
    return np.abs(x - y[:, None]).mean(1) - ((2 * i - m - 1) * x).sum(1) / max(m * (m - 1), 1)


def pool_scores(target, pools, keys_va, truth, conv=None):
    """AU-1: fair CRPS and median error of a climatology scored from its WHOLE pool, without replacement.
    pools: key -> target row indices of that group's pool; conv turns rows into physical units (default to_physical;
    sonde passes rows that already are). Returns (crps (N, D), mae (N, D), pool size R (N,))."""
    crps, mae, R = np.empty_like(truth, dtype=np.float64), np.empty_like(truth, dtype=np.float64), np.empty(len(truth), np.int64)

    def one(k):  # groups are independent: threaded over groups (par), each writes only its own rows
        sel = np.flatnonzero(keys_va == k)
        P = np.sort((conv or to_physical)(target[pools[k]]).astype(np.float64), axis=0)  # (R, D)
        r = len(P)
        spread_term = ((2 * np.arange(1, r + 1) - r - 1)[:, None] * P).sum(0) / max(r * (r - 1), 1)
        y = truth[sel].astype(np.float64)
        crps[sel] = np.stack([np.abs(P - yy).mean(0) for yy in y]) - spread_term
        mae[sel] = np.abs(np.median(P, 0) - y)
        R[sel] = r
    ks = np.unique(keys_va)
    par.blocks(lambda i, j: [one(k) for k in ks[i:j]], len(ks), 1)
    return crps, mae, R


def twcrps_ensemble(x, y, threshold):
    """M3: threshold-weighted CRPS for the upper tail (chaining function v(z) = max(z, threshold)): only differences above `threshold` count, so a forecast is judged on strong winds /
    extremes and not on the calm bulk. Same shapes as crps_ensemble; threshold in the units of x (a scalar, or an array broadcast against y). threshold = -inf gives the ordinary CRPS."""
    t = np.asarray(threshold, float)
    tx = t[..., None, :] if t.ndim == 2 else t              # blueprint A-18: (D,) already broadcasts on x (N, m, D); (N, D) needs the member axis
    return crps_ensemble(np.maximum(x, tx), np.maximum(y, t))


def coverage90(x, y, p=0.9):
    """Truth inside the ensemble's central p range: the k-th lowest to k-th highest of m samples, k = (1-p)/2 (m+1).
    A perfect ensemble then holds the truth (m+1-2k)/(m+1) of the time (= p when (1-p)/2 (m+1) is whole, e.g.
    m = 199 for 90 % and 99 %); interpolated quantiles undercount (a perfect m = 100 ensemble scores 0.97 at 99 %)."""
    m = x.shape[1]
    k = max(1, int(round((1 - p) / 2 * (m + 1))))
    out = np.empty(np.shape(y), bool)

    def blk(i, j):  # row blocks in threads (par): same order statistics per row
        s = np.partition(x[i:j], [k - 1, m - k], axis=1)
        out[i:j] = (y[i:j] >= s[:, k - 1]) & (y[i:j] <= s[:, m - k])
    par.blocks(blk, len(y), 64)
    return out


def variogram_score(x, y, p=0.5, chunk=25):
    """x (N, m, H) samples, y (N, H) truth -> (N,) variogram score over all height pairs. Lower is better.
    Row chunks run in threads (par); each row's score is computed as before."""
    out = np.empty(len(y))

    def blk(i, j):
        xs, ys = x[i:j], y[i:j]
        vy = np.abs(ys[:, :, None] - ys[:, None, :]) ** p
        vx = (np.abs(xs[:, :, :, None] - xs[:, :, None, :]) ** p).mean(1)
        out[i:j] = ((vy - vx) ** 2).sum((1, 2)) / 2
    par.blocks(blk, len(y), chunk)
    return out


def gaussian_samples(x, n, m, rng):
    """x (R, D) physical training rows of one group -> (n, m, D) draws from their mean + full covariance."""
    mu, sd = x.mean(0), x.std(0) + 1e-9
    c = np.nan_to_num(np.corrcoef((x - mu) / sd, rowvar=False))   # sweep (item-28 pattern): a constant column gave NaN and made every draw NaN
    np.fill_diagonal(c, 1.0)
    L = np.linalg.cholesky(c + 1e-6 * np.eye(x.shape[1]))
    return clip_ranges(mu + (rng.standard_normal((n, m, x.shape[1])) @ L.T) * sd)


def gauss15_samples(keys, rec, va, tr, target, m, rng, min_rows=300):
    """AU-7: Gaussian baseline of the RECENT climate: mean + covariance from the clim15 rows `rec` (last 15 years before the test) of the
    same grid point x month x 2-hour bin; under min_rows rows the grid point x month of `rec`; if that is empty, of all training rows `tr`."""
    out = None
    cnt = np.bincount(keys[rec], minlength=keys.max() + 1)
    gk = np.where(cnt[keys] >= min_rows, keys, -1 - keys // 12)
    for g in np.unique(gk[va]):
        if g >= 0:
            rows = rec[keys[rec] == g]
        else:
            rows = rec[keys[rec] // 12 == -1 - g]
            rows = rows if len(rows) else tr[keys[tr] // 12 == -1 - g]
        rows = np.sort(rng.choice(rows, min(len(rows), 3000), replace=False))
        sel = np.flatnonzero(gk[va] == g)
        x = gaussian_samples(to_physical(target[rows]).astype(np.float64), len(sel), m, rng)
        out = np.empty((len(va), m, x.shape[-1]), x.dtype) if out is None else out
        out[sel] = x
    return out


def group_keys(cond):
    """Grid point x calendar month x 2-hour solar-time bin, from the feature columns."""
    c = {k: cond[:, FEATURES.index(k)] for k in FEATURES}
    _, point = np.unique(np.round(np.stack([c["lat"], c["lon"]], 1), 3), axis=0, return_inverse=True)
    month = (np.arctan2(c["doy_sin"], c["doy_cos"]) % (2 * np.pi) / (2 * np.pi) * 12).astype(int) % 12
    hbin = (np.arctan2(c["hour_sin"], c["hour_cos"]) % (2 * np.pi) / (2 * np.pi) * 12).astype(int) % 12
    return point.ravel().astype(np.int64) * 144 + month * 12 + hbin


def band_masks():
    """(var, band label, boolean mask over the physical columns) for every variable x height band and surface field."""
    n, names = len(HEIGHTS), physical_names()
    out = []
    for i, v in enumerate(PROFILE):
        for b0, b1 in BANDS:
            sel = np.zeros(len(names), bool)
            sel[i * n:(i + 1) * n] = (HEIGHTS >= b0) & (HEIGHTS < b1)
            out.append((v, f"{b0 / 1000:g}-{min(b1, 18000) / 1000:g} km", sel))
    return out + [(s, "surface", np.array([c == s for c in names])) for s in SURFACE]


def var_slices():
    n = len(HEIGHTS)
    return [(v, slice(i * n, (i + 1) * n)) for i, v in enumerate(PROFILE)] + [(s, slice(len(PROFILE) * n + j, len(PROFILE) * n + j + 1)) for j, s in enumerate(SURFACE)]


def physical_names():
    return [f"{v}_{int(h)}" for v in PROFILE for h in HEIGHTS] + SURFACE


def PROFILE_T_START(profile, heights):
    """First column of the temperature block in the physical vector."""
    return profile.index("T") * len(heights)


def refuse_locked(top, what):
    """V3 s1.05: refuse to read rows through year `top` when it is a locked test year (2024-25 need TEMPEST_FINAL_GLOBAL=1; 2026 never)."""
    if top >= 2026 or (top >= 2024 and os.environ.get("TEMPEST_FINAL_GLOBAL") != "1"):
        raise SystemExit(f"{what}: rows through {top} would read locked test years (pass --last-test-year 2023; 2024-25 need TEMPEST_FINAL_GLOBAL=1; 2026 never)")


def main():
    import torch   # s2.02: torch-side imports live in main(), so band_masks / physical_names load in the torch-free runtime

    from tempest.calibrate import spread, trust
    from tempest.generator.train import load_npz

    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", required=True)
    ap.add_argument("--data", required=True)
    ap.add_argument("--rows", type=int, default=5000)
    ap.add_argument("--m", type=int, help="samples per row (default: the calibration's m, else 50)")
    ap.add_argument("--device")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--qmc", action="store_true", help="L3-37: quasi-random (scrambled Sobol, sample.sobol_normal) generator noise instead of torch.randn; outputs get a _qmc suffix")
    ap.add_argument("--calib", help="range calibration from tempest.calibrate.spread (outputs get a _cal suffix)")
    ap.add_argument("--allow-cal-overlap", action="store_true", help="score even when the calibration was fitted on scored years (audit S2-03: refused by default)")
    ap.add_argument("--first-test-year", type=int, help="score only from this year (keep the calibration year out)")
    ap.add_argument("--last-test-year", type=int, help="score only up to this year; later years are not used at all")
    ap.add_argument("--seasonal", help="monthly width factors from tempest.calibrate.seasonal (needs --calib); outputs get a _seas suffix")
    ap.add_argument("--pooled-template", action="store_true", help="with --shuffle: dependence templates pooled over grid points (month x 2-hour bin) instead of the same grid point")
    ap.add_argument("--pit-damp", type=float, default=1.0, help="strength of --pit-recal in (0, 1]")
    ap.add_argument("--pit-recal", help="full PIT recalibration table (scripts/il86_fit.py): applied right after the range map; outputs get a _pit suffix")
    ap.add_argument("--template-cell", type=int, default=0, help="with --shuffle: dependence templates per block of N x N grid points (8 = 2 degrees)")
    ap.add_argument("--template-before-year", type=int, default=None, help="AU-14: with --template-cell / --pooled-template, templates from years before this one (the export uses 2021; default: the first test year, as before)")
    ap.add_argument("--debias", help="L3-34: per point x month x 4-hour-bin mean-error table from tempest.scoring.debias (needs --calib), applied after the calibration maps; outputs get a _debias suffix")
    ap.add_argument("--year-clamp", type=int, help="L14e: hold the year feature of the scored rows at this year (the straight-line year slopes are not extrapolated beyond it)")
    ap.add_argument("--year-shift", type=float, default=0.0, help="with --year-clamp: pooled warming, K per year, added to t2m and T up to 10 km for the years beyond the clamp")
    ap.add_argument("--shuffle-w", type=float, default=1.0, help="IL-161: with --shuffle, weight of the template ranks against the network's own order (1 = the plain Schaake shuffle)")
    ap.add_argument("--shuffle", action="store_true", help="Schaake shuffle: keep every column's samples, take the order across columns from the real climatology draws of the same group; outputs get a _shuf suffix")
    ap.add_argument("--blend-wind", help="IL-167 (opt-in): a second model checkpoint whose u, v columns replace the main model's, each range-calibrated with its own --blend-calib, BEFORE the shuffle and the maps; outputs get a _bw suffix")
    ap.add_argument("--blend-calib", help="range calibration of --blend-wind")
    ap.add_argument("--shear-map", help="shear-space quantile map from tempest.calibrate.shear_map (needs --calib); outputs get a _smap suffix")
    ap.add_argument("--lapse-map", help="IL-162: lapse-rate quantile map from tempest.calibrate.lapse_map, applied after the shuffle and the shear map; outputs get an _lmap suffix")
    ap.add_argument("--shift", help="median bias shift from tempest.calibrate.shift (needs --calib); outputs get a _shift suffix")
    ap.add_argument("--shear-tail", help="rare wind-shear patches from tempest.calibrate.shear_tail (needs --calib); outputs get a _stail suffix")
    ap.add_argument("--trust", help="trust-layer weights from tempest.calibrate.trust (needs --calib); blends the calibrated "
                    "samples toward the 15-year climatology where the model has no skill (outputs get a _trust suffix)")
    ap.add_argument("--driver-mode", choices=["analog", "ridge"], default="analog", help="how the 'unknown' set draws ONI/WWV/QBO: copied from random training rows of the "
                    "group (analog, default) or from the ridge index forecast made --driver-lead months earlier (what the tool serves)")
    ap.add_argument("--driver-lead", type=int, default=6, help="lead in months for --driver-mode ridge")
    ap.add_argument("--extras", action="store_true", help="also write PIT histograms, coverage at 50/80/90/99 %%, wind speed/"
                    "direction error and the worst months/columns to <stem>_extras_*.csv (old outputs unchanged)")
    ap.add_argument("--tail", action="store_true", help="IL-107: also write <stem>_tail.csv: threshold-weighted CRPS above the climatological 99th percentile (upper 1 %%) of the wind speed at 10 / 100 / 300 m / 1 / 3 km and of the 10 m - 1 km shear, model vs climatology, and the exceedance rates")
    ap.add_argument("--mc", action="store_true", help="also write the Monte Carlo checks of GLOBAL_PLAN §9 (tempest.scoring.mc) to <stem>_mc.csv")
    ap.add_argument("--stress", action="store_true", help="also write the season x ENSO x time-of-day stress table "
                    "(<stem>_stress.csv) and print the worst cells; read-only")
    ap.add_argument("--mask-filled", action="store_true", help="IL-143: leave the heights a dataset built with --fill-top filled (above fill_top_idx) out of the headline table; off = they count as before")
    ap.add_argument("--fair-baseline", action="store_true", default=True, help="AU-1 (DEFAULT since New_Plan 28.11 item 8; --plain-baseline = old scoring): fair CRPS for every set, and clim / clim15 CRPS and median error from the whole pool of the group without replacement (clim15 pools under 20 rows fall back to all years); the 199-draw arrays still feed shuffle, variogram, coverage, tail, mc, stress. Outputs get a _fair suffix")
    ap.add_argument("--plain-baseline", dest="fair_baseline", action="store_false", help="AU-1 off: plain CRPS and the 199-draw climatology pools (the scoring before 28.11 item 8; no _fair suffix)")
    ap.add_argument("--gauss15", action="store_true", help="AU-7 (opt-in): a second Gaussian baseline fitted on the clim15 rows (last 15 years before the test; month-only fallback under 300 rows); headline gets skill15_gauss15 and margin_gauss15_* beside the existing columns. Own random stream: every other number unchanged")
    ap.add_argument("--block-days", type=int, default=diag.BLOCK_DAYS, help="AU-4: headline intervals resample blocks of this many consecutive days (default %(default)s, from the lag autocorrelation of the daily skill; 1 = the old single-day bootstrap)")
    ap.add_argument("--daily", action="store_true", help="AU-4 step 0: also write <stem>_daily.csv: per day and headline band the row count and the summed CRPS of every set (for the day-to-day autocorrelation of the skill)")
    ap.add_argument("--joint", help="joint-band widths from tempest.calibrate.joint (needs --calib): also reports the "
                    "whole-profile coverage of the simultaneous 99 %% band (output only; samples are not changed)")
    ap.add_argument("--blend-dump", help="GLOBAL_PLAN §7 idea 3 (opt-in): write per-row DI / thr and band CRPS of the climatology rank blend at w = 0..1 to this .npz (tempest.scoring.clim_blend fit) and stop; no score files are written")
    ap.add_argument("--blend-aoa", help="with --blend-dump: AOA of the model's training rows (clim_blend aoa)")
    ap.add_argument("--clim-table", help="with --blend-dump: tempest.geo.clim_global table (training years only)")
    a = ap.parse_args()
    rng = np.random.default_rng(a.seed)
    torch.manual_seed(a.seed)  # the generator draws its noise with torch; unseeded, reruns differ by ~0.001 skill

    ckpt = torch.load(a.model, map_location="cpu", weights_only=True)
    sampler = Sampler(ckpt, device=a.device)
    histories = [c.get("history") for c in ckpt.get("members", [ckpt])]
    ckpt = ckpt.get("members", [ckpt])[0]
    d = load_npz(a.data)
    cond, year = np.array(d["cond"]), np.array(d["year"])  # into RAM: ~1M random row reads from a memmap crawl on the cluster file system (hours vs minutes), same numbers
    held = (year > year.max() - ckpt["cfg"]["val_years"]) & (year >= (a.first_test_year or 0)) & (year <= (a.last_test_year or 9999))
    if a.first_test_year:  # an explicit test window is used as given (walk-forward folds earlier than the last val_years); same result when it lies inside them
        held = (year >= a.first_test_year) & (year <= (a.last_test_year or 9999))
    refuse_locked(int(year[year <= (a.last_test_year or 9999)].max(initial=0)), "score")   # V3 s1.05: held-out and reference rows alike
    cal = spread.load(a.calib, a.model)
    if cal and "fit_year" in cal and int(cal["fit_year"]) >= int(year[held].min() if held.any() else 9999):  # audit #18: fit rows run through fit_year inclusive
        if not a.allow_cal_overlap:                                                                            # audit S2-03: fail closed
            raise SystemExit(f"calibration fitted through {int(cal['fit_year'])} overlaps the scored years (pass --allow-cal-overlap to score anyway)")
        print(f"WARNING: calibration fitted through {int(cal['fit_year'])} overlaps the scored years", flush=True)
    a.m = a.m or (int(cal["m"]) if cal else 50)
    sampler.qmc_m = a.m if a.qmc else 0
    keys = group_keys(cond)

    tr = np.flatnonzero(~held & (year <= (a.last_test_year or 9999)))
    tr = tr[np.argsort(keys[tr], kind="stable")]
    trk = keys[tr]
    va = rng.choice(np.flatnonzero(held), min(a.rows, int(held.sum())), replace=False)
    lo, hi = np.searchsorted(trk, keys[va], "left"), np.searchsorted(trk, keys[va], "right")
    ok = hi > lo
    va, lo, hi = va[ok], lo[ok], hi[ok]
    print(f"{len(va):,} held-out rows ({int((~ok).sum())} without a climatology group dropped), m = {a.m}", flush=True)

    draws = tr[lo[:, None] + (rng.random((len(va), a.m)) * (hi - lo)[:, None]).astype(np.int64)]  # (N, m)
    target = np.array(d["target"])
    truth = to_physical(target[va])
    clim = par.rows(to_physical, target[draws.ravel()], 4096).reshape(*draws.shape, -1)
    # fair baseline with warming: same groups, only the last 15 years before the test (all years if a group is empty)
    first = a.first_test_year or int(year[va].min())
    rec = tr[year[tr] >= first - 15]  # tr is sorted by key, so the subset is too
    lo2, hi2 = np.searchsorted(keys[rec], keys[va], "left"), np.searchsorted(keys[rec], keys[va], "right")
    dump = bool(a.blend_dump)  # the dump needs only the unknown members and the whole-pool climatology: skip the rest (CPU time)
    if dump and (a.blend_wind or a.trust or a.shuffle or a.seasonal or a.debias or a.pit_recal or a.shear_map or a.lapse_map
                 or a.shift or a.shear_tail or a.year_shift or a.gauss15 or a.driver_mode == "ridge"):
        raise SystemExit("--blend-dump takes --calib only (no other post-processing flags)")
    if not dump:
        d2 = rec[np.minimum(lo2[:, None] + (rng.random((len(va), a.m)) * (hi2 - lo2)[:, None]).astype(np.int64), len(rec) - 1)]
        d2 = np.where((hi2 > lo2)[:, None], d2, draws)
        clim15 = par.rows(to_physical, target[d2.ravel()], 4096).reshape(*d2.shape, -1)
        print(f"recent climatology {first - 15}-{first - 1}: {int((hi2 > lo2).mean() * 100)} % of rows have a group", flush=True)

    # grid point x month x 2-hour bin: a reference atmosphere also knows the hour; month only if the bin is thin
    gk = np.where(np.bincount(keys[tr], minlength=keys.max() + 1)[keys] >= 600, keys, -1 - keys // 12)
    trg = tr[np.argsort(gk[tr], kind="stable")]
    gauss = np.empty_like(clim)
    for g in ([] if dump else np.unique(gk[va])):
        rows = (trg[np.searchsorted(gk[trg], g, "left"):np.searchsorted(gk[trg], g, "right")] if g >= 0
                else tr[keys[tr] // 12 == -1 - g])
        rows = np.sort(rng.choice(rows, min(len(rows), 3000), replace=False))
        sel = np.flatnonzero(gk[va] == g)
        gauss[sel] = gaussian_samples(to_physical(target[rows]).astype(np.float64), len(sel), a.m, rng)
    gauss15 = gauss15_samples(keys, rec, va, tr, target, a.m, np.random.default_rng(a.seed + 15015)) if a.gauss15 else None

    rep = np.repeat(cond[va], a.m, axis=0)
    if a.year_clamp:   # L14e: the year slope is learned per place, season, hour and height; beyond the clamp year the feature stays at the clamp (optionally plus a pooled warming shift below)
        iy = FEATURES.index("year")
        rep[:, iy] = np.minimum(rep[:, iy], float(a.year_clamp))
    known = None if dump else sampler.profiles(rep).reshape(len(va), a.m, -1)  # dump: unknown only (torch noise then differs from the gate run by ~0.001 skill)
    if cal and not dump:
        known = spread.apply(cal, known)
    if a.blend_wind:                                                                 # IL-167: wind columns from a second model, same inputs, its own range calibration
        from tempest.generator.sample import HEIGHTS as _HB
        nuv = 2 * len(_HB)
        bsamp = Sampler(torch.load(a.blend_wind, map_location="cpu", weights_only=True), device=a.device)
        bcal = spread.load(a.blend_calib, a.blend_wind) if a.blend_calib else None
        bk = bsamp.profiles(rep).reshape(len(va), a.m, -1)
        known[..., :nuv] = (spread.apply(bcal, bk) if bcal else bk)[..., :nuv]
    dc = [FEATURES.index(k) for k in drivers()]  # oni, wwv, qbo (+ the ONI hinges and lag when the dataset has them)
    from tempest.generator.features import oracle_inputs
    if oracle_inputs():
        print(f"NOTE (audit S1-004): {oracle_inputs()} keep the target day's value in the drivers-unknown score (not redrawn): that score is optimistic", flush=True)
    if a.driver_mode == "ridge":
        from tempest.scoring import ridge_drivers
        ridge_drivers.fill(rep, cond[va], year[va], a.m, a.driver_lead, rng)
    else:
        rep[:, dc] = cond[draws.ravel()][:, dc]
    unknown = sampler.profiles(rep).reshape(len(va), a.m, -1)
    if cal:
        unknown = spread.apply(cal, unknown)
    if a.blend_wind:
        bu = bsamp.profiles(rep).reshape(len(va), a.m, -1)
        unknown[..., :nuv] = (spread.apply(bcal, bu) if bcal else bu)[..., :nuv]
    if a.year_clamp and a.year_shift:   # pooled warming (K per year) for t2m and the troposphere (T up to 10 km) for the years beyond the clamp
        from tempest.generator.sample import HEIGHTS as _H, PROFILE as _P
        nh = len(_H)
        cols = np.concatenate([[nh * len(_P)], PROFILE_T_START(_P, _H) + np.flatnonzero(np.asarray(_H) <= 10000.0)])
        dy = np.maximum(year[va].astype(float) - float(a.year_clamp), 0.0) * float(a.year_shift)
        for arr in (known, unknown):
            arr[..., cols] += dy[:, None, None]
    if a.pit_recal:
        from tempest.calibrate import pit_recal
        pt = dict(np.load(a.pit_recal))
        known, unknown = pit_recal.apply(pt, known, a.pit_damp), pit_recal.apply(pt, unknown, a.pit_damp)
    if a.seasonal:
        if not cal:
            raise SystemExit("--seasonal needs --calib")
        from tempest.calibrate import seasonal
        sw = dict(np.load(a.seasonal))
        mon = (keys[va] // 12) % 12 + 1
        known, unknown = seasonal.apply(sw, known, mon), seasonal.apply(sw, unknown, mon)
    if a.debias:  # L3-34: before trust, so the blend weights see the debiased model
        if not cal:
            raise SystemExit("--debias needs --calib")
        from tempest.scoring import debias
        dbt = dict(np.load(a.debias))
        debias.check_points(dbt, cond)
        known, unknown = debias.apply(dbt, known, keys[va]), debias.apply(dbt, unknown, keys[va])
    if a.trust:  # L3-33: before the shuffle and the shear-space maps, so they repair the joint shape the per-column blend breaks
        if not cal:
            raise SystemExit("--trust needs --calib")
        tw = trust.load(a.trust, a.model, a.calib)
        qpool = trust.ClimPool(keys, year, target, (first - int(tw["clim_years"]), first - 1), a.m)  # same window as clim15 above
        q = qpool.quantiles(keys[va])
        known, unknown = trust.apply_full(tw, known, q), trust.apply_full(tw, unknown, q)
    if a.shuffle:
        from tempest.calibrate import shuffle as shuf_mod
        tpl = clim
        t_before = a.template_before_year or a.first_test_year or int(year[va].min())
        if a.template_before_year:
            print(f"shuffle templates from years before {t_before} (--template-before-year)")
        if a.template_cell:                                                          # IL-95: templates per block of N x N grid points, as shipped in the tool
            tpl = shuf_mod.group_template(target, keys, year, va, a.m, np.random.default_rng(a.seed + 5), t_before, cell=a.template_cell, n_lon=shuf_mod.grid_n_lon(cond))
        if a.pooled_template:                                                        # IL-94: templates pooled over grid points, as shipped in the tool
            tpl = shuf_mod.group_template(target, keys, year, va, a.m, np.random.default_rng(a.seed + 5), t_before, pooled=True)
        known, unknown = shuf_mod.apply(known, tpl, a.shuffle_w), shuf_mod.apply(unknown, tpl, a.shuffle_w)
    if a.shear_map:
        if not cal:
            raise SystemExit("--shear-map needs --calib")
        from tempest.calibrate import shear_map
        smt = dict(np.load(a.shear_map))
        known, unknown = shear_map.apply(smt, known), shear_map.apply(smt, unknown)
    if a.lapse_map:   # IL-162: after the shuffle and the shear map, the order they were fitted in
        from tempest.calibrate import lapse_map
        lmt = dict(np.load(a.lapse_map))
        known, unknown = lapse_map.apply(lmt, known), lapse_map.apply(lmt, unknown)
    if a.shift:
        if not cal:
            raise SystemExit("--shift needs --calib")
        from tempest.calibrate import shift as shift_mod
        sh = dict(np.load(a.shift))
        mon_s = (keys[va] // 12) % 12 + 1
        known, unknown = shift_mod.apply(sh, known, mon_s), shift_mod.apply(sh, unknown, mon_s)
    if a.shear_tail:
        if not cal:
            raise SystemExit("--shear-tail needs --calib")
        from tempest.calibrate import shear_tail
        st, prng = dict(np.load(a.shear_tail)), np.random.default_rng(12345)
        known, unknown = shear_tail.apply(st, known, prng), shear_tail.apply(st, unknown, prng)
    fair = {}
    if a.fair_baseline:   # AU-1: per-row CRPS / median error arrays that replace the plain ones in the CSV and the headline
        kv = keys[va]
        p_all = {k: tr[l:h] for k, l, h in zip(kv, lo, hi)}
        p_15 = {k: (rec[l:h] if h - l >= 20 else p_all[k]) for k, l, h in zip(kv, lo2, hi2)}
        for name, pools in (("clim", p_all),) + ((() if dump else (("clim15", p_15),))):
            fair[f"crps_{name}"], fair[f"mae_{name}"], R = pool_scores(target, pools, kv, truth)
            print(f"AU-1 fair baseline {name}: whole-pool size R median {int(np.median(R))} (10-90 % {int(np.percentile(R, 10))}-{int(np.percentile(R, 90))})"
                  + (f"; {int(np.sum(hi2 - lo2 < 20))} rows with under 20 recent rows use the all-years pool" if name == "clim15" else ""), flush=True)
        for name, x in (() if dump else (("gauss", gauss), ("known", known), ("unknown", unknown)) + ((("gauss15", gauss15),) if a.gauss15 else ())):
            fair[f"crps_{name}"] = crps_fair(x, truth)
    if a.blend_dump:  # GLOBAL_PLAN §7 idea 3: per-row data for clim_blend fit; stops before any score file is written
        from tempest.scoring import clim_blend as cb
        from tempest.scoring.spatial import aoa_di
        if not (fair and a.blend_aoa and a.clim_table):
            raise SystemExit("--blend-dump needs --blend-aoa, --clim-table and the fair baseline")
        af, ctab = dict(np.load(a.blend_aoa)), dict(np.load(a.clim_table))
        if [str(x) for x in af["cond_names"]] != [str(x) for x in d["cond_names"]]:
            raise SystemExit(f"{a.blend_aoa}: input columns differ from {a.data}")
        sp0, oro_g = cb.grids(ctab)
        cv = {k: cond[va, FEATURES.index(k)] for k in ("lat", "lon", "elev_site")}
        q = cb.table_quantiles(ctab, sp0, oro_g, cv["lat"], cv["lon"], cv["elev_site"], np.asarray(d["row_time"])[va], a.m)
        bm = band_masks()
        M = cb.band_matrix(bm)
        os.makedirs(os.path.dirname(a.blend_dump) or ".", exist_ok=True)
        r = aoa_di(af, cond[va]) / float(af["thr"])
        med = lambda x: par.rows(lambda b: np.median(b, 1), x, 64)
        f32 = lambda x: np.asarray(x, np.float32)
        from tempest.geo.clim_global import _bilinear
        tmp = a.blend_dump.removesuffix(".npz") + ".tmp.npz"                         # renamed when complete: a job killed mid-write leaves no dump that looks done
        np.savez(tmp, r=r, crps=cb.blend_crps(unknown, q, truth, M).astype(np.float32),
                 crps_clim=(fair["crps_clim"] @ M).astype(np.float32), var=np.array([v for v, _, _ in bm]),
                 band=np.array([b for _, b, _ in bm]), fold=os.path.basename(a.blend_dump).removesuffix(".npz"),
                 # diagnostics (band means per row): median error of the model / station climatology / table, model spread
                 err_model=f32((med(unknown) - truth) @ M), sd_model=f32(par.rows(lambda b: b.std(1), unknown, 64) @ M),
                 err_clim=f32((med(clim) - truth) @ M), err_table=f32((q[:, a.m // 2] - truth) @ M),
                 lat=f32(cv["lat"]), lon=f32(cv["lon"]), elev=f32(cv["elev_site"]), year=np.asarray(year[va], np.int16),  # year: lets the rule be checked fit-2024 / test-2025
                 dz=f32(cv["elev_site"] - _bilinear(ctab, oro_g, cv["lat"], cv["lon"])))
        os.replace(tmp, a.blend_dump)
        print(f"wrote {a.blend_dump}: {len(va):,} rows, {float((r > 1).mean()):.1%} outside the AOA")
        return
    res = pd.DataFrame({"column": physical_names()})
    sets = [("clim", clim), ("gauss", gauss), ("known", known), ("unknown", unknown)]
    n = len(HEIGHTS)
    vs = pd.DataFrame([{"var": v, **{f"vs_{name}": variogram_score(x[..., i * n:(i + 1) * n], truth[:, i * n:(i + 1) * n]).mean()
                                     for name, x in sets}} for i, v in enumerate(PROFILE)])
    for name in ("gauss", "known", "unknown"):
        vs[f"vs_skill_{name}"] = 1 - vs[f"vs_{name}"] / vs["vs_clim"]
    for name, x in sets:
        res[f"crps_{name}"] = (fair[f"crps_{name}"] if fair else crps_ensemble(x, truth)).mean(0)
        res[f"cov90_{name}"] = coverage90(x, truth).mean(0)
        res[f"cov99_{name}"] = coverage90(x, truth, 0.99).mean(0)
        med = par.rows(lambda b: np.median(b, 1), x, 64)
        res[f"mae_{name}"] = fair[f"mae_{name}"].mean(0) if f"mae_{name}" in fair else np.abs(med - truth).mean(0)
        res[f"rmse_{name}"] = np.sqrt(((med - truth) ** 2).mean(0))
    for name in ("gauss", "known", "unknown"):
        res[f"skill_{name}"] = 1 - res[f"crps_{name}"] / res["crps_clim"]
    stem = a.model.rsplit(".", 1)[0] + ("_cal" + a.calib.rsplit(".calib", 1)[-1].removesuffix(".npz") if cal else "") + ("_debias" if a.debias else "") + ("_trust" if a.trust else "") + ("_seas" if a.seasonal else "") + ("_stail" if a.shear_tail else "") + ("_shift" if a.shift else "") + ("_smap" if a.shear_map else "") + ("_shuf" if a.shuffle else "") + ("pool" if a.shuffle and a.pooled_template else "") + (f"c{a.template_cell}" if a.shuffle and a.template_cell else "") + ("_ridge" if a.driver_mode == "ridge" else "") + ("_pit" if a.pit_recal else "") + ("_qmc" if a.qmc else "") + ("_lmap" if a.lapse_map else "") + ("_bw" if a.blend_wind else "") + (f"_yc{a.year_clamp}" if a.year_clamp else "") + (f"s{a.year_shift:g}" if a.year_clamp and a.year_shift else "") + ("_fair" if a.fair_baseline else "") + ("_g15" if a.gauss15 else "") + (f"_tb{a.template_before_year}" if a.shuffle and a.template_before_year else "")
    out = stem + ".score.csv"
    res.to_csv(out, index=False)

    rows = [(v, b, res[sel]) for v, b, sel in band_masks()]
    summary = pd.DataFrame([dict(var=v, band=b, crps_clim=r.crps_clim.mean(), crps_known=r.crps_known.mean(),
                                 skill_gauss=1 - r.crps_gauss.mean() / r.crps_clim.mean(),
                                 skill_known=1 - r.crps_known.mean() / r.crps_clim.mean(),
                                 skill_unknown=1 - r.crps_unknown.mean() / r.crps_clim.mean(),
                                 cov90_known=r.cov90_known.mean(), cov90_unknown=r.cov90_unknown.mean(),
                                 cov90_clim=r.cov90_clim.mean(), cov90_gauss=r.cov90_gauss.mean(),
                                 cov99_known=r.cov99_known.mean(), cov99_unknown=r.cov99_unknown.mean(),
                                 cov99_clim=r.cov99_clim.mean(), cov99_gauss=r.cov99_gauss.mean()) for v, b, r in rows])
    with pd.option_context("display.width", 200, "display.float_format", "{:.3f}".format):
        print(summary.to_string(index=False))
        print("\nbest-guess error (median of the samples vs the truth; physical units, lower is better):")
        print(pd.DataFrame([dict(var=v, band=b, mae_clim=r.mae_clim.mean(), mae_known=r.mae_known.mean(),
                                 rmse_clim=np.sqrt((r.rmse_clim ** 2).mean()), rmse_known=np.sqrt((r.rmse_known ** 2).mean()),
                                 mae_skill=1 - r.mae_known.mean() / r.mae_clim.mean()) for v, b, r in rows]).to_string(index=False))
        print("\nprofile shape (variogram score, skill vs climatology):")
        print(vs.to_string(index=False))
        # per-column 99 % coverage says nothing about whole profiles: share of rows with every height inside
        print("\nwhole-profile 99 % coverage (all 44 heights inside at once):  " + "  ".join(
            f"{v} {coverage90(known[..., i * n:(i + 1) * n], truth[:, i * n:(i + 1) * n], 0.99).all(1).mean():.3f}"
            f" (clim {coverage90(clim[..., i * n:(i + 1) * n], truth[:, i * n:(i + 1) * n], 0.99).all(1).mean():.3f})"
            for i, v in enumerate(PROFILE)))
    if a.joint:
        from tempest.calibrate import joint  # late import, only for the flag
        jt = joint.load(a.joint, a.model, a.calib)
        for mode, x in (("known", known), ("unknown", unknown)):
            lo_j, hi_j = joint.apply(jt[f"scale_{mode}"], x)
            ok = (truth[:, :lo_j.shape[1]] >= lo_j) & (truth[:, :lo_j.shape[1]] <= hi_j)
            print(f"JOINT band ({mode} drivers) whole-profile 99 % coverage: " + "  ".join(
                f"{v} {ok[:, i * n:(i + 1) * n].all(1).mean():.3f}" for i, v in enumerate(PROFILE)) +
                "   per-height coverage inside it: " + "  ".join(
                f"{v} {ok[:, i * n:(i + 1) * n].mean():.4f}" for i, v in enumerate(PROFILE)))
    print(f"wrote {out}")
    c = {k: cond[va, FEATURES.index(k)] for k in ("doy_sin", "doy_cos")}
    day = year[va].astype(np.int64) * 1000 + np.round(np.arctan2(c["doy_sin"], c["doy_cos"]) % (2 * np.pi) / (2 * np.pi) * 365.25).astype(np.int64)
    valid = None
    if a.mask_filled:
        if "fill_top_idx" not in d:
            raise SystemExit("--mask-filled needs a dataset built with --fill-top (it has no fill_top_idx)")
        valid = diag.valid_from_fill_top(np.asarray(d["fill_top_idx"])[va], truth.shape[1])
        print(f"--mask-filled: {1 - valid.mean():.1%} of the columns are filled heights and are left out of the headline")
    diag.print_headline(diag.headline(dict(sets, clim15=clim15, **({"gauss15": gauss15} if a.gauss15 else {})), truth, day, band_masks(), valid=valid, override=fair or None,
                                      daily=stem + "_daily.csv" if a.daily else None, block_days=a.block_days), stem + "_headline.csv")
    diag.report(stem, known, truth, physical_names(), band_masks(), (keys[va] // 12) % 12 + 1, var_slices())
    if a.extras:
        from tempest.scoring import extras  # late import, only for the flag
        extras.write(stem, unknown, truth, band_masks(), (keys[va] // 12) % 12 + 1, physical_names(), "unknown")
    if a.tail:                                                                       # IL-107: tail-weighted scores (skill15 resolves only about +-0.001 per seed; tail changes hide inside it)
        nh_ = len(HEIGHTS)
        def _fields(p):
            u_, v_ = p[..., :nh_], p[..., nh_:2 * nh_]
            out_ = {f"speed_{int(h)}m": np.hypot(u_[..., j], v_[..., j]) for j, h in enumerate(HEIGHTS) if h in (10.0, 100.0, 300.0, 1000.0, 3000.0)}
            j1 = int(np.argmin(np.abs(np.asarray(HEIGHTS) - 1000.0)))
            out_["shear_10m_1km"] = np.hypot(u_[..., j1] - u_[..., 0], v_[..., j1] - v_[..., 0])
            return out_
        fx, fc, ft = _fields(unknown), _fields(clim15), _fields(truth)
        trow = []
        for k_ in ft:
            t_ = float(np.quantile(fc[k_], 0.99))                                   # threshold: 99th percentile of the recent climatology pool
            tw = lambda ens: crps_ensemble(np.maximum(ens, t_)[..., None], np.maximum(ft[k_], t_)[:, None])[:, 0].mean()
            m_, c_ = tw(fx[k_]), tw(fc[k_])
            trow.append(dict(field=k_, threshold=t_, twcrps_model=m_, twcrps_clim=c_, tw_skill=1 - m_ / c_ if c_ > 0 else np.nan,
                             exceed_truth=float((ft[k_] > t_).mean()), exceed_model=float((fx[k_] > t_).mean()),
                             q99_truth=float(np.quantile(ft[k_], 0.99)), q99_model=float(np.quantile(fx[k_], 0.99)),          # G2-G4 shear gates (GLOBAL_PLAN): tail quantiles of model vs truth
                             q999_truth=float(np.quantile(ft[k_], 0.999)), q999_model=float(np.quantile(fx[k_], 0.999))))
        pd.DataFrame(trow).to_csv(stem + "_tail.csv", index=False)
        print(pd.DataFrame(trow).round(4).to_string(index=False), flush=True)
    if a.mc:
        from tempest.scoring import mc  # late import, only for the flag
        mc.write(stem, unknown, clim15, truth, cond[va], list(FEATURES), band_masks())
    if a.stress:
        from tempest.scoring import stress  # late import, only for the flag
        stress.write(stem, unknown, clim15, truth, cond[va], list(FEATURES), band_masks())
    rdir = stem + "_report"
    report(rdir, res, vs, (known < truth[:, None]).sum(1), (truth[:3], known[:3]), histories, PROFILE, HEIGHTS, SURFACE)
    summary.to_csv(f"{rdir}/summary.csv", index=False)
    print(f"wrote charts to {rdir}/")


if __name__ == "__main__":
    main()
