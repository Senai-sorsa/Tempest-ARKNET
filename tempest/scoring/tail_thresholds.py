"""Frozen tail thresholds (I-00a, dr.12, mr.01). The gate's 12 tail cells take the station q10 / q90 from the balloons being scored, which
rewards an ensemble that is too narrow. This file holds the same quantiles from the 2019-21 balloons of the same stations, fixed once.

  python -m tempest.scoring.tail_thresholds build [--out F]   write the file (refuses to overwrite: a new period or rule is a new version)
  python -m tempest.scoring.tail_thresholds check             recompute from the balloons and compare with the file
  ... --period fit2018 | fit2021                              opt-in (iss.13): thresholds from the fit years only (1991-2018 / 1991-2021), never from a
                                                              scored year, with the fit-year sd per height; own file, the 2019-21 file is not touched

load() checks the stored hash, so an edited file is an error. A station with < MIN_CASES balloons at a height has no threshold there (NaN);
the scorers leave such cases out of that cell for every arm alike."""
import argparse, hashlib, json, os
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
VERSION = "2019-21_v1"
PATH = os.path.join(ROOT, "configs", "scoring", f"tail_thresholds_{VERSION}.json")
YEARS = (2019, 2020, 2021)
MIN_CASES = 20
PERIODS = {"fit2018": (1991, 2018), "fit2021": (1991, 2021)}   # opt-in fit-year files: screens (fit <= 2018) and DEV 2022-23 (fit <= 2021)
CELLS = (("spd>q90", "spd", .9), ("T>q90", "T", .9), ("T<q10", "T", .1))


def quantiles(u, v, T, station, heights, q=.9):
    """-> {cell: {station: [one per height]}} for the three tail types."""
    f = {"spd": np.hypot(u, v), "T": np.asarray(T)}
    out = {}
    for name, var, qq in CELLS:
        qq = q if qq > .5 else 1 - q
        out[name] = {}
        for k in np.unique(station):
            a = f[var][station == k]; n = np.isfinite(a).sum(0)
            t = np.full(len(heights), np.nan)
            ok = n >= MIN_CASES
            if ok.any():
                t[ok] = np.nanquantile(a[:, ok], qq, 0)
            out[name][str(k)] = t
    return out


def digest(d):
    """hash of what decides a score: heights, quantile, years and every threshold (4 decimals, as stored)"""
    core = {k: d[k] for k in ("version", "years", "q", "min_cases", "heights_m", "thresholds") + (("sd",) if "sd" in d else ())}
    return hashlib.sha256(json.dumps(core, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def period_path(period):
    return PATH if period is None else os.path.join(ROOT, "configs", "scoring", f"tail_thresholds_{period}_v1.json")


def in_period(t, period):
    """mask of the times inside a fit period of PERIODS"""
    lo, hi = PERIODS[period]; y = np.asarray(t).astype("M8[Y]").astype(int) + 1970
    return (y >= lo) & (y <= hi)


def pack(thr, heights, q=.9, version=None, years=None, **meta):
    r = lambda a: [None if not np.isfinite(x) else round(float(x), 4) for x in a]
    d = dict(version=version or VERSION, years=list(years or YEARS), q=q, min_cases=MIN_CASES, heights_m=[float(h) for h in heights],
             thresholds={c: {k: r(t) for k, t in s.items()} for c, s in thr.items()}, **meta)
    d["sha256"] = digest(d)
    return d


def load(path=None):
    """-> {"version", "sha256", "heights_m", "thresholds": {cell: {station: array}}}; raises when the content does not match its hash"""
    with open(path or PATH, encoding="utf-8") as f:
        d = json.load(f)
    if digest(d) != d.get("sha256"):
        raise ValueError(f"tail thresholds {path or PATH}: content does not match its sha256 (never edit the file; build a new version)")
    d["thresholds"] = {c: {k: np.array([np.nan if x is None else x for x in t], float) for k, t in s.items()} for c, s in d["thresholds"].items()}
    return d


def from_balloons():
    import pandas as pd
    R = os.path.join(ROOT, "data", "kit", "rebuild")
    c = pd.read_csv(os.path.join(R, "b5_cases.csv")); z = np.load(os.path.join(R, "b5_truth.npz"))
    assert list(z["case"]) == c.case.astype(str).tolist()
    k = c.year.isin(YEARS).to_numpy()                              # 2019-21 only
    from tempest.geo import holdout
    m = holdout.locked_mask(c.lat.to_numpy(), c.lon.to_numpy())
    if np.any(np.asarray(m)[k]):
        raise ValueError("a holdout station is in the 2019-21 balloon set")
    import sys; sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
    import earthgram_global as EG
    H = EG.heights()
    with open(os.path.join(R, "b5_truth.npz"), "rb") as f:
        src = hashlib.sha256(f.read()).hexdigest()
    return pack(quantiles(*(z[v][k].astype(float) for v in ("u", "v", "T")), c.station.astype(str).to_numpy()[k], H), H,
                source="data/kit/rebuild/b5_truth.npz", source_sha256=src, n_cases=int(k.sum()))


def from_fit_years(period):
    """thresholds and per-height sd of the b5 stations from their own soundings inside the fit period only"""
    import pandas as pd
    import sys; sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
    import earthgram_global as EG
    from tempest.geo import holdout
    c = pd.read_csv(os.path.join(ROOT, "data", "kit", "rebuild", "b5_cases.csv")); H = EG.heights()
    if np.any(np.asarray(holdout.locked_mask(c.lat.to_numpy(), c.lon.to_numpy()))):
        raise ValueError("a holdout station is in the balloon set")
    thr = {k: {} for k, _, _ in CELLS}; sd = {v: [] for v in "uvT"}; n = 0
    for st in sorted(c.station.astype(str).unique()):
        t, _, _, _, p = EG.load_station(os.path.join(ROOT, "data", "igra_heights", st + ".npz"))
        k = in_period(t.to_numpy(), period) & EG.good(p); p = {v: p[v][k].astype(float) for v in "uvT"}; n += int(k.sum())
        for cell, s in quantiles(p["u"], p["v"], p["T"], np.repeat(st, k.sum()), H).items():
            thr[cell].update(s)
        for v in "uvT":
            sd[v].append(np.nanvar(p[v], 0))
    sd = {v: [round(float(x), 4) for x in np.sqrt(np.nanmean(s, 0))] for v, s in sd.items()}      # within-station sd, stations weighted alike
    return pack(thr, H, version=f"{period}_v1", years=PERIODS[period], sd=sd, source="data/igra_heights, soundings of the b5 stations inside the period", n_cases=n)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("cmd", choices=("build", "check")); ap.add_argument("--out")
    ap.add_argument("--period", choices=tuple(PERIODS), help="fit-year thresholds in their own file (default: the frozen 2019-21 file)"); a = ap.parse_args()
    a.out = a.out or period_path(a.period); d = from_fit_years(a.period) if a.period else from_balloons()
    if a.cmd == "build":
        os.makedirs(os.path.dirname(a.out), exist_ok=True)
        with open(a.out, "x", encoding="utf-8", newline="\n") as f:
            json.dump(d, f, separators=(",", ":")); f.write("\n")
    s = load(a.out)
    miss = {c: sum(int(np.isnan(t).any()) for t in v.values()) for c, v in s["thresholds"].items()}
    print(f"{a.cmd}: {s['version']} sha256 {s['sha256'][:16]} stations {len(s['thresholds']['T>q90'])} cases {s['n_cases']} "
          f"stations with a missing height {miss}; {'matches the balloons' if s['sha256'] == d['sha256'] else 'DIFFERS from the balloons'}")
    raise SystemExit(0 if s["sha256"] == d["sha256"] else 1)
