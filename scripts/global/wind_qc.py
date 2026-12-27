"""Physical check of the 10 m balloon wind, the same objective rule for every split (user, 2026-12-25; no row is picked by hand).

Rule: a 10 m wind above V_MAX = 60 m/s is dropped (u and v at 10 m set to NaN) unless the levels at 50-200 m support it: at least one
of them is finite and none differs from the 10 m wind vector by more than DV_MAX = 30 m/s. The LARGEST difference counts because the
levels in between are interpolated from the 10 m report itself, so the nearest one can seem to agree with a faulty value.
Only the 10 m level is touched. Years after 2023 are never judged or logged.

    python scripts/global/wind_qc.py --out data/kit/v3/wind_qc     # logs every dropped row: library, training pairs, case sets
Opt-in: `clean(u, v, heights)` returns new arrays; with no row over the limit they equal the input bit for bit."""
import argparse, glob, json, os, sys
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
V_MAX, DV_MAX, LO, HI, LAST_YEAR = 60.0, 30.0, 50.0, 200.0, 2023


def flag(u, v, heights):
    """u, v (N, H) in m/s, heights (H,) above ground -> (N,) True where the 10 m wind fails the rule. Values under -9000 count as missing."""
    h = np.asarray(heights, float); i = np.flatnonzero(h == 10.0)
    assert len(i) == 1, "needs exactly one 10 m level"
    u, v = (np.where(np.asarray(x, float) > -9000, np.asarray(x, float), np.nan) for x in (u, v))
    bad = np.zeros(len(u), bool)
    fast = np.flatnonzero(np.hypot(u[:, i[0]], v[:, i[0]]) > V_MAX)
    if len(fast):
        k = (h >= LO) & (h <= HI)
        dv = np.hypot(u[fast][:, k] - u[fast, i[0]][:, None], v[fast][:, k] - v[fast, i[0]][:, None])
        ok = np.isfinite(dv)
        bad[fast] = ~(ok.any(1) & (np.where(ok, dv, 0.0).max(1, initial=0.0) <= DV_MAX))
    return bad


def clean(u, v, heights):
    """-> (u, v, dropped): copies with NaN at 10 m in the dropped rows."""
    bad = flag(u, v, heights); i = int(np.flatnonzero(np.asarray(heights, float) == 10.0)[0])
    u, v = np.array(u), np.array(v)
    u[bad, i] = np.nan; v[bad, i] = np.nan
    return u, v, bad


def truth(y, heights=None, years=None):
    """Hook of the scorers. E_WIND_QC unset or 0: returns y itself. E_WIND_QC=1: the same truth with the dropped 10 m winds set to NaN.
    years: per row; rows after LAST_YEAR are neither judged nor counted."""
    s = os.environ.get("E_WIND_QC", "0")
    if s in ("", "0"):
        return y
    if s != "1":
        raise SystemExit(f"E_WIND_QC={s}: only 0 or 1")
    if heights is None:
        from tempest.profiles.to_heights import HEIGHTS as heights
    if years is not None:
        k = np.asarray(years) <= LAST_YEAR; u, v = np.array(y["u"]), np.array(y["v"])
        u[k], v[k], bad = clean(u[k], v[k], heights)
    else:
        u, v, bad = clean(y["u"], y["v"], heights)
    print(f"wind filter: {int(bad.sum())} of {len(bad)} cases without their 10 m wind", flush=True)
    return {**y, "u": u, "v": v}


def split_of(year):
    return "fit_to_2018" if year <= 2018 else "screen_2019_21" if year <= 2021 else "dev_2022_23"


def _rows(source, name, times, u, v, h):
    """Counts and dropped rows of one table; only years up to LAST_YEAR."""
    y = times.astype("M8[Y]").astype(int) + 1970; k = np.flatnonzero(y <= LAST_YEAR)
    n = {}
    for s in ("fit_to_2018", "screen_2019_21", "dev_2022_23"):
        lo, hi = {"f": (0, 2018), "s": (2019, 2021), "d": (2022, LAST_YEAR)}[s[0]]
        n[s] = int(((y >= lo) & (y <= hi)).sum())
    lev = np.flatnonzero(np.asarray(h, float) <= HI); u, v = u[k][:, lev], v[k][:, lev]; hh = np.asarray(h, float)[lev]
    out = []
    for j in np.flatnonzero(flag(u, v, hh)):
        sp = np.hypot(np.where(u[j] > -9000, u[j], np.nan), np.where(v[j] > -9000, v[j], np.nan))
        out.append(dict(source=source, name=str(name if isinstance(name, str) else name[k[j]]), time=str(times[k[j]].astype("M8[h]")),
                        split=split_of(int(y[k[j]])), **{f"speed_{int(a)}m": round(float(b), 1) for a, b in zip(hh, sp)}))
    return n, out


def _station(f):
    sys.path.insert(0, ROOT)
    from tempest.ingest.igra_to_heights import load
    d = load(f); t = np.asarray(d["time"]).astype("M8[h]")   # load() turns the stored integers into m/s
    if not len(t):
        return {}, []
    return _rows("library", os.path.basename(f)[:-4], t, d["u"], d["v"], d["heights"])


def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument("--out", required=True); ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--limit", type=int, default=0, help="smoke: only the first N stations"); a = ap.parse_args(argv)
    import pandas as pd
    from concurrent.futures import ProcessPoolExecutor
    from tempest.profiles.to_heights import HEIGHTS, PROFILE
    if os.path.exists(a.out + ".json"):
        raise SystemExit(a.out + ".json exists: never overwritten")
    files = sorted(glob.glob(os.path.join(ROOT, "data", "igra_heights", "*.npz")))[:a.limit or None]
    tot, drop = {}, []
    def add(src, r):
        for s, n in r[0].items():
            tot.setdefault(src, {}).setdefault(s, 0); tot[src][s] += n
        drop.extend(r[1])
    with ProcessPoolExecutor(a.workers) as ex:
        for r in ex.map(_station, files, chunksize=16):
            add("library", r)
    if not a.limit:
        z = np.load(os.path.join(ROOT, "data", "train", "balloon_pairs.npz")); o = z["obs"]; h = np.asarray(HEIGHTS, float)[:o.shape[2]]
        add("training_pairs", _rows("training_pairs", np.array([f"point {p}" for p in z["point"]]), z["time"].astype("M8[h]"),
                                    o[:, PROFILE.index("u")], o[:, PROFILE.index("v")], h))
        for f in sorted(glob.glob(os.path.join(ROOT, "data", "kit", "rebuild", "*truth*.npz"))):
            q = np.load(f, allow_pickle=False)
            if not {"case", "u", "v"} <= set(q.files) or q["u"].ndim != 2 or q["u"].shape[1] != len(h):
                continue
            c = q["case"].astype(str); t = np.array([x.split("|")[-1] for x in c], "M8[h]")
            add(os.path.basename(f), _rows(os.path.basename(f), c, t, q["u"], q["v"], h))
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    pd.DataFrame(drop).to_csv(a.out + "_dropped.csv", index=False)
    res = dict(rule=dict(v_max=V_MAX, dv_max=DV_MAX, levels=[LO, HI], last_year=LAST_YEAR), rows=tot,
               dropped={s: {k: sum(d["source"] == s and d["split"] == k for d in drop) for k in tot[s]} for s in tot})
    json.dump(res, open(a.out + ".json", "w"), indent=1); print(json.dumps(res["dropped"], indent=1)); print("rows", json.dumps(tot))


if __name__ == "__main__":
    sys.path.insert(0, ROOT); main()
