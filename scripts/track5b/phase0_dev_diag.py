"""Balloon truth for the Phase 0 Track 5B gate, from the b5 bench files (2019-2021): track5b_dev_diagnostics on the cases with a full balloon profile,
plus the gate's own three shape numbers (real_lam99, real_lam995, real_ri_hi_shear). Replaces the direct call of track5b_dev_diagnostics.py, whose
loader takes one array per file and whose stability margin is not in physical units.

    .venv/Scripts/python -W ignore scripts/track5b/phase0_dev_diag.py --out data/kit/v3/q7/p0_t5b_dev_diag_v2.json
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from scripts.track5b.run_phase0_track5b import HEIGHTS, MEMBERS, profile_stats, truth_stats
from scripts.track5b.track5b_dev_diagnostics import compute_diagnostics

MAX_YEAR = 2021
VARS = ("u", "v", "T")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--truth-npz", default="data/kit/rebuild/b5_truth.npz")
    ap.add_argument("--gen-npz", default="data/kit/rebuild/b5_mr33_siteT10_lw3.npz")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if Path(a.out).exists():
        raise SystemExit(f"{a.out} exists: results are never overwritten")
    with np.load(a.truth_npz, allow_pickle=True) as t, np.load(a.gen_npz, allow_pickle=True) as g:
        if not np.array_equal(t["case"], g["case"]):
            raise ValueError("truth and model files hold different cases")
        year = max(int(str(c).split("|")[1][:4]) for c in t["case"])
        if year > MAX_YEAR:
            raise ValueError(f"case year {year} is after {MAX_YEAR}")
        obs = np.concatenate([t[v] for v in VARS], axis=-1).astype(np.float32)
        full = np.isfinite(obs).all(axis=1)
        gen = np.concatenate([g[v][full, :MEMBERS] for v in VARS], axis=-1).astype(np.float32)
    n = len(HEIGHTS)
    sl = {v: slice(i * n, (i + 1) * n) for i, v in enumerate(VARS)}
    rep = compute_diagnostics(obs[full], gen, "uvT_132", sl, np.asarray(HEIGHTS, dtype=np.float32), None)
    rep["metrics"].pop("ri_margin_obs")                      # built on dT/dz - S^2 / 4, not a Richardson number
    rep["metrics"]["baseline_eval"].pop("ri_hi_shear_gen")
    rep.pop("recommended_fixes")
    rep.update(truth_stats(Path(a.truth_npz)))
    rep["base_full_profiles"] = profile_stats(*(gen[..., sl[v]] for v in VARS))
    rep["truth_full_profiles"] = profile_stats(*(obs[full][:, sl[v]] for v in VARS))
    rep["leakage_check"] = {"passed": True, "max_year_seen": year, "max_year_allowed": MAX_YEAR, "synthetic": False}
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(rep, indent=2), encoding="utf-8")
    print(json.dumps(rep, indent=2))


if __name__ == "__main__":
    main()
