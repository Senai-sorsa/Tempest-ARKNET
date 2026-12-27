"""Queue gate between seeds or arms: reads one v3_s2_score.py file; exit 0 and OUT.json when open, exit 1 and NO file when closed.

    python scripts/global/v3_pc2_gate.py go  --score SEED1.json --out OUT.json              seeds 2 and 3 only if seed 1 is not futile (rule S2)
    python scripts/global/v3_pc2_gate.py tie --score ARM.json [--sd AA.json] --out OUT.json  the 12 CRPS cells tie the reference over 3 seeds

The dispatcher blocks every job behind a failed one and skips a job whose OUT.json exists, so a closed gate must not write the file.
tie: seed-mean change <= Z sd / sqrt(n) in each cell, sd pooled over the 12 cells (one-sided 5 % shared by the 12 cells; better is no harm) and no CRPS level over the 1 % guard."""
import argparse
import json
import math
import os

SD_CRPS, Z = .234, 2.638


def tie(s, sd):
    cells = {k: v for k, v in s["change"].items() if k.startswith("crps ")}; n = min(map(len, cells.values()))
    if s.get("smoke") or len(cells) != 12 or n < 3:
        return False, f"{len(cells)} cells, {n} seeds, smoke {bool(s.get('smoke'))}: asked 12 cells and 3 seeds of a full run"
    known = [v for k, v in sd.items() if k.startswith("crps ")]; noise = math.sqrt(sum(v * v for v in known) / len(known)) if known else SD_CRPS      # pooled: three seeds say little about one cell
    over = [f"{k} {sum(v) / n:+.3f} %" for k, v in cells.items() if sum(v) / n > Z * noise / math.sqrt(n)] + list(s["guard_levels"])
    return not over, "; ".join(over[:6]) or f"12 CRPS cells tie over {n} seeds"


def go(s):
    return s["word"] in ("CONTINUE", "PASS") and not s.get("smoke"), f"score says {s['word']}"


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument("cmd", choices=("go", "tie")); p.add_argument("--score", required=True)
    p.add_argument("--sd", help="tie: aa file with the measured seed noise"); p.add_argument("--out", required=True); a = p.parse_args(argv)
    if os.path.exists(a.out):
        raise SystemExit(f"{a.out} exists; a verdict is never overwritten")
    with open(a.score, encoding="utf-8") as f:
        s = json.load(f)
    sd = {}
    if a.sd:
        with open(a.sd, encoding="utf-8") as f:
            sd = json.load(f)["sd"]
    ok, why = tie(s, sd) if a.cmd == "tie" else go(s); print(f"DONE {'OPEN' if ok else 'CLOSED'} ({a.cmd}): {why}", flush=True)
    if not ok:
        raise SystemExit(1)
    with open(a.out, "x", encoding="utf-8", newline="\n") as f:
        json.dump(dict(word="OPEN", verdict=f"OPEN ({a.cmd}): {why}", gate=a.cmd, score=a.score), f, indent=1)


if __name__ == "__main__":
    main()
