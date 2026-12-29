#!/usr/bin/env python3
"""Wave 3 (mr.90): Hard Human-Approval & Pre-Flight Gate for --max-year 2021 DEV Retrain.

Wave 3 is STRICTLY LOCKED until:
  1. Phase 4 (3-seed 101/202/303 on --max-year 2018, 2019-21 choose scorecard) is complete.
  2. The user creates the explicit manual-go lockfile:
       data/kit/v3/q7/MR90_HUMAN_GO_WAVE3.lock
     containing the exact token `APPROVED_BY_USER: GO_WAVE_3`.
  3. Repo drive has >= 30 GB free space.

Never touches >= 2024, <locked-years>, s6_condition_eval.py, COSMIC-2, or ICON/MIGHTI.
"""
from __future__ import annotations

import argparse
import json
import shutil
from datetime import datetime, timezone
from pathlib import Path

REQUIRED_TOKEN = "APPROVED_BY_USER: GO_WAVE_3"


def check_mr90_gate(
    repo_root: Path,
    lock_file: Path,
    scorecard_path: Path | None = None,
    min_free_gb: float = 30.0,
) -> dict:
    reasons: list[str] = []
    has_lock = lock_file.exists()
    token_ok = False
    if has_lock:
        txt = lock_file.read_text(encoding="utf-8", errors="ignore")
        token_ok = REQUIRED_TOKEN in txt
        if not token_ok:
            reasons.append(f"Lockfile {lock_file} missing required token '{REQUIRED_TOKEN}'")
    else:
        reasons.append(f"Missing manual human-approval lockfile: {lock_file}")

    scorecard_ok = True
    if scorecard_path is not None:
        scorecard_ok = scorecard_path.exists()
        if not scorecard_ok:
            reasons.append(f"Missing Phase 4 3-seed scorecard: {scorecard_path}")

    du = shutil.disk_usage(repo_root)
    free_gb = round(du.free / (1024**3), 2)
    disk_ok = free_gb >= float(min_free_gb)
    if not disk_ok:
        reasons.append(f"Free disk {free_gb} GB < {min_free_gb} GB floor")

    passed = has_lock and token_ok and scorecard_ok and disk_ok
    return {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "gate": "wave3_mr90_manual_go",
        "pass": passed,
        "has_lockfile": has_lock,
        "token_verified": token_ok,
        "scorecard_present": scorecard_ok,
        "free_gb": free_gb,
        "reasons": reasons,
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Verify mr.90 manual human-approval gate before Wave 3 (--max-year 2021).")
    ap.add_argument("--repo-root", default=".")
    ap.add_argument("--lock-file", default="data/kit/v3/q7/MR90_HUMAN_GO_WAVE3.lock")
    ap.add_argument("--scorecard", default="", help="Optional Phase 4 3-seed scorecard path to require")
    ap.add_argument("--min-free-gb", type=float, default=30.0)
    ap.add_argument("--out", default="", help="Optional JSON receipt ($OUT.json)")
    args = ap.parse_args(argv)

    rep = check_mr90_gate(
        Path(args.repo_root).resolve(),
        Path(args.lock_file),
        scorecard_path=Path(args.scorecard) if args.scorecard else None,
        min_free_gb=args.min_free_gb,
    )
    if args.out and rep["pass"]:   # never on a fail: dispatch.py skips a job whose $OUT.json exists and counts it as satisfied, which would open the lock
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(json.dumps(rep, indent=2), encoding="utf-8")
    print(f"[Wave3 mr.90 Gate] pass={rep['pass']} free_gb={rep['free_gb']} reasons={rep['reasons']}")
    return 0 if rep["pass"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
