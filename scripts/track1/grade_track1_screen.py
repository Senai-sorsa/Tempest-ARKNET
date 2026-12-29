"""Track 1 (0-30 m) Screen Grader: computes diurnal, calm, yearly_mean_slope, hour_anomaly_rmse, and C2 <=1.35x guard."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import numpy as np

from tempest.eval.low_level_metrics import (
    diurnal_amplitude_ratio,
    calm_calibration,
    yearly_mean_slope,
    hour_anomaly_rmse,
)
from scripts.track1.build_censoring_and_mundlak import check_c2_high_wind_guard


def grade_track1_arrays(pred10, obs10, hour, site) -> dict:
    diurnal = diurnal_amplitude_ratio(pred10, obs10, hour, site)
    calm = calm_calibration(pred10, obs10)
    slope = yearly_mean_slope(pred10, obs10, site)
    h_rmse = hour_anomaly_rmse(pred10, obs10, hour, site)
    c2 = check_c2_high_wind_guard(pred10, obs10)
    verdict = "KEEP" if c2["pass"] else "FIX_C2_OVERINFLATION"
    return {
        "verdict": verdict,
        "diurnal": diurnal,
        "calm": calm,
        "yearly_mean_slope": slope,
        "hour_anomaly_rmse": h_rmse,
        "c2_guard": c2,
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Grade Track 1 (0-30 m) screen output .npz.")
    ap.add_argument("--npz", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args(argv)
    d = np.load(args.npz, allow_pickle=True)
    res = grade_track1_arrays(d["pred10"], d["obs10"], d["hour"], d["site"])
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(res, indent=2, default=lambda x: x.tolist() if hasattr(x, "tolist") else str(x)), encoding="utf-8")
    print(f"[Track1 Grader] verdict={res['verdict']} C2_ratio={res['c2_guard']['ratio']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
