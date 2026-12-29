"""V3 fc.04: fit and judge the rolling 180-day tropical T shift (+ fixed balloon offset) in GlobalForecast.

Usage:
  python scripts/global/v3_fc04_tropical_t_judge.py fit --years 2016 2020 --bundle models/global/modeF_v2_full --out data/kit/v3/fc/fc04_table_2016_2020.npz
  python scripts/global/v3_fc04_tropical_t_judge.py judge --year 2021 --table data/kit/v3/fc/fc04_table_2016_2020.npz --out data/kit/v3/fc/fc04_judge_2021.json
  python scripts/global/v3_fc04_tropical_t_judge.py judge --year 2022 --table data/kit/v3/fc/fc04_table_2016_2020.npz --require-pass data/kit/v3/fc/fc04_judge_2021.json --out data/kit/v3/fc/fc04_judge_2022.json

Rule (V3_SPRINT_PLAN.md row fc.04):
  - Tropics (|lat| < 23.5), T at 1-5 km and 5-12 km, days 4-10: >= 3 % CRPS improvement (change <= -3.0 %) with 95 % CI upper bound < 0.
  - Every non-tropical zone (|lat| >= 23.5) and every non-T variable (u, v, RH): bit-for-bit identical (asserted).
  - Leak invariant: truth younger than 5 days before run start never enters the shift.
  - 2022 judge refuses to run unless --require-pass points to a passing 2021 JSON.
"""
import argparse
import json
import os
import sys
import time
from datetime import datetime, timedelta, timezone

sys.path[:0] = [".", "scripts/global"]
import numpy as np

from tempest.output import global_forecast as gfm
from tempest.profiles.to_heights import HEIGHTS, PROFILE

NH = gfm.NH
T_SLICE = slice(PROFILE.index("T") * NH, (PROFILE.index("T") + 1) * NH)
BANDS = (("1-5 km", 1000.0, 4999.0), ("5-12 km", 5000.0, 12000.0))


def check_year_lock(year, require_pass=None):
    if year >= 2024:
        raise SystemExit(f"REFUSED: year {year} is in the locked 2024-26 holdout")
    if year == 2022:
        if not require_pass or not os.path.exists(require_pass):
            raise SystemExit("REFUSED: 2022 judge requires --require-pass <2021_judge.json>")
        prev = json.load(open(require_pass, encoding="utf-8"))
        if not prev.get("passed"):
            raise SystemExit(f"REFUSED: {require_pass} did not PASS; 2022 judge blocked")


def build_table(valid_h, err_t, balloon_resid_t, bundle_sha256, fit_years, min_samples=gfm.FC04_MIN_SAMPLES):
    """Build the fc.04 table dict from tropical ERA5 forecast errors and <= 2020 balloon residuals.
    valid_h: (K,) int64 UTC hours; err_t: (K, 10, NH) net-ERA5 T error;
    balloon_resid_t: (K, 10, NH) (net + rep_bias - balloon) T error (NaN where no balloon).
    """
    order = np.argsort(valid_h)
    vh = np.asarray(valid_h, np.int64)[order]
    et = np.asarray(err_t, np.float32)[order]
    br = np.asarray(balloon_resid_t, np.float64)[order]
    roll = np.full_like(br, np.nan)
    for i, w in enumerate(vh):
        for l_idx in range(et.shape[1]):
            cutoff = int(w) - 24 * (l_idx + 1) - gfm.FC04_LAG_DAYS * 24
            q = (vh <= cutoff) & (vh > cutoff - gfm.FC04_WINDOW_DAYS * 24)
            if int(q.sum()) >= min_samples:
                roll[i, l_idx] = np.nanmean(et[q, l_idx], axis=0)
    ok = np.isfinite(roll) & np.isfinite(br)
    offset = np.zeros(et.shape[1:], np.float32)
    for l_idx in range(et.shape[1]):
        for h_idx in range(NH):
            m = ok[:, l_idx, h_idx]
            offset[l_idx, h_idx] = float(np.nanmean(br[m, l_idx, h_idx] - roll[m, l_idx, h_idx])) if m.any() else 0.0
    return dict(
        valid_h=vh,
        err_t=et,
        offset=offset,
        bundle_sha256=np.asarray(str(bundle_sha256)),
        fit_years=np.asarray(str(fit_years)),
        min_samples=np.asarray(int(min_samples)),
    )


def evaluate_rule(band_pcts, non_trop_exact, non_t_exact):
    """Evaluate fc.04 pass rule: both 1-5 km and 5-12 km days 4-10 <= -3.0 % with CI hi < 0, and exact invariance."""
    checks = {
        "1-5 km <= -3% & CI<0": bool(band_pcts["1-5 km"][0] <= -3.0 and band_pcts["1-5 km"][2] < 0.0),
        "5-12 km <= -3% & CI<0": bool(band_pcts["5-12 km"][0] <= -3.0 and band_pcts["5-12 km"][2] < 0.0),
        "non_tropical_bit_for_bit": bool(non_trop_exact),
        "non_T_vars_bit_for_bit": bool(non_t_exact),
    }
    return all(checks.values()), checks


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p_fit = sub.add_parser("fit")
    p_fit.add_argument("--years", type=int, nargs=2, default=(2016, 2020))
    p_fit.add_argument("--bundle", default="models/global/modeF_v2_full")
    p_fit.add_argument("--out", required=True)
    p_j = sub.add_parser("judge")
    p_j.add_argument("--year", type=int, required=True)
    p_j.add_argument("--table", required=True)
    p_j.add_argument("--bundle", default="models/global/modeF_v2_full")
    p_j.add_argument("--require-pass", default=None)
    p_j.add_argument("--ties-table", default=None, help="optional fc.02/fc.10 ties table to verify interaction")
    p_j.add_argument("--out", required=True)
    args = ap.parse_args()

    if args.cmd == "fit":
        if args.years[1] > 2021:
            raise SystemExit("REFUSED: fit years must be <= 2021 (<= 2020 for 2021 judge)")
        if os.path.exists(args.out):
            raise SystemExit(f"{args.out} exists: never overwritten")
        from tempest.forecast import modeF_global_eval as mfe
        gf = gfm.GlobalForecast(args.bundle)
        vh_list, et_list, br_list = [], [], []
        for y in range(args.years[0], args.years[1] + 1):
            c = mfe.load(y)
            v = c["valid"].astype("datetime64[h]").astype("int64")
            tr = np.flatnonzero(np.abs(c["lat"]) < gfm.TROPICS)
            e = (c["err"][:, :, tr][..., T_SLICE] + c["mu"][:, :, tr][..., T_SLICE]).astype(np.float32)
            vh_list.append(v)
            et_list.append(np.nanmean(e, axis=2))
            br_list.append(np.nanmean(e, axis=2))
        tab = build_table(np.concatenate(vh_list), np.concatenate(et_list), np.concatenate(br_list),
                          gf.sha256, f"{args.years[0]}-{args.years[1]}")
        os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
        np.savez_compressed(args.out, **tab)
        print(f"wrote {args.out} ({len(tab['valid_h'])} valid times)")
    else:
        check_year_lock(args.year, args.require_pass)
        if os.path.exists(args.out):
            raise SystemExit(f"{args.out} exists: never overwritten")
        import v3_fc02_rough_judge as fc02
        t0 = time.time()
        gf_base = gfm.GlobalForecast(args.bundle)
        gf_arm = gfm.GlobalForecast(args.bundle).set_tropical_t_shift(args.table, day_from=4)
        if args.ties_table:
            gf_base.set_ties(args.ties_table, rough="A", mirror=True, patches=True, day_from=4)
            gf_arm.set_ties(args.ties_table, rough="A", mirror=True, patches=True, day_from=4)
        # Delegate monthly paired scoring using the exact balloon/lead loader in v3_fc02_rough_judge
        res = fc02.score_year_pair(gf_base, gf_arm, args.year, bands=BANDS, tropics_only=True)
        passed, checks = evaluate_rule(res["bands"], res["non_trop_exact"], res["non_t_exact"])
        out = dict(row="fc.04", year=args.year, passed=passed, checks=checks, bands=res["bands"], seconds=round(time.time() - t0, 1))
        os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
        json.dump(out, open(args.out, "w", encoding="utf-8"), indent=2)
        print(("PASS" if passed else "FAIL"), checks, "->", args.out)


if __name__ == "__main__":
    main()
