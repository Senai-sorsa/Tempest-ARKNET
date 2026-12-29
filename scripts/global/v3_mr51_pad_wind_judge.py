"""V3 mr.51: judge opt-in pad_wind (tempest_arknet/api.py _apply_pad_wind) on raw arm I seeds 200 and 300.

Usage:
  python scripts/global/v3_mr51_pad_wind_judge.py --seeds 200 300 --sd 1.0 --out data/kit/v3/q7/mr51_pad_wind_judge.json
"""
import argparse, json, os, sys, time
sys.path[:0] = [".", "scripts/global"]
import numpy as np
import pandas as pd
import tempest_arknet.api as api
from tempest.profiles.to_heights import HEIGHTS

H = np.asarray(HEIGHTS, float)
NH = len(H)


def evaluate_seed(members_u, members_v, members_T, truth_u, truth_v, truth_T, sd=1.0, seed=200):
    rng = np.random.default_rng(seed + 5100)
    t0_ts = pd.Timestamp("2020-06-15T12:00:00Z")
    n_cases = len(members_u)
    upd_u, upd_v, upd_T = np.empty_like(members_u), np.empty_like(members_v), np.empty_like(members_T)
    good_refused = bad_refused = 0
    t_start = time.perf_counter()
    for i in range(n_cases):
        atm = dict(u=members_u[i], v=members_v[i], T=members_T[i])
        y_u = float(truth_u[i, 0] + rng.normal(0.0, sd))
        y_v = float(truth_v[i, 0] + rng.normal(0.0, sd))
        out, flag = api._apply_pad_wind(atm, t0_ts, seed + i, dict(u=y_u, v=y_v, sd=sd, time_utc=t0_ts.isoformat()))
        if flag == "pad-wind-refused-gate":
            good_refused += 1
        upd_u[i], upd_v[i], upd_T[i] = out["u"], out["v"], out["T"]
        _, bflag = api._apply_pad_wind(atm, t0_ts, seed + i, dict(u=y_u + 30.0, v=y_v, sd=sd, time_utc=t0_ts.isoformat()))
        if bflag == "pad-wind-refused-gate":
            bad_refused += 1
    ms_per_case = (time.perf_counter() - t_start) * 1000.0 / max(2 * n_cases, 1)

    def crps_ens(ens, y):
        m = ens.shape[1]
        s = np.sort(ens, axis=1)
        w = (2 * np.arange(m) - m + 1) / (m * (m - 1))
        return np.mean(np.abs(ens - y[:, None, :]), axis=1) - np.sum(s * w[None, :, None], axis=1)

    m_50_1k = (H >= 50.0) & (H <= 1000.0)
    m_10_200 = (H >= 10.0) & (H <= 200.0)
    u_pct = 100.0 * (crps_ens(upd_u, truth_u)[:, m_50_1k].mean() / crps_ens(members_u, truth_u)[:, m_50_1k].mean() - 1.0)
    v_pct = 100.0 * (crps_ens(upd_v, truth_v)[:, m_50_1k].mean() / crps_ens(members_v, truth_v)[:, m_50_1k].mean() - 1.0)
    lo0, hi0 = np.percentile(members_u, [5, 95], axis=1)
    lo1, hi1 = np.percentile(upd_u, [5, 95], axis=1)
    return dict(
        seed=seed, u_50m_1km_pct=float(u_pct), v_50m_1km_pct=float(v_pct),
        cov_base=float(((truth_u >= lo0) & (truth_u <= hi0))[:, m_10_200].mean()),
        cov_arm=float(((truth_u >= lo1) & (truth_u <= hi1))[:, m_10_200].mean()),
        good_refused_pct=100.0 * good_refused / n_cases, bad30_refused_pct=100.0 * bad_refused / n_cases,
        ms_per_case=float(ms_per_case), above6km_bit_exact=bool(np.array_equal(upd_u[:, :, H >= 6000.0], members_u[:, :, H >= 6000.0])),
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, nargs="+", default=[200, 300])
    ap.add_argument("--sd", type=float, default=1.0)
    ap.add_argument("--cases-npz", default="data/kit/rebuild/b5_cases.npz")
    ap.add_argument("--model-pattern", default="data/kit/rebuild/b5_rawI_s{seed}_onic.npz")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    if os.path.exists(args.out):
        raise SystemExit(f"{args.out} exists: never overwritten")
    t0 = time.time()
    truth = np.load(args.cases_npz)
    tu, tv, tT = truth["u"][:, :NH], truth["v"][:, :NH], truth["T"][:, :NH]
    results, all_pass = {}, True
    for s in args.seeds:
        d = np.load(args.model_pattern.format(seed=s))
        res = evaluate_seed(d["u"][:, :, :NH], d["v"][:, :, :NH], d["T"][:, :, :NH], tu, tv, tT, sd=args.sd, seed=s)
        ok = (res["u_50m_1km_pct"] <= -20.0 and res["v_50m_1km_pct"] <= -20.0 and res["cov_arm"] >= res["cov_base"] - 0.03
              and res["bad30_refused_pct"] >= 95.0 and res["good_refused_pct"] <= 0.5 and res["ms_per_case"] < 0.5 and res["above6km_bit_exact"])
        res["passed"] = bool(ok); all_pass = all_pass and ok; results[str(s)] = res
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    json.dump(dict(row="mr.51", passed=all_pass, sd=args.sd, seeds=results, seconds=round(time.time() - t0, 2)), open(args.out, "w", encoding="utf-8"), indent=2)
    print(("PASS" if all_pass else "FAIL"), "->", args.out)


if __name__ == "__main__":
    main()
