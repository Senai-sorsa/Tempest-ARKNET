"""C1 / 0kp (2026-12-10): Tempest / Earth-GRAM 2026 (dev_gram26m) CRPS ratio table for the final generator, DEV 2022-23 only.
Arms: GX22h + V3 + CM1c (seed 0) and GX22k + V3 + CM1c (seeds 0 / 100 / 200). Ratios only (no absolute GRAM numbers).
Rule (set before): PASS if for seeds 100 and 200 every var x band ratio is <= the GX22h-stack ratio + 0.005 and no cell that is
better than GRAM (CI < 1) for the GX22h stack loses that status. Read-only, CPU."""
import os, sys
import numpy as np
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global"), os.path.join(ROOT, "data", "kit", "rebuild")]
import earthgram_global as EG
import rebuild_bench as RB
import stack_cm1c as SC
from a2_clim_table import BANDS, ratio, selfcheck
H = EG.heights()


def main():
    selfcheck()
    c, y, _, cl = RB.load()
    dev = c.year.isin([2022, 2023]).to_numpy(); assert not c.year[dev].isin([2024, 2025, 2026]).any()
    st = c.station.to_numpy()[dev]
    g = RB.load_model("dev_gram26m", c)
    arms = {"GX22h stack": SC.with_cm1c("gx22h_ssruv", c, cl)}
    arms.update({f"GX22k stack{s or ' s0'}": SC.with_cm1c("gx22k_tfade3" + s, c, cl) for s in ("", "_s100", "_s200")})
    res = {}
    for name, X in arms.items():
        print(f"\n{name}  (ratio to Earth-GRAM 2026; < 1 = Tempest better)")
        for v in ("u", "v", "T"):
            cells = []
            for b, (lo, hi) in BANDS.items():
                k = np.flatnonzero((H >= lo) & (H <= hi)); yt = y[v][dev][:, k]
                r, l, h = ratio(EG.crps(X[v][dev][:, :, k], yt), EG.crps(g[v][dev][:, :, k], yt), st, np.random.default_rng(1))
                res[name, v, b] = (r, h)
                cells.append(f"{v}{b} {r:.3f}[{l:.3f},{h:.3f}]" + (" FLAG" if l > 1 else " better" if h < 1 else ""))
            print("  " + "  ".join(cells), flush=True)
    bad = [(n, v, b) for n in ("GX22k stack_s100", "GX22k stack_s200") for v in ("u", "v", "T") for b in BANDS
           if res[n, v, b][0] > res["GX22h stack", v, b][0] + 0.005 or (res["GX22h stack", v, b][1] < 1 <= res[n, v, b][1])]
    print("\nverdict:", "PASS" if not bad else f"FAIL {bad}")


if __name__ == "__main__":
    main()
