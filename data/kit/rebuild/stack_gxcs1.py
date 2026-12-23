"""0ir second gate (rule 0iq, set before): does the GX-CS1 gain survive under the bench stack? Full stack S2 + RV1 V3 + CM1c joint vs
the same stack on gxcs1 (V3 k and CM1c w refit on B5 2021 per model, as 0i9). PASS if v 0-1 km CRPS >= 0.2 pt better with station-block
CI < 0 and no cell worse with CI > 0. Read-only, CPU. Needs data/kit/rebuild/{gxcs1,b5_gxcs1}.npz."""
import os, sys
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global"), os.path.join(ROOT, "data", "kit", "rebuild")]
import rebuild_bench as RB
import rebuild_exp as RE
from stack_cm1c import with_cm1c

NEW = os.environ.get("GXCS1_MODEL", "gxcs1")


def main():
    c, y, _, cl = RB.load()
    dev = c.year.isin([2022, 2023]).to_numpy(); assert not c.year[dev].isin([2024, 2025, 2026]).any()
    cands = {"S2 stack": with_cm1c("s2_gx19b_i17c", c, cl), f"{NEW} stack": with_cm1c(NEW, c, cl)}
    RE.report(f"0ir gate 2: {NEW} vs S2, both + RV1 V3 + CM1c joint, DEV 2022-23", cands, y, dev, c.station.to_numpy(), base="S2 stack")


if __name__ == "__main__":
    main()
