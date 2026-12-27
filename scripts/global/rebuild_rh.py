"""RH on the rebuild bench (MASTER_PLAN §7 item 0; unblocks H5 / F2-RH). Same DEV cases, seeds and 100 members as rebuild_bench.py;
it only adds RH, as separate files (rebuild_bench.py and its outputs are untouched).
  python scripts/global/rebuild_rh.py truth                                       -> data/kit/rebuild/dev_truth_rh.npz (2024 rows NaN)
  python scripts/global/rebuild_rh.py clim                                        -> dev_clim_rh.npz (station balloons 1991-2020, as dev_clim)
  python scripts/global/rebuild_rh.py model --pt models/rebuild/X.pt --raw --model-out rh_X   (or no --pt: the bundle)
  python scripts/global/rebuild_rh.py score rh_t46c_wind_half rh_t59p_... [clim]  -> RH CRPS per band, DEV 2022-23, + misses
RH2 (2026-12-06): --tag b5 runs truth / model / score on the 2019-21 out-of-time set (rebuild_bench --tag b5 cases; default dev unchanged).
IGRA RH above ~10 km is unreliable (dry bias, missing); 12-18 km is printed but should not decide anything."""
import argparse, os, sys
import numpy as np, pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import earthgram_global as EG
import rebuild_bench as RB

BANDS = [(0, 1000), (1000, 5000), (5000, 12000), (12000, 18001)]
TRUTH, CLIM = os.path.join(RB.OUT, "dev_truth_rh.npz"), os.path.join(RB.OUT, "dev_clim_rh.npz")


def tag_set(tag):
    """-> (cases csv, RH truth file, scored years); never 2024-26."""
    if tag == "dev":
        return RB.CASES, TRUTH, (2022, 2023)
    if tag == "gru":                                           # GR1: GRUAN truth (rebuild_bench --tag gru cases holds RH too)
        return (*RB.case_files("gru"), (2022, 2023))
    assert tag == "b5"
    return RB.case_files("b5")[0], os.path.join(RB.OUT, "b5_truth_rh.npz"), RB.B5_YEARS


def new(f):
    if os.path.exists(f):
        raise SystemExit(f"{f} exists: never overwritten")
    return f


def cmd_truth(a):
    assert a.tag != "gru", "gru truth comes from rebuild_bench.py cases --tag gru"
    fc, ftr, yrs = tag_set(a.tag)
    c = pd.read_csv(fc)
    nh = len(EG.heights())
    y = np.full((len(c), nh), np.nan, np.float32)
    from tempest.ingest.igra_to_heights import load
    for s, g in c.groupby("station"):
        d = load(os.path.join(ROOT, "data", "igra_heights", s + ".npz"))
        t = pd.DatetimeIndex(d["time"])
        for i, r in zip(g.index, g.itertuples()):
            if r.year not in yrs:                             # 2024 is the confirmation year: never read here
                continue
            j = np.flatnonzero(t == pd.Timestamp(r.time_utc))
            assert len(j) == 1, f"{r.case}: {len(j)} soundings at that time"
            y[i] = d["RH"][j[0], :nh]
    np.savez_compressed(new(ftr), case=c.case.to_numpy(str), RH=y)
    print(f"wrote {ftr}: {np.isfinite(y).any(1).sum()} {a.tag} cases with RH, median {np.nanmedian(y):.1f}")


def cmd_clim(a):
    c = pd.read_csv(RB.CASES)
    EG.VARS = ("u", "v", "T", "RH")                            # clim_bank draws the same soundings as dev_clim (same rng calls)
    cb = EG.clim_bank(c, np.random.default_rng(1))
    np.savez_compressed(new(CLIM), case=c.case.to_numpy(str), RH=cb["RH"])
    print(f"wrote {CLIM}")


def cmd_model(a):
    new(os.path.join(RB.OUT, a.model_out + ".npz"))
    RB.EG.VARS = ("RH", "T") if a.with_t else ("RH",)                                       # cmd_model samples exactly as for u/v/T (seed = case index), keeps RH
    for k, v in dict(ix_fill0=False, obs=None, obs_file=None, obs_sigma=None, obs_year=2022, ztrop=None, qmc=False).items():   # audit AUD-024: RB.cmd_model reads these (ztrop: 0mg, fixed 0o7)
        vars(a).setdefault(k, v)
    RB.cmd_model(a)


def crps_nan(X, y):
    """X (M,) members (NaN allowed), y scalar -> fair CRPS over the finite members, NaN if < 10 members or y NaN."""
    X = X[np.isfinite(X)]
    if len(X) < 10 or not np.isfinite(y):
        return np.nan
    X = np.sort(X); m = len(X)
    return np.abs(X - y).mean() - (2 * np.arange(1, m + 1) - m - 1) @ X / (m * (m - 1))


def cmd_score(a):
    fc, ftr, yrs = tag_set(a.tag)
    c = pd.read_csv(fc)
    y = np.load(ftr)[a.var].astype(float)
    dev = c.year.isin(list(yrs)).to_numpy()
    H = EG.heights()
    arms = {n: np.load(CLIM if n == "clim" else os.path.join(RB.OUT, n + ".npz"))[a.var].astype(float) for n in a.arms}
    for n in a.arms:
        assert n == "clim" and a.tag == "dev" or list(np.load(os.path.join(RB.OUT, n + ".npz"))["case"]) == c.case.tolist(), f"{n}: other cases"
    ref = None
    print(f"{a.var} on {a.tag} {yrs[0]}-{yrs[-1]}, {dev.sum()} cases; CRPS per band (% vs {a.arms[0]}), 5-95 / 1-99 miss, mean bias, spread / rmse")
    for n, X in arms.items():
        cr = np.full(y.shape, np.nan)
        for i in np.flatnonzero(dev):
            for k in range(len(H)):
                cr[i, k] = crps_nan(X[i, :, k], y[i, k])
        ok = np.isfinite(cr)
        q = np.nanquantile(X, [.05, .95, .01, .99], axis=1)
        miss = lambda lo, hi: float(((y < lo) | (y > hi))[ok].mean())
        bias = np.nanmean(X, 1) - y
        line = []
        for lo, hi in BANDS:
            b = ok & ((H >= lo) & (H < hi))[None]
            line.append(cr[b].mean())
        ref = ref or line
        sp = np.nanstd(X, 1)
        print(f"{n:34s} " + "  ".join(f"{lo // 1000}-{hi // 1000} km {v:6.2f} ({100 * (v / r - 1):+5.1f}%)" for (lo, hi), v, r in zip(BANDS, line, ref))
              + f"  miss {miss(q[0], q[1]):.3f}/{miss(q[2], q[3]):.3f}  bias 0-5 km {np.nanmean(bias[ok & (H < 5000)[None]]):+.1f}"
              + f"  sd/rmse 0-5 km {np.nanmean(sp[ok & (H < 5000)[None]]) / np.sqrt(np.nanmean(bias[ok & (H < 5000)[None]] ** 2)):.2f}")


if __name__ == "__main__":
    _x = np.random.default_rng(0).normal(size=4000)
    assert abs(crps_nan(_x, 0.0) - (np.sqrt(2) - 1) / np.sqrt(np.pi)) < 0.02          # N(0,1) at 0: 0.2337
    assert np.isnan(crps_nan(np.r_[np.full(95, np.nan), np.ones(5)], 1.0))
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("truth", "clim", "model", "score"))
    ap.add_argument("arms", nargs="*")
    ap.add_argument("--bundle", default=os.path.join(ROOT, "models", "global", "bundle_v3"))
    ap.add_argument("--model-out", default="rh_dev_model")
    ap.add_argument("--pt")
    ap.add_argument("--tag", default="dev", choices=("dev", "b5", "gru"), help="RH2: b5 = 2019-21 out-of-time set (rebuild_bench --tag b5 cases); gru = DEV GRUAN truth (GR1)")
    ap.add_argument("--var", default="RH", choices=("RH", "u", "v", "T"), help="score: the variable (u/v/T arms = rebuild_bench model files; default RH)")
    ap.add_argument("--raw", action="store_true")
    ap.add_argument("--ztrop", help="as rebuild_bench.py (AUD-105, opt-in): tropopause table; give the one of the u/v/T bench, or the members differ")
    ap.add_argument("--oni", choices=("centred", "causal"), default="centred", help="as rebuild_bench.py (D-30, opt-in); give the form of the u/v/T bench")
    ap.add_argument("--with-t", action="store_true", help="model, opt-in: save T too, so a reader can check the members against the u/v/T bench file")
    ap.add_argument("--site-elev-input", action="store_true", help="as rebuild_bench.py (H1b, opt-in, with --pt); rebuild_bench.cmd_model reads it")
    a = ap.parse_args()
    {"truth": cmd_truth, "clim": cmd_clim, "model": cmd_model, "score": cmd_score}[a.cmd](a)
