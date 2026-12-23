"""0kv (2026-12-10): pick the GX22k seed for D1. Final stack GX22k s200 vs GX22k s100 (both + RV1 V3 + CM1c), DEV 2022-23, tw on.
Rule (set before): a seed loses if it has a cell > 0.3 pt worse with CI > 0 that the other does not; if no cell separates them
(all within CI / < 0.3 pt) the seeds are equivalent and s100 is recommended by convention (lower id). Read-only, CPU."""
import os, sys
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global"), os.path.join(ROOT, "data", "kit", "rebuild")]
import rebuild_bench as RB
import rebuild_exp as RE
import stack_cm1c as SC

c, y, _, cl = RB.load()
dev = c.year.isin([2022, 2023]).to_numpy(); assert not c.year[dev].isin([2024, 2025, 2026]).any()
st = c.station.to_numpy()
cands = {"s100 stack": SC.with_cm1c("gx22k_tfade3_s100", c, cl), "s200 stack": SC.with_cm1c("gx22k_tfade3_s200", c, cl)}
RE.report("0kv: GX22k s200 stack vs s100 stack, DEV 2022-23", cands, y, dev, st, base="s100 stack", tw=True)
