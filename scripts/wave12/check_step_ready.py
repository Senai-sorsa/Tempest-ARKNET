#!/usr/bin/env python3
"""Root gate of a Wave 2 step: exit 2 (dependents stay blocked) until what the step needs is really there, so no GPU run trains a duplicate of the step before it.

  --config C --needs-key K   the trainer knows K (train.DEFAULTS) and C sets it: an unknown key only warns and trains the plain model
  --needs-file F             F exists
  --min-top-km Z             the trainer's targets reach Z km

$OUT.json is written on a pass only: dispatch.py skips a job whose $OUT.json exists and counts it as satisfied.
"""
from __future__ import annotations

import argparse
import json
import sys
import tomllib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))


def missing(config: str = "", keys=(), files=(), min_top_km: float = 0.0) -> list[str]:
    out = [f"{f} is not there" for f in files if not Path(f).exists()]
    if keys or min_top_km:
        from tempest.generator.train import DEFAULTS, HEIGHTS
        cfg = tomllib.loads(Path(config).read_text(encoding="utf-8")) if config else {}
        for k in keys:
            if k not in DEFAULTS:
                out.append(f"the trainer has no key {k}: apply the core patch first")
            elif not cfg.get(k):
                out.append(f"{config} does not set {k}")
        if HEIGHTS[-1] < min_top_km * 1000:
            out.append(f"the trainer's targets end at {HEIGHTS[-1] / 1000:.0f} km, the step needs {min_top_km:.0f} km")
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="")
    ap.add_argument("--needs-key", action="append", default=[])
    ap.add_argument("--needs-file", action="append", default=[])
    ap.add_argument("--min-top-km", type=float, default=0.0)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    bad = missing(a.config, a.needs_key, a.needs_file, a.min_top_km)
    print("READY" if not bad else "BLOCKED: " + "; ".join(bad))
    if not bad:
        Path(a.out).write_text(json.dumps(dict(ready=True, config=a.config, keys=a.needs_key, files=a.needs_file)), encoding="utf-8")
    return 2 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
