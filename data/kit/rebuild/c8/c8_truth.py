"""0oe C8, opt-in, kit only: DEV bench truth re-read from another IGRA heights store (same cases, same order as dev_truth.npz).
A case without the same station + hour in STORE stays NaN. Never overwrites. Usage: c8_truth.py STORE OUT.npz; no args = self-check."""
import os, sys
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import numpy as np, pandas as pd


def fill(cases, times_by_station, prof_by_station, nh):
    """cases: DataFrame(station, time_utc) -> {v: (n, nh)} from the per-station (times, {v: (S, nh)}) dicts; NaN when absent."""
    vs = list(next(iter(prof_by_station.values())).keys()) if prof_by_station else []
    out = {v: np.full((len(cases), nh), np.nan, np.float32) for v in vs}
    for i, r in enumerate(cases.itertuples()):
        t = times_by_station.get(r.station)
        if t is None:
            continue
        k = np.flatnonzero(t == pd.Timestamp(r.time_utc))
        if len(k):
            for v in vs:
                out[v][i] = prof_by_station[r.station][v][k[0]]
    return out


def main(store, dst):
    import rebuild_bench as RB, earthgram_global as EG
    if os.path.exists(dst):
        raise SystemExit(f"{dst} exists: never overwritten")
    c = pd.read_csv(RB.CASES)
    ref = np.load(os.path.join(RB.OUT, "dev_truth.npz")); assert list(ref["case"]) == c.case.tolist()
    T, P = {}, {}
    for s in c.station.unique():
        f = os.path.join(store, s + ".npz")
        if os.path.exists(f):
            t, _, _, _, p = EG.load_station(f)
            T[s] = t.floor("h"); P[s] = p
    nh = ref["T"].shape[1]
    y = fill(c, T, P, nh)
    have = np.isfinite(y["T"]).any(1)
    np.savez_compressed(dst, case=c.case.to_numpy(str), **y)
    print(f"{have.sum()} of {len(c)} cases found in {store}")
    for v in y:
        d = y[v] - ref[v]
        print(f"  {v}: mean (new - dev_truth) {np.nanmean(d):+.4f}, mean |d| {np.nanmean(np.abs(d)):.4f}")


if __name__ == "__main__":
    if len(sys.argv) == 3:
        main(*sys.argv[1:])
    else:
        cs = pd.DataFrame(dict(station=["A", "A", "B"], time_utc=["2022-01-01 00:00", "2022-01-02 12:00", "2022-01-01 00:00"]))
        t = {"A": pd.DatetimeIndex(["2022-01-02 12:00", "2022-01-01 00:00"])}
        p = {"A": {"T": np.array([[2.0, 2.0], [1.0, 1.0]])}}
        o = fill(cs, t, p, 2)
        assert o["T"][0].tolist() == [1, 1] and o["T"][1].tolist() == [2, 2] and np.isnan(o["T"][2]).all()
        print("self-check ok")
