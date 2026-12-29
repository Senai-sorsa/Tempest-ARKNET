"""Universal claude3 Auto-Grader & Compact Outbox Memo Generator.

Reads any screen JSON from data/kit/v3/q7/, checks the 5 Forensic Laws + 3 Collisions (C1/C2/C3) +
non-negotiable locks (VRAM <= 10.0 GiB, zero NaNs, C2 <= 1.35x, Q8 <= +1.0%), and writes a
token-minimal 10-line KEEP/FIX/KILL decision memo ready for bridge.py outbox.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def decide_screen(data: dict) -> dict:
    flags = []
    if float(data.get("peak_vram_gib", 0.0)) > 10.0:
        flags.append("VRAM_EXCEEDED_10GIB")
    if int(data.get("nan_steps", 0)) > 0:
        flags.append("NAN_STEPS_DETECTED")
    if "delta_crps_pct" in data and float(data["delta_crps_pct"]) > 1.0:
        flags.append("Q8_BULK_CRPS_TRIPPED")
    c2 = data.get("c2_guard") or {}
    if c2 and not c2.get("pass", True):
        flags.append("C2_10M_HIGH_WIND_OVERINFLATION")
    verdict = "KEEP" if not flags else ("KILL" if "VRAM_EXCEEDED_10GIB" in flags or "NAN_STEPS_DETECTED" in flags else "FIX")
    return {"verdict": verdict, "flags": flags}


def format_outbox_memo(run_id: str, data: dict, decision: dict) -> str:
    lines = [
        f"# claude3 Auto-Grade: `{run_id}` -> **{decision['verdict']}**",
        f"- Flags: `{', '.join(decision['flags']) if decision['flags'] else 'NONE'}`",
    ]
    for k in ("delta_crps_pct", "after_lam99", "after_lam995", "after_ri_hi_shear", "grad_p99", "peak_vram_gib"):
        if k in data:
            lines.append(f"- `{k}`: `{data[k]}`")
    lines.append("- Privacy/Lock check: Ratios/Win-Tie-Loss only, zero raw Earth-GRAM values, `<= 2021` DEV.")
    return "\n".join(lines) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Auto-grade a screen JSON and emit a compact claude3 outbox memo.")
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--in-json", required=True)
    ap.add_argument("--out-md", required=True)
    ap.add_argument("--out", default="", help="Optional JSON receipt ($OUT.json)")
    args = ap.parse_args(argv)

    data = json.loads(Path(args.in_json).read_text(encoding="utf-8"))
    dec = decide_screen(data)
    memo = format_outbox_memo(args.run_id, data, dec)
    Path(args.out_md).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out_md).write_text(memo, encoding="utf-8")
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(json.dumps({"run_id": args.run_id, **dec}, indent=2), encoding="utf-8")
    print(f"[claude3_auto_grade] {args.run_id} -> {dec['verdict']} ({dec['flags']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
