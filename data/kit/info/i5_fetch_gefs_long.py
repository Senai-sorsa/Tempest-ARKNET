"""I5 fetch (info): GEFS v12 reforecast control at leads 246-384 h (folder Days:10-16) at the 7,483 store points, 2019 only
(the GEFS judge year), to check the I1/I2 'near-clim by 16 d' extrapolation on real 11-16 d data. Reuses get/idx/decode
of scripts/global/fetch_d26_gefs.py (unchanged). Days:10-16 has one *_pres file per variable (no abv700 split).
Every 2nd start day, 2 random leads per start (6-hourly, 246-384). Packed with the same int16 codes as the HRES month.
  python -I data/kit/info/i5_fetch_gefs_long.py [--year 2019] [--every 2] [--first-month 1] [--last-month 12]
Writes data/raw/gefs_rf_long/c00/YYYYMM.npz via .part + os.replace; finished months are skipped.
--aligned (opt-in, 2026-12-11): the ERA5 store keeps one time a day at a rotating hour, so random leads rarely meet an
observation; instead take every lead 246-384 whose valid time is a store time (about 1 per start); use with --every 1 and
--out data/raw/gefs_rf_long_aligned/c00."""
import argparse, datetime as dt, os, sys, time, urllib.error
from concurrent.futures import ThreadPoolExecutor
import numpy as np
sys.path[:0] = [".", "scripts/global"]
import fetch_d26_gefs as F

OUT = "data/raw/gefs_rf_long/c00"


def one_start(s, leads, levels, il, jl):
    tag = f"{s:%Y}/{s:%Y%m%d%H}/c00/Days:10-16"
    try:
        F.get(f"{F.B}/{tag}/tmp_2m_{s:%Y%m%d%H}_c00.grib2.idx", None, 1)  # one try: a 404 here is the folder, not a glitch
    except urllib.error.HTTPError:
        tag = tag.replace("10-16", "10-35")  # Wednesday 11-member runs go to 35 d in one folder
    jobs = []
    for name, stem in F.UA.items():
        key = f"{tag}/{stem}_pres_{s:%Y%m%d%H}_c00.grib2"
        for a, b, lev, st in F.idx(key):
            if lev.endswith(" mb") and int(lev[:-3]) in levels:
                for L in leads:
                    if st == F.step_text(L):
                        jobs.append((name, levels.index(int(lev[:-3])), L, key, (a, b)))
    for name, (stem, want) in F.SFC.items():
        key = f"{tag}/{stem}_{s:%Y%m%d%H}_c00.grib2"
        for a, b, lev, st in F.idx(key):
            for L in leads:
                if lev == want and st == F.step_text(L):
                    jobs.append((name, None, L, key, (a, b)))
    q_miss = [lv for lv in levels if lv < 100]
    want = len(leads) * (5 * len(levels) + 4), len(leads) * (5 * len(levels) + 4 - len(q_miss))
    if len(jobs) not in want:
        raise LookupError(f"{s}: {len(jobs)} records, want one of {want}")
    with ThreadPoolExecutor(4) as ex:
        msgs = list(ex.map(lambda j: F.get(f"{F.B}/{j[3]}", j[4]), jobs))
    vals = [F.decode(m, il, jl) for m in msgs]
    out = {L: {} for L in leads}
    for (name, li, L, _, _), x in zip(jobs, vals):
        if li is None:
            out[L][name] = x
        else:
            out[L].setdefault(name, np.full((len(levels), len(il)), np.nan, np.float32))[li] = x * F.G if name == "z" else x
    for d in out.values():
        for lv in levels:
            if lv < 100 and not np.isfinite(d["q"][levels.index(lv)]).all():
                d["q"][levels.index(lv)] = d["q"][levels.index(100)]  # same shortcut as fetch_d26_gefs
    return out


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--year", type=int, default=2019); a.add_argument("--every", type=int, default=2)
    a.add_argument("--first-month", type=int, default=1); a.add_argument("--last-month", type=int, default=12)
    a.add_argument("--aligned", action="store_true"); a.add_argument("--out", default=OUT)
    a = a.parse_args()
    assert 2000 <= a.year <= 2019, "reforecast ends 2019 (and the locks forbid later years here anyway)"
    from tempest.geo import global_store as gs
    p = gs.points(); il, jl = p["ilat"].astype(int), p["ilon"].astype(int)
    os.makedirs(a.out, exist_ok=True)
    store_t = set()
    if a.aligned:
        for y, mm in [(a.year, k) for k in range(1, 13)] + [(a.year + 1, 1)]:
            f_ = os.path.join(gs.STORE, f"{y}-{mm:02d}.npz")
            if os.path.exists(f_):
                with np.load(f_) as z:
                    store_t |= set(np.asarray(z["valid_time"], "datetime64[h]").tolist())
    rng = np.random.default_rng(a.year)
    for m in range(a.first_month, a.last_month + 1):
        n = f"{a.year}{m:02d}"; fn = os.path.join(a.out, f"{n}.npz")
        with np.load(f"{F.HRES}/{n}.npz") as h:
            level, code = h["level"], h["code"]
        days = [dt.datetime(a.year, m, d) for d in range(1, 32, a.every) if d <= (dt.date(a.year + m // 12, m % 12 + 1, 1) - dt.timedelta(1)).day]
        picks = {s: sorted(rng.choice(np.arange(246, 385, 6), 2, replace=False).tolist()) for s in days}  # drawn always: same picks on resume
        if a.aligned:
            picks = {s: [L for L in range(246, 385, 6) if s + dt.timedelta(hours=L) in store_t] for s in days}
            assert all(s + dt.timedelta(hours=L) in store_t for s, Ls in picks.items() for L in Ls)
            picks = {s: Ls for s, Ls in picks.items() if Ls}
        if os.path.exists(fn):
            continue
        t0 = time.time(); levels = [int(x) for x in level]; cd = {c.split()[0]: (float(c.split()[1]), float(c.split()[2])) for c in code.astype(str)}
        rows, fields = [], {}
        for s, Ls in picks.items():
            try:
                got = one_start(s, Ls, levels, il, jl)
            except (LookupError, urllib.error.HTTPError) as e:  # archive gap or missing file: drop the start
                print(f"skip start {e}", flush=True); continue
            for L in Ls:
                fields[(s, L)] = got[L]; rows.append((s, L))
        if not rows:
            continue
        out = {"start": np.array([r[0] for r in rows], "datetime64[h]"), "lead_h": np.array([r[1] for r in rows], np.int16),
               "valid": np.array([r[0] + dt.timedelta(hours=r[1]) for r in rows], "datetime64[h]"), "level": level, "code": code}
        clipped = 0
        for nm in list(F.UA) + list(F.SFC):
            x = np.stack([fields[r][nm] for r in rows])
            assert np.isfinite(x).all(), f"{n} {nm}: missing values"
            sc, of = cd[nm]; q = np.round((x - of) / sc)
            clipped += int(((q < -32768) | (q > 32767)).sum()); out[nm] = np.clip(q, -32768, 32767).astype(np.int16)
        with open(fn + ".part", "wb") as f:
            np.savez(f, **out)
        os.replace(fn + ".part", fn)
        print(f"{n}: {len(rows)} records, {clipped} clipped, {time.time() - t0:.0f} s", flush=True)


if __name__ == "__main__":
    sys.exit(main())
