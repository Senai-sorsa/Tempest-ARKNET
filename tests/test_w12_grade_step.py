"""grade_step: a metric miss is recorded and lets the chain go on; NaN steps or a broken CRPS stop it."""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "wave12"))
import grade_step as G  # noqa: E402

RNG = np.random.default_rng(0)
L = len(G.assemble_phase0_metrics.__globals__["HEIGHTS"])
TRUTH = {k: (RNG.normal(m, 6, (40, L))).astype("f4") for k, m in (("u", 0), ("v", 0), ("T", 250))}


def run(tmp, bias=0.0, nan=False, log="step 1 grad 1.0\n", scale10=1.0):
    def ens(b):
        return {k: (y.mean() + b + np.random.default_rng(1).normal(0, 6, (40, 64, L))).astype("f4") for k, y in TRUTH.items()}
    arm = ens(bias)
    arm["u"][..., 0] *= scale10
    if nan:
        arm["T"][0, 0, 5] = np.nan
    np.savez(tmp / "t.npz", **TRUTH); np.savez(tmp / "b.npz", **ens(0.0)); np.savez(tmp / "a.npz", **arm)
    (tmp / "l.log").write_text(log)
    rc = G.main(["--arm", str(tmp / "a.npz"), "--base", str(tmp / "b.npz"), "--prev", str(tmp / "b.npz"), "--truth", str(tmp / "t.npz"), "--train-log", str(tmp / "l.log"), "--out", str(tmp / "o.json")])
    return rc, json.loads((tmp / "o.json").read_text()) if (tmp / "o.json").exists() else None


def test_same_as_base_is_keep_and_says_what_it_does_not_know(tmp_path):
    rc, r = run(tmp_path)
    assert rc == 0 and r["verdict"] == "KEEP" and r["unknown"] == ["peak_vram_gib"] and r["crps_pct_vs_prev"]["T"] == 0


def test_metric_miss_is_fix_and_goes_on(tmp_path):
    rc, r = run(tmp_path, bias=4.0)
    assert rc == 0 and r["verdict"] == "FIX" and "Q8_BULK_CRPS_TRIPPED" in r["flags"]


def test_too_many_strong_10m_winds_is_fix(tmp_path):
    rc, r = run(tmp_path, scale10=4.0)
    assert rc == 0 and "C2_10M_HIGH_WIND_OVERINFLATION" in r["flags"]


def test_nan_step_or_broken_crps_stops_the_chain(tmp_path):
    for i, kw in enumerate((dict(log="step 1 grad 1.0 loss nan\n"), dict(nan=True))):
        d = tmp_path / str(i); d.mkdir()
        assert run(d, **kw) == (3, None)
