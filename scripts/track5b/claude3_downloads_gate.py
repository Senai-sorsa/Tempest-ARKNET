#!/usr/bin/env python3
"""Phase 0 Automated Gate & ~/Downloads Writer for claude3 / Main.

Reads:
  --diag    dev_diag_report.json (from track5b_dev_diagnostics.py on <= 2021)
  --metrics 1-seed (101) before-vs-after JSON from Track 5B smoke + fixes

Writes to os.path.expanduser("~/Downloads"):
  - PASS: exact file `it worked` (with passing before-vs-after table)
  - FAIL: copies `dev_diag_report.json` + writes `TEMPEST_TRACK5B_DEEP_RESEARCH_BRIEF.md`
          (and does NOT create `it worked`).
"""
import argparse
import json
import math
import os
import shutil
from datetime import datetime, timezone


REQUIRED = ("delta_crps_pct", "baseline_lam99", "after_lam99", "lam99_noise", "baseline_lam995", "after_lam995", "lam995_noise",
            "baseline_ri_hi_shear", "after_ri_hi_shear", "ri_hi_shear_noise", "nan_steps", "grad_p99", "peak_vram_gib")
NOISE_X = 2.0     # one pair of trainings is a thin noise estimate: at 1.0 a plain second training of the base passed (2026-12-27)
REQUIRED_DIAG = ("real_lam99", "real_lam995", "real_ri_hi_shear")


def _number(d: dict, k: str) -> float:
    v = d.get(k)
    return float(v) if isinstance(v, (int, float)) else math.nan


def evaluate_gate(diag: dict, metrics: dict) -> tuple[bool, list[str]]:
    """A missing or non-finite value fails the gate: nothing here has a default that could pass."""
    x = {k: _number(metrics, k) for k in REQUIRED} | {k: _number(diag, k) for k in REQUIRED_DIAG}
    missing = [k for k, v in x.items() if not math.isfinite(v)]
    reasons = [f"Not measured (missing or not finite): {', '.join(missing)}"] if missing else []

    if x["delta_crps_pct"] > 1.0:
        reasons.append(f"Q8 bulk CRPS guard tripped: delta_crps_pct = {x['delta_crps_pct']:+.2f}% (limit <= +1.00%)")

    # closer to the balloons by more than NOISE_X times what two trainings of one recipe differ, on one of the two at least, and on neither further away by more than that
    gain = {k: abs(x[f"baseline_{k}"] - x[f"real_{k}"]) - abs(x[f"after_{k}"] - x[f"real_{k}"]) for k in ("lam99", "lam995", "ri_hi_shear")}
    ri_gain = gain.pop("ri_hi_shear")
    if not any(gain[k] > NOISE_X * x[f"{k}_noise"] for k in gain) or any(gain[k] < -NOISE_X * x[f"{k}_noise"] for k in gain):
        reasons.append(f"Upper-tail dependence did not move closer to the balloons by more than {NOISE_X:g} x the training noise: " + ", ".join(
            f"{k} {x[f'baseline_{k}']:.3f}->{x[f'after_{k}']:.3f} (balloons {x[f'real_{k}']:.3f}, noise {x[f'{k}_noise']:.3f})" for k in gain))

    ri_b, ri_a, ri_t = x["baseline_ri_hi_shear"], x["after_ri_hi_shear"], x["real_ri_hi_shear"]
    if not ri_gain > NOISE_X * x["ri_hi_shear_noise"]:
        reasons.append(f"High-shear Ri did not move closer to truth ({ri_t:.4f}) by more than {NOISE_X:g} x the training noise ({x['ri_hi_shear_noise']:.4f}): {ri_b:.4f} -> {ri_a:.4f}")

    if x["nan_steps"] > 0:
        reasons.append(f"Training instability: {x['nan_steps']:.0f} NaN/Inf steps")
    if x["grad_p99"] >= 10.0:
        reasons.append(f"Gradient explosion: grad_p99 = {x['grad_p99']:.2f} (limit < 10.0)")
    if x["peak_vram_gib"] > 10.0:
        reasons.append(f"VRAM cap exceeded: {x['peak_vram_gib']:.2f} GiB (limit <= 10.0 GiB)")

    return len(reasons) == 0, reasons


def format_table(metrics: dict) -> str:
    return "\n".join([
        "| Metric | Baseline | Track 5B (Seed 101) | Gate |",
        "|---|---|---|---|",
        f"| `delta_crps_pct` (`Q8`) | `0.00%` | `{metrics.get('delta_crps_pct', 'N/A')}%` | `<= +1.0%` |",
        f"| `lam99` / `lam995` | `{metrics.get('baseline_lam99', 'N/A')}` / `{metrics.get('baseline_lam995', 'N/A')}` | `{metrics.get('after_lam99', 'N/A')}` / `{metrics.get('after_lam995', 'N/A')}` | Closer to the balloons by more than {NOISE_X:g} x the training noise (`{metrics.get('lam99_noise', 'N/A')}` / `{metrics.get('lam995_noise', 'N/A')}`) |",
        f"| `ri_hi_shear` | `{metrics.get('baseline_ri_hi_shear', 'N/A')}` | `{metrics.get('after_ri_hi_shear', 'N/A')}` | Closer to real soundings by more than {NOISE_X:g} x the training noise (`{metrics.get('ri_hi_shear_noise', 'N/A')}`) |",
        f"| `grad_p99` / `nan_steps` | `-` | `{metrics.get('grad_p99', 'N/A')}` / `{metrics.get('nan_steps', 'N/A')}` | `< 10.0` / `0` |",
        f"| `peak_vram_gib` | `-` | `{metrics.get('peak_vram_gib', 'N/A')} GiB` | `<= 10.0 GiB` |",
    ])


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--diag", required=True, help="Path to dev_diag_report.json")
    ap.add_argument("--metrics", required=True, help="Path to 1-seed before-vs-after metrics JSON")
    ap.add_argument("--downloads-dir", default=os.path.expanduser("~/Downloads"))
    ap.add_argument("--out", default="", help="Optional JSON verdict receipt for dispatch.py ($OUT.json)")
    args = ap.parse_args()

    diag = json.load(open(args.diag, encoding="utf-8"))
    metrics = json.load(open(args.metrics, encoding="utf-8"))
    passed, reasons = evaluate_gate(diag, metrics)

    os.makedirs(args.downloads_dir, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    table = format_table(metrics)

    if passed:
        out_path = os.path.join(args.downloads_dir, "it worked")
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(
                f"Track 5B Phase 0 Gate PASSED ({ts}, seed 101, --max-year 2018, --oni causal)\n\n"
                f"{table}\n\n"
                "Decision: No further Deep Research needed. UnifiedTrack5BGenerator is promoted "
                "as the Phase 2 generator spine and cleared for the 3-seed (101, 202, 303) queue.\n"
            )
        print(f"PASS -> wrote {out_path}")
    else:
        shutil.copy2(args.diag, os.path.join(args.downloads_dir, "dev_diag_report.json"))
        brief_path = os.path.join(args.downloads_dir, "TEMPEST_TRACK5B_DEEP_RESEARCH_BRIEF.md")
        fixes_tried = metrics.get("fixes_tried", ["(log exact fixes tried from track5b_fixes_verified.py)"])
        with open(brief_path, "w", encoding="utf-8") as f:
            f.write(
                f"# Tempest-ARKNET Track 5B — Targeted Deep Research Brief ({ts})\n\n"
                "## 1. Real <= 2021 Sounding Ground Truth (`dev_diag_report.json`)\n"
                f"```json\n{json.dumps(diag, indent=2)[:4000]}\n```\n\n"
                "## 2. 1-Seed (`101`) Before-vs.-After Table (`--max-year 2018`, `2019–21` eval)\n"
                f"{table}\n\n"
                "## 3. Exact Stuck Metrics & Pre-Built Fixes Already Tried\n"
                + "\n".join(f"- **Stuck:** {r}" for r in reasons)
                + "\n\n### Pre-Built Fixes Attempted\n"
                + "\n".join(f"- `{fx}`" for fx in fixes_tried)
                + "\n\n> **Next Step:** Hand this brief + `dev_diag_report.json` (both in Downloads) "
                "to Gemini for a laser-focused Deep Research sprint. Meanwhile, PC #1 continues Phases 1–3 "
                "using the V4 MLP + `094` `T_factor = 1.0` spine.\n"
            )
        print(f"FAIL -> wrote {brief_path} and copied dev_diag_report.json")
    if args.out:
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as rf:
            json.dump({"passed": passed, "reasons": reasons, "downloads_dir": args.downloads_dir}, rf, indent=2)


if __name__ == "__main__":
    main()
