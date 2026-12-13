"""H3a (MASTER_PLAN §4.3b): predictability ceiling of the generator's own 72 inputs.

A k-nearest-analog ensemble: for each DEV case, the k training rows (years <= 2021 only) whose inputs are closest in the
bundle's AOA space (mu / sd / w) give k member profiles (to_physical, then the same site shift as the bench).
If this non-parametric conditional climatology scores about as well as T46c, the flat wind cells are at the input
ceiling: stop tuning the generator there and add information (inputs) instead.
Diagnostic only, nothing is fit on DEV. 2024 rows stay NaN (never re-scored).
    python scripts/global/h3a_ceiling.py [--k 100] [--out h3a_analog_k100]
"""
import argparse, os, sys
import numpy as np, pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import earthgram_global as EG
import rebuild_bench as RB

DATA = os.path.join(ROOT, "data", "train", "rebuild_g4v3_1M.npz")


def knn(Zq, Zr, k, chunk=32):
    """Indices of the k nearest rows of Zr for each row of Zq (squared Euclidean, float32 matmul)."""
    assert 1 <= k <= len(Zr), "k must be 1..len(Zr)"
    rr = (Zr * Zr).sum(1)
    out = np.empty((len(Zq), k), np.int64)
    for s in range(0, len(Zq), chunk):
        q = Zq[s:s + chunk]
        d = rr[None, :] - 2.0 * (q @ Zr.T)
        out[s:s + chunk] = np.argpartition(d, k - 1, 1)[:, :k]   # audit AUD-118: kth is 0-based
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--k", type=int, default=100)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    dst = os.path.join(RB.OUT, (a.out or f"h3a_analog_k{a.k}") + ".npz")
    if os.path.exists(dst):
        raise SystemExit(f"{dst} exists: never overwritten")
    from tempest.output.global_atmosphere import GlobalAtmosphere
    from tempest.output import site_shift as ss
    from tempest.generator.sample import to_physical
    from tempest.scoring.score import physical_names
    ga = GlobalAtmosphere("models/global/bundle_v3")
    f = ga.aoa
    d = np.load(DATA, mmap_mode="r")
    assert list(d["cond_names"]) == list(ga.names), "training inputs differ from the bundle's"
    keep = np.flatnonzero(d["year"][:] <= 2021)                          # firewall: no DEV 2022-23 rows as analogs
    Zr = ((d["cond"][keep].astype(np.float64) - f["mu"]) / f["sd"] * f["w"]).astype(np.float32)
    c = pd.read_csv(RB.CASES)
    dev = c.year.isin([2022, 2023]).to_numpy()
    names = physical_names(); H = EG.heights()
    col = {v: [names.index(f"{v}_{int(h)}") for h in H] for v in EG.VARS}
    out = {v: np.full((len(c), a.k, len(H)), np.nan, np.float32) for v in EG.VARS}
    rows = np.flatnonzero(dev)
    Zq, z0s = [], []
    for i in rows:
        r = c.iloc[i]
        t = pd.Timestamp(r.time_utc)
        drv, _ = ga.drivers(t, 1, np.random.default_rng(0))
        cond, z0 = ga.cond(r.lat, r.lon, t, drv)
        Zq.append(((cond[0] - f["mu"]) / f["sd"] * f["w"]).astype(np.float32)); z0s.append(z0)
    nb = knn(np.array(Zq), Zr, a.k)
    for j, i in enumerate(rows):
        idx = np.sort(keep[nb[j]])                                       # sorted for the mmap gather
        x = to_physical(d["target"][idx].astype(np.float32))
        dz = float(c.elev.iloc[i]) - z0s[j]
        if dz:
            x = ss.apply(x.astype(np.float64), dz, ss.DEFAULT).astype(np.float32)
        for v in EG.VARS:
            out[v][i] = x[:, col[v]]
        if j % 200 == 0:
            print(f"{j}/{len(rows)}", flush=True)
    np.savez_compressed(dst, case=c.case.to_numpy(str), **out)
    print("wrote", dst)


if __name__ == "__main__":
    main()
