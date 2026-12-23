"""A2 (2026-12-10): DP10 table (Tempest / station-clim CRPS ratio, station-block CI) for the final candidates, DEV 2022-23 only.
Arms: ra78h_tz1k raw (must reproduce 0g8: u0-1 1.022, u1-2 1.021), GX22h raw, GX22h + RV1 V3, GX22h + RV1 V3 + CM1c (final stack).
Rule (set before): A2 closed if the final stack has no FLAG (CI wholly above 1) at u 0-1 and u 1-2 km and no new FLAG elsewhere. Read-only, CPU."""
import os, sys
import numpy as np
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global"), os.path.join(ROOT, "data", "kit", "rebuild")]
import earthgram_global as EG
import rebuild_bench as RB
import cm1c_profile as CP
import stack_cm1c as SC
H = EG.heights()
BANDS = {"0-1": (0, 1000), "1-2": (1001, 2000), "2-5": (2001, 5000), "5-12": (5001, 12000), "12-18": (12001, 18000)}


def ratio(cm, cc, st, rng, nb=2000):
    """sum CRPS model / sum CRPS clim over cases with both finite; station-block bootstrap CI."""
    ok = np.isfinite(cm) & np.isfinite(cc); u, inv = np.unique(st, return_inverse=True)
    sm = np.bincount(inv, np.where(ok, cm, 0).sum(1), len(u)); sc = np.bincount(inv, np.where(ok, cc, 0).sum(1), len(u))
    B = rng.integers(0, len(u), (nb, len(u)))
    return sm.sum() / sc.sum(), *np.percentile(sm[B].sum(1) / sc[B].sum(1), [2.5, 97.5])


def selfcheck():
    rng = np.random.default_rng(0); a = rng.random((40, 3)); st = np.arange(40) % 4
    r, lo, hi = ratio(a, a, st, rng); assert abs(r - 1) < 1e-12 and abs(lo - 1) < 1e-12 and abs(hi - 1) < 1e-12
    assert abs(ratio(2 * a, a, st, rng)[0] - 2) < 1e-12
    print("selfcheck ok")


def main():
    selfcheck()
    c, y, _, cl = RB.load()
    dev = c.year.isin([2022, 2023]).to_numpy(); assert not c.year[dev].isin([2024, 2025, 2026]).any()
    st = c.station.to_numpy()[dev]
    G = sys.argv[1] if len(sys.argv) > 1 else "gx22h_ssruv"
    arms = {"ra78h_tz1k raw": RB.load_model("ra78h_tz1k", c), f"{G} raw": RB.load_model(G, c),
            f"{G} + V3": CP.arm(G, c, cl)[0], f"{G} + V3 + CM1c": SC.with_cm1c(G, c, cl)}
    for name, X in arms.items():
        print(f"\n{name}")
        for v in ("u", "v", "T"):
            cells = []
            for b, (lo, hi) in BANDS.items():
                k = np.flatnonzero((H >= lo) & (H <= hi)); yt = y[v][dev][:, k]
                r, l, h = ratio(EG.crps(X[v][dev][:, :, k], yt), EG.crps(cl[v][dev][:, :, k], yt), st, np.random.default_rng(1))
                cells.append(f"{v}{b} {r:.3f}[{l:.3f},{h:.3f}]" + (" FLAG" if l > 1 else " better" if h < 1 else ""))
            print("  " + "  ".join(cells), flush=True)


if __name__ == "__main__":
    main()
