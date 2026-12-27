"""D-27: which 100-300 m winds of the b5 balloons were reported, and the strong-wind thresholds that go with them.

Rule v1, fixed before any run is judged with it:
  reported   the raw IGRA report has a wind within max(15 m, 0.2 H) of the height H and a level on both sides of it (code 0 of balloon_wind_gaps.py);
             a line (code 1) and "not known" (code 255) are both left out, for the reference and the arm alike
  heights    100, 150, 200, 300 m; u and v only. All other heights, and all temperatures, are scored as before
  cells      CELLS below; layer sums (bwind) and the 1000 m - 10 m shear stay on all levels
  q90        at the four heights: the station's own reported winds of 2005-18; at the other heights the frozen 2019-21 file as before.
             fewer than MIN_REPORTS reports: no threshold, the station is left out of the strong-wind cell at that height
  size       a 100-300 m number is read only with >= MIN_CASES cases from >= MIN_STATIONS stations
  python scripts/global/reported_wind.py build [--out F]   write the file from the raw reports, about 2 min, one core (refuses to overwrite)
  python scripts/global/reported_wind.py check [--out F]   print the counts of a file
Use: v3_screen_score.py --reported F"""
import argparse
import hashlib
import json
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
VERSION = "reported_wind_2019-21_v1"
PATH = os.path.join("configs", "scoring", VERSION + ".json")
HEIGHTS = (100., 150., 200., 300.)
FIT = (2005, 2018)
FLIGHTS = 1500                                  # flights per station read for the q90, evenly spread over FIT
MIN_REPORTS, MIN_CASES, MIN_STATIONS = 20, 300, 20
CELLS = ("crps u 0-1 km", "crps v 0-1 km", "vario u", "vario v", "tw spd>q90 0-1 km", "wind direction")


def digest(d):
    return hashlib.sha256(json.dumps({k: v for k, v in d.items() if k != "sha256"}, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def q90(spd, gap):
    """spd, gap (n, 4) -> four thresholds from the reported winds only, None below MIN_REPORTS"""
    a = np.where(gap == 0, spd, np.nan); n = np.isfinite(a).sum(0)
    return [round(float(np.nanquantile(a[:, j], .9)), 4) if n[j] >= MIN_REPORTS else None for j in range(a.shape[1])]


def build():
    import balloon_wind_gaps as BG
    import earthgram_global as EG
    import rebuild_bench as RB
    from tempest.geo import holdout
    c = pd.read_csv(RB.case_files("b5")[0]); H = np.asarray(EG.heights(), float); j = np.searchsorted(H, HEIGHTS); jb = np.searchsorted(BG.HB, HEIGHTS)
    if not c.year.between(2019, 2021).all() or np.any(holdout.locked_mask(c.lat.to_numpy(), c.lon.to_numpy())):
        raise SystemExit("b5 cases: a year outside 2019-21 or a holdout place")
    t_case = pd.to_datetime(c.time_utc).to_numpy("M8[h]"); gap = np.full((len(c), len(HEIGHTS)), 255, int); thr, n = {}, {}
    for sid in sorted(c.station.unique()):
        i = np.flatnonzero(c.station == sid)
        t, _, _, _, p = EG.load_station(os.path.join(ROOT, "data", "igra_heights", sid + ".npz"))
        k = np.flatnonzero((t.year >= FIT[0]) & (t.year <= FIT[1]) & np.isfinite(p["u"][:, j]).any(1))
        k = k[np.unique(np.linspace(0, len(k) - 1, min(len(k), FLIGHTS)).astype(int))] if len(k) else k
        spd = np.hypot(p["u"][k][:, j], p["v"][k][:, j]).astype(float); g = np.full(spd.shape, 255, int)
        _, r = BG.station((sid, np.arange(len(i) + len(k)), np.concatenate([t_case[i], t[k].to_numpy("M8[h]")])))
        if r is not None:
            row, full = r[0], np.full((len(i) + len(k), len(HEIGHTS)), 255, int); full[row] = r[3][:, jb]; gap[i], g = full[:len(i)], full[len(i):]
        thr[sid] = q90(spd, g); n[sid] = (np.isfinite(spd) & (g == 0)).sum(0).tolist(); print(sid, len(i), "cases", thr[sid], n[sid], flush=True)
    d = dict(version=VERSION, heights_m=list(HEIGHTS), fit_years=list(FIT), min_reports=MIN_REPORTS, case=c.case.tolist(), gap=gap.tolist(), q90=thr, reports=n)
    d["sha256"] = digest(d)
    return d


def load(path=PATH):
    with open(path, encoding="utf-8") as f:
        d = json.load(f)
    if d.get("version") != VERSION or digest(d) != d.get("sha256"):
        raise SystemExit(f"{path}: wrong version, or edited after it was built")
    return d


def apply(d, case, y, H, thr):
    """truth and thresholds on reported levels: (y', thr'), copies. y' has no u, v at the four heights where the balloon did not report."""
    pos = {k: i for i, k in enumerate(d["case"])}
    if set(case) - set(pos):
        raise SystemExit("the reported-level file does not hold all scored cases")
    g = np.array(d["gap"])[[pos[k] for k in case]]; j = [int(np.flatnonzero(np.asarray(H) == h)[0]) for h in d["heights_m"]]
    out = {v: a.copy() for v, a in y.items()}
    for v in "uv":
        out[v][:, j] = np.where(g == 0, out[v][:, j], np.nan)
    spd = {k: np.array(t, float) for k, t in thr["spd>q90"].items()}
    for k in spd:
        spd[k][j] = [np.nan if q is None else q for q in d["q90"].get(k, [None] * len(j))]
    return out, {**thr, "spd>q90": spd}


def near_ground(x, y, st, H, thr):
    """{name: per case} 100-300 m only, for the shown lines"""
    import earthgram_global as EG
    j = [int(np.flatnonzero(np.asarray(H) == h)[0]) for h in HEIGHTS]; t = np.array([thr["spd>q90"].get(s, np.full(len(H), np.nan)) for s in st])[:, j]
    xs, ys = (np.hypot(d["u"][..., j], d["v"][..., j]) for d in (x, y))
    r = {f"crps {v} 100-300 m": EG.crps(x[v][..., j], y[v][:, j]) for v in "uv"}
    r["tw spd>q90 100-300 m"] = EG.crps(np.maximum(xs, t[:, None]), np.maximum(ys, t))
    return {k: np.where(np.isfinite(a).any(1), np.nansum(a, 1) / np.maximum(np.isfinite(a).sum(1), 1), np.nan) for k, a in r.items()}


def counts(d, y, st, H):
    """{height: cases with a wind, reported, line, not known, stations with a reported wind}"""
    pos = [int(np.flatnonzero(np.asarray(H) == h)[0]) for h in d["heights_m"]]; g = np.array(d["gap"]); r = {}
    for m, (h, j) in enumerate(zip(d["heights_m"], pos)):
        ok = np.isfinite(y["u"][:, j]) & np.isfinite(y["v"][:, j])
        r[f"{h:.0f} m"] = dict(with_wind=int(ok.sum()), reported=int((ok & (g[:, m] == 0)).sum()), line=int((ok & (g[:, m] == 1)).sum()),
                               not_known=int((ok & (g[:, m] == 255)).sum()), stations=len(set(st[ok & (g[:, m] == 0)])))
    return r


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("cmd", choices=("build", "check")); ap.add_argument("--out", default=PATH)
    a = ap.parse_args()
    if a.cmd == "build":
        if os.path.exists(a.out):
            raise SystemExit(f"{a.out} exists: never overwritten")
        s = json.dumps(build(), separators=(",", ":")) + "\n"
        with open(a.out, "x", encoding="utf-8", newline="\n") as f:
            f.write(s)
    import rebuild_bench as RB
    import rebuild_exp as RE
    d = load(a.out); fc, ft = RB.case_files("b5"); z = np.load(ft); print(d["version"], "sha256", d["sha256"][:16])
    for h, r in counts(d, {v: z[v] for v in "uv"}, pd.read_csv(fc).station.to_numpy(str), RE.H).items():
        print(h, r)
