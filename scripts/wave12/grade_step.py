#!/usr/bin/env python3
"""Grade of one Wave 2 step on 2019-21, run by the queue between two steps. Rule fixed 2026-12-27, before any of the runs:

  KEEP  u, v, T CRPS at most 1 % above --base, 10 m wind > 8 m/s at most 1.35 x as often as balloons, no NaN step, VRAM <= 10 GiB
  FIX   CRPS or 10 m wind misses: recorded, exit 0, the next step still runs
  KILL  NaN steps, VRAM over 10 GiB, or a CRPS that cannot be computed: exit 3, no $OUT.json, so dependents stay blocked

What the train log does not say is listed under `unknown`; it is not a pass.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
for p in ("", "scripts/track5b", "scripts/track1", "scripts/global"):
    sys.path.insert(0, str(ROOT / p))

from build_censoring_and_mundlak import check_c2_high_wind_guard  # noqa: E402
from claude3_auto_grade import decide_screen  # noqa: E402
from run_phase0_track5b import CRPS_MEMBERS, _fair_crps_np, assemble_phase0_metrics  # noqa: E402


NOISE = tuple(ROOT / "data/kit/rebuild" / f"b5_mr33_siteT10_lw3{s}.npz" for s in ("", "_b2"))     # two trainings of one recipe


def by_variable(arm: Path, ref: Path, truth: Path) -> dict[str, float]:
    """CRPS change in % for u, v and T alone: the mean can hide a worse T."""
    with np.load(arm) as a, np.load(ref) as b, np.load(truth, allow_pickle=True) as t:
        return {k: round(100.0 * (_fair_crps_np(a[k], t[k], CRPS_MEMBERS) / _fair_crps_np(b[k], t[k], CRPS_MEMBERS) - 1.0), 3) for k in ("u", "v", "T")}


def grade(arm: Path, base: Path, prev: Path | None, train_log: Path, truth: Path, noise: tuple[Path, Path] | None = None) -> dict:
    m = assemble_phase0_metrics(base, arm, train_log, truth_npz=truth, noise_npz=noise)
    with np.load(arm) as a, np.load(truth, allow_pickle=True) as t:
        u, v = a["u"][..., 0], a["v"][..., 0]                                  # (case, member) at 10 m
        obs = np.hypot(t["u"][:, 0], t["v"][:, 0])
    m["c2_guard"] = check_c2_high_wind_guard(np.hypot(u, v), np.broadcast_to(obs[:, None], u.shape))
    unknown = [k for k in ("nan_steps", "peak_vram_gib") if math.isnan(m[k])]
    d = decide_screen({k: x for k, x in m.items() if k not in unknown})
    if not math.isfinite(m["delta_crps_pct"]):
        d = {"verdict": "KILL", "flags": d["flags"] + ["CRPS_NOT_COMPUTABLE"]}
    out = {**d, "unknown": unknown, "arm": arm.as_posix(), "base": base.as_posix(), "crps_pct_vs_base": by_variable(arm, base, truth), "metrics": m}
    if prev:
        out |= {"prev": prev.as_posix(), "crps_pct_vs_prev": by_variable(arm, prev, truth)}
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", type=Path, required=True)
    ap.add_argument("--base", type=Path, default=Path("data/kit/rebuild/b5_mr33_siteT10_lw3_onic.npz"))
    ap.add_argument("--prev", type=Path, default=None)
    ap.add_argument("--truth", type=Path, default=Path("data/kit/rebuild/b5_truth.npz"))
    ap.add_argument("--noise", type=Path, nargs=2, default=None, help="default: the mr33 repeat pair, only when --truth is the b5 file")
    ap.add_argument("--train-log", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    noise = tuple(a.noise) if a.noise else NOISE if a.truth.name == "b5_truth.npz" else None
    for f in filter(None, (a.arm, a.base, a.prev, a.truth, a.train_log, *(noise or ()))):
        if not f.exists():
            sys.exit(f"{f} is not there")
    r = grade(a.arm, a.base, a.prev, a.train_log, a.truth, noise)
    txt = json.dumps(r, indent=1)
    print(txt)
    if r["verdict"] == "KILL":
        return 3
    a.out.write_text(txt, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
