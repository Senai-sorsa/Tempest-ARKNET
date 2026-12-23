"""0kl (2026-12-10): GX22k (T anchor fade, A3 fix, PASS 2 of 3 seeds raw) inside the final stack: GX22k + RV1 V3 + CM1c vs
GX22h + RV1 V3 + CM1c, seeds 0 / 100 / 200, DEV 2022-23 only, tw cells on; V3 k and CM1c w refit on B5 2021 per arm.
Rule (set before): GX22k replaces GX22h in the final stack (opt-in candidate) if on >= 2 of 3 seeds no cell is > 0.3 pt worse with
CI > 0, and crps T 12-18 / tw T<q10 12-18 are not > 0.3 pt worse (CI > 0) on any seed; else the stack keeps GX22h. Read-only, CPU."""
import os, sys
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global"), os.path.join(ROOT, "data", "kit", "rebuild")]
import rebuild_bench as RB
import rebuild_exp as RE
import stack_cm1c as SC

c, y, _, cl = RB.load()
dev = c.year.isin([2022, 2023]).to_numpy(); assert not c.year[dev].isin([2024, 2025, 2026]).any()
st = c.station.to_numpy()
for sfx in ("", "_s100", "_s200"):
    cands = {"GX22h stack": SC.with_cm1c("gx22h_ssruv" + sfx, c, cl), "GX22k stack": SC.with_cm1c("gx22k_tfade3" + sfx, c, cl)}
    RE.report(f"0kl seed '{sfx or '0'}': GX22k stack vs GX22h stack, DEV 2022-23", cands, y, dev, st, base="GX22h stack", tw=True)
