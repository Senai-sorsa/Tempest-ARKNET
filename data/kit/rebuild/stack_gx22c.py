"""0jh (2026-12-10): does the bench stack keep GX22c's coupling gain? Arms (V3 k and CM1c w refit on B5 2021 per arm, as 0i9):
S2stack = S2 + RV1 V3 + CM1c (the 0i9 full arm); GXstack = gx22c_ccd10 + V3 + CM1c. DEV 2022-23. Read-only, CPU.
Rule (set before): GXstack vs S2stack PASS if vario u or v >= 0.3 pt better with CI < 0 and no reported cell > 0.3 pt worse with CI > 0."""
import os, sys
import numpy as np
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global"), os.path.join(ROOT, "data", "kit", "rebuild")]
import earthgram_global as EG
import rebuild_bench as RB
import rebuild_exp as RE
from stack_cm1c import with_cm1c


def main():
    c, y, _, cl = RB.load()
    dev = c.year.isin([2022, 2023]).to_numpy(); assert not c.year[dev].isin([2024, 2025, 2026]).any()
    st = c.station.to_numpy()
    M = sys.argv[1] if len(sys.argv) > 1 else "gx22c_ccd10"  # default = the 0jh run
    TW = "tw" in sys.argv[2:]  # 0jk, opt-in: add the T44 threshold-weighted tail cells to the table and the rule
    BASE = next((a[5:] for a in sys.argv[2:] if a.startswith("base=")), "s2_gx19b_i17c")  # 0k0, opt-in: same-seed S2 base for a seed twin
    cands = {"S2stack": with_cm1c(BASE, c, cl), "GXstack": with_cm1c(M, c, cl)}
    RE.report(f"{M} in the bench stack vs S2 stack, DEV 2022-23", cands, y, dev, st, base="S2stack", tw=TW)
    rng = np.random.default_rng(3)
    sc = {k: {**RE.scores(e, y, dev), **(RE.tails(e, y, dev, st) if TW else {})} for k, e in cands.items()}
    bad, good = [], []
    for met in sc["S2stack"]:
        b0 = np.nanmean(sc["S2stack"][met])
        m, lo, hi = EG.boot(sc["GXstack"][met] - sc["S2stack"][met], st[dev], rng)
        if lo > 0 and m / b0 > 0.003:
            bad.append(f"{met} {m / b0:+.1%}")
        if met.startswith("vario") and met[-1] in "uv" and hi < 0 and m / b0 <= -0.003:
            good.append(f"{met} {m / b0:+.1%}")
    print(f"\nGXstack vs S2stack: vario gains {good or 'none'}; worse cells {bad or 'none'}  RULE {'PASS' if good and not bad else 'FAIL'}")


if __name__ == "__main__":
    main()
