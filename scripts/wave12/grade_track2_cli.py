#!/usr/bin/env python3
"""Wave 2 (Phase 3): CLI Grader for Track 2 (34-90 km) Mesosphere Screens.

Wraps `scripts.track2.grade_track2_screen.grade_track2_profiles` with a full CLI,
Aura MLS <= +2.0% regression guard, 2 km variance / MIL plausibility bounds, and
automatic `KEEP` / `FALLBACK_TRACK2_LITE` / `KILL` verdict emission for Main + claude3.
"""
from __future__ import annotations

import argparse
import importlib
import json
import sys
from pathlib import Path
import numpy as np


def evaluate_track2_screen(
    T_k: np.ndarray,
    lnp: np.ndarray,
    z_m: np.ndarray,
    mls_delta_crps_pct: float | None = None,
    var_ratio_2km: float | None = None,
    mil_rate: float | None = None,
    mls_guard_pct: float = 2.0,
) -> dict:
    base_mod = importlib.import_module("scripts.track2.grade_track2_screen")
    phys = base_mod.grade_track2_profiles(T_k, lnp, z_m)

    checks = {"physics_seam_and_hydro": bool(phys["pass"])}
    reasons: list[str] = []
    if not phys["pass"]:
        reasons.append(f"hydro_res={phys['max_hydro_res_per_m']:.2e} or non-finite kink")

    if mls_delta_crps_pct is not None:
        mls_ok = float(mls_delta_crps_pct) <= float(mls_guard_pct)
        checks["mls_guard_le_2pct"] = mls_ok
        if not mls_ok:
            reasons.append(f"mls_delta_crps_pct={mls_delta_crps_pct:+.2f}% > +{mls_guard_pct:.2f}%")

    if var_ratio_2km is not None:
        v_ok = 0.70 <= float(var_ratio_2km) <= 1.30
        checks["var_ratio_2km_070_130"] = v_ok
        if not v_ok:
            reasons.append(f"var_ratio_2km={var_ratio_2km:.3f} outside [0.70, 1.30]")

    if mil_rate is not None:
        m_ok = 0.19 <= float(mil_rate) <= 0.29
        checks["mil_rate_19_29pct"] = m_ok
        if not m_ok:
            reasons.append(f"mil_rate={mil_rate:.3f} outside [0.19, 0.29]")

    if all(checks.values()):
        verdict = "KEEP"
    elif checks["physics_seam_and_hydro"]:
        verdict = "FALLBACK_TRACK2_LITE"
    else:
        verdict = "KILL"

    return {
        "verdict": verdict,
        "checks": checks,
        "reasons": reasons,
        "physics": phys,
        "mls_delta_crps_pct": mls_delta_crps_pct,
        "var_ratio_2km": var_ratio_2km,
        "mil_rate": mil_rate,
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Grade Track 2 (34-90 km) screen .npz output.")
    ap.add_argument("--npz", required=True, help="Path to upper-atmosphere profile .npz with T_k, lnp, z_m")
    ap.add_argument("--out", required=True, help="Output JSON receipt path")
    ap.add_argument("--mls-delta-crps-pct", type=float, default=None)
    ap.add_argument("--var-ratio-2km", type=float, default=None)
    ap.add_argument("--mil-rate", type=float, default=None)
    ap.add_argument("--mls-guard-pct", type=float, default=2.0)
    args = ap.parse_args(argv)

    repo_root = Path(".").resolve()
    if str(repo_root) not in sys.path:
        sys.path.insert(0, str(repo_root))

    d = np.load(args.npz, allow_pickle=True)
    res = evaluate_track2_screen(
        d["T_k"],
        d["lnp"],
        d["z_m"],
        mls_delta_crps_pct=args.mls_delta_crps_pct,
        var_ratio_2km=args.var_ratio_2km,
        mil_rate=args.mil_rate,
        mls_guard_pct=args.mls_guard_pct,
    )
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(res, indent=2), encoding="utf-8")
    print(f"[Track2 CLI Grader] verdict={res['verdict']} max_hydro={res['physics']['max_hydro_res_per_m']:.2e}")
    return 0 if res["verdict"] != "KILL" else 2


if __name__ == "__main__":
    raise SystemExit(main())
