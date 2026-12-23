"""L1 (2026-12-10): final candidate generators on independent Doppler-lidar wind truth, 2022-23 (read-only).

ARM SGP Lamont (arm_*, 300 cases, day-block CI) and Cloudnet (cn_*, 1320 cases, site-block CI). CRPS ratio new / base in %,
u / v x 0-1 / 1-2 km. Bench files come from rebuild_bench.py model --raw --tag arm|cn (run_L1.sh).
  python -u data/kit/rebuild/L1_lidar_compare.py NEW BASE [NEW2 ...]   (NEW may be "clim")
"""
import os, sys
import numpy as np, pandas as pd
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "scripts", "global"))
import earthgram_global as EG
OUT = os.path.join(ROOT, "data", "kit", "rebuild")
BANDS = {"0-1": (90, 1000), "1-2": (1001, 2000)}


def load(tag, name):
    m = np.load(os.path.join(OUT, f"{tag}_{name}.npz"))
    return m


def ratio(cn, cr, inv, nblk, rng, nb=2000):
    ok = np.isfinite(cn) & np.isfinite(cr)
    sn = np.bincount(inv, np.where(ok, cn, 0).sum(1), nblk); sr = np.bincount(inv, np.where(ok, cr, 0).sum(1), nblk)
    B = rng.integers(0, nblk, (nb, nblk))
    bt = 100 * (sn[B].sum(1) / sr[B].sum(1) - 1)
    return 100 * (sn.sum() / sr.sum() - 1), np.percentile(bt, 2.5), np.percentile(bt, 97.5)


def selfcheck():
    rng = np.random.default_rng(0)
    c = rng.random((50, 3)); inv = np.arange(50) % 5
    r, lo, hi = ratio(c, c, inv, 5, rng)
    assert abs(r) < 1e-9 and abs(lo) < 1e-9 and abs(hi) < 1e-9
    r, _, _ = ratio(1.1 * c, c, inv, 5, rng)
    assert abs(r - 10) < 1e-6
    print("selfcheck ok")


def main(names, base):
    H = EG.heights()
    for tag, blk in (("arm", "day"), ("cn", "site")):
        c = pd.read_csv(os.path.join(OUT, f"{tag}_cases.csv"), keep_default_na=False)
        y = np.load(os.path.join(OUT, f"{tag}_truth.npz")); assert list(y["case"]) == c.case.tolist()
        key = c.time_utc.str[:10] if blk == "day" else c.site
        _, inv = np.unique(key, return_inverse=True); nblk = inv.max() + 1
        mb = load(tag, base); assert list(mb["case"]) == c.case.tolist()
        for n in names:
            try:
                mn = load(tag, n)
            except FileNotFoundError:
                print(f"{tag} {n}: missing"); continue
            assert list(mn["case"]) == c.case.tolist()
            cells = []
            for v in ("u", "v"):
                for b, (lo, hi) in BANDS.items():
                    hk = np.flatnonzero((H >= lo) & (H <= hi))
                    yt = y[v].astype(float)[:, hk]; yt[~(np.abs(yt) < 150.0)] = np.nan   # netCDF fill in 2 Warsaw cases (as dp5_cloudnet_cases WMAX)
                    r, l, h = ratio(EG.crps(mn[v].astype(float)[:, :, hk], yt), EG.crps(mb[v].astype(float)[:, :, hk], yt), inv, nblk,
                                    np.random.default_rng(1))
                    flag = " WORSE" if l > 0 else (" better" if h < 0 else "")
                    cells.append(f"{v}{b} {r:+5.1f} [{l:+.1f},{h:+.1f}]{flag}")
            print(f"{tag} ({blk}-block, {len(c)} cases) {n} vs {base}: " + "  ".join(cells))


if __name__ == "__main__":
    selfcheck()
    main(sys.argv[1:-1] if len(sys.argv) > 2 else ["clim"], sys.argv[-1] if len(sys.argv) > 1 else "ra78h_tz1k")
