"""A5b (0ko, 2026-12-10): A5 repeated with GX22k (gx22k_tfade3) as the stack generator (GX22k + RV1 V3 + CM1c), DEV 2022-23 only, two seeds.
Base per seed = the same stack on the S2 generator (s2_gx19b_i17c / _s100); also shown: ra78h_tz1k raw.
Rule (set before): A5 accepted as reseed noise if, on all three seeds (0, 100, 200), tw spd>q90 5-12 and 12-18 of the GX22k stack vs the S2 stack is
either within +0.3 pt (D4 bar) or has a CI that includes 0; A5 stays open (real lean) if any seed shows > +0.3 pt with CI > 0. Read-only, CPU."""
import os, sys
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global"), os.path.join(ROOT, "data", "kit", "rebuild")]
import rebuild_bench as RB
import rebuild_exp as RE
import stack_cm1c as SC

c, y, _, cl = RB.load()
dev = c.year.isin([2022, 2023]).to_numpy(); assert not c.year[dev].isin([2024, 2025, 2026]).any()
st = c.station.to_numpy()
for sfx in ("", "_s100", "_s200"):
    cands = {"S2 stack": SC.with_cm1c("s2_gx19b_i17c" + sfx, c, cl), "GX22k stack": SC.with_cm1c("gx22k_tfade3" + sfx, c, cl),
             "ra78h_tz1k raw": RB.load_model("ra78h_tz1k", c)}
    RE.report(f"A5b seed '{sfx or '0'}': final stack vs S2 stack, DEV 2022-23", cands, y, dev, st, base="S2 stack", tw=True)
