"""s1.194 judge: joint wind draw, cells blended after they answer (api.UPPER_WIND_JOINT_FORM = "v5", upper_wind_joint.draw_v5).

RULE (V3_SPRINT_PLAN s1.194, set 2026-12-23 before any served run): the rules of s1.182 and s1.192 as written, with v5 in place
of v3, and also
  (a) largest change of the mean at most .5 m/s per .2 deg of latitude and per day (bundle v3 for s1.182, no tide; bundle v4
      with the tide for s1.192; A offsets 0, +-10 m/s; hours 2, 8, 14, 20 UTC)
  (b) one member with a fixed seed at most .5 m/s per .2 deg of latitude (served function, 24 members, seeds 0-3, both bundles)
  (c) u and v 36-70 km CRPS not worse than the v3 draw, upper CI end at most +.5 % (rockets, the s1.182 judge's 9,000 flights
      and station-fold bundles, same random streams: the v3 draw is recorded beside each v5 call)
Miss = v3 draw stays.
How: upper_wind_joint.FORM = "v5" for both judges (they call upper_wind_joint.served without a form). s1.182 rule 5 (mean jump
per .1 deg / .1 day) and s1.192 rule 7 (mean jump with the tide per .2 deg / day) are recomputed with the v5 mean (their own
sweeps use the v3 formula; their numbers are kept as v3 references). s1.182 runs with S1182_TOP=77 (v3 bundle form).
Usage: v3_s1194_joint_v5_judge.py <rocket.npz> <rocket_served2.npz> <spread bundle dir> <tide_v.npz> <joint_wind_v4.npz> <out.json>"""
import importlib.util, json, os, sys, time
import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
UL = os.path.join(ROOT, "docs", "ideas", "upper_levels_2026-12-22")
JUMP, CRPS_HI = 0.5, 0.5


def _load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, "scripts", "global", name + ".py"))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


def mean_sweep(uwj, utv, B, TB, step_lat, step_doy, hours):
    """largest change of the v5 conditional mean (+ the tide in v if TB) between neighbouring latitudes / days."""
    nh = int(B["hi"].size); nl = uwj.NL; hi = B["hi"].astype(float); jump, where = 0.0, []
    for hemi in (1, -1):
        for kind in ("lat", "doy"):
            if kind == "lat":
                la_s = hemi * np.arange(0.0, 90.0 + 1e-9, step_lat); do_s = np.full(la_s.size, 15.0)
            else:
                do_s = np.r_[np.arange(0.0, 365.0, step_doy), 0.0]; la_s = np.full(do_s.size, hemi * 45.0)
            for Aoff in (0.0, 10.0, -10.0):
                for hour in (hours if TB is not None else (None,)):
                    mh = np.zeros((la_s.size, 2, nh))
                    if TB is not None:
                        mh[:, 1] = np.stack([utv.part(TB, float(a_), 0.0, float(q_), hour, hi * 1000.0, 34_000.0) for a_, q_ in zip(la_s, do_s)])
                    low_dep = (np.full((la_s.size, 2, nl), Aoff) - mh[:, :, :1]).reshape(la_s.size, -1)
                    mean = uwj.mean_v5(B, la_s, do_s, low_dep) + mh.reshape(la_s.size, -1)
                    dj = np.abs(np.diff(mean, axis=0)).max(1); kj = int(dj.argmax())
                    where.append([hemi, kind, Aoff, hour, round(float(dj[kj]), 3), round(float(la_s[kj]), 1), round(float(do_s[kj]), 1)])
                    jump = max(jump, float(dj[kj]))
    return round(jump, 3), where


def member_sweep(uwj, B, form):
    """(b) one member, fixed seed: largest change of the served wind above 34 km per .2 deg of latitude (doy 15), and per day
    at +-45 deg (reported)."""
    h = np.arange(0.0, 90e3 + 1, 1000.0); n = 24; off = np.linspace(-10, 10, n)[:, None]
    u0 = np.linspace(0, 40, h.size)[None, :] + off; v0 = 5.0 - 0.5 * off + np.zeros_like(u0); up = h > 34e3
    lat_j = doy_j = 0.0
    for seed in range(4):
        for hemi in (1, -1):
            o = np.stack([np.stack(uwj.served(u0, v0, u0 + 1, v0 - 1, h, la, 15.0, seed, B, form=form)) for la in hemi * np.arange(0.0, 90.0 + 1e-9, 0.2)])
            lat_j = max(lat_j, float(np.abs(np.diff(o[..., up], axis=0)).max()))
            if seed == 0:
                o = np.stack([np.stack(uwj.served(u0, v0, u0 + 1, v0 - 1, h, hemi * 45.0, q, seed, B, form=form)) for q in np.r_[np.arange(0.0, 365.0, 1.0), 0.0]])
                doy_j = max(doy_j, float(np.abs(np.diff(o[..., up], axis=0)).max()))
    return round(lat_j, 3), round(doy_j, 3)


def main(rk, rs, spread_dir, tide_path, bundle4, out):
    t0 = time.time()
    sys.path[:0] = [ROOT]
    from tempest.output import upper_wind_joint as uwj
    from tempest.output import upper_tide_v as utv
    B3 = uwj.load(os.path.join(UL, "scripts_short_waves", "joint_wind_v3.npz")); B4 = uwj.load(bundle4); TB = utv.load(tide_path)
    res = {"form": "v5", "bundle_v3": "joint_wind_v3.npz", "bundle_v4": bundle4, "tide": tide_path, "spread_bundle": spread_dir}

    # (a), (b): cheap, first
    res["a_mean_jump_v3_bundle_02deg_1day"], res["a_where_v3"] = mean_sweep(uwj, utv, B3, None, 0.2, 1.0, None)
    res["a_mean_jump_v4_tide_02deg_1day"], res["a_where_v4"] = mean_sweep(uwj, utv, B4, TB, 0.2, 1.0, (2.0, 8.0, 14.0, 20.0))
    res["b_member"] = {}
    for nm, B in (("v3_bundle", B3), ("v4_bundle", B4)):
        for form in ("v5", "v3"):
            la_j, do_j = member_sweep(uwj, B, form)
            res["b_member"][f"{nm}_{form}"] = {"per_02deg": la_j, "per_day_reported": do_j}
    print("(a) v5 mean jump per .2 deg / day: bundle v3", res["a_mean_jump_v3_bundle_02deg_1day"], "| bundle v4 + tide", res["a_mean_jump_v4_tide_02deg_1day"],
          "\n(b) one member fixed seed (v3 form = reference)", res["b_member"], round(time.time() - t0), "s", flush=True)

    # s1.182 judge with v5, recording the v3 draw beside each call (same arguments, same seed)
    REC = {}; served0 = uwj.served

    def served_rec(u0, v0, u1, v1, h, lat, doy, seed, b, form=None):
        REC[int(seed)] = np.stack(served0(u0, v0, u1, v1, h, lat, doy, seed, b, form="v3"))
        return served0(u0, v0, u1, v1, h, lat, doy, seed, b, form="v5")
    uwj.FORM = "v5"; uwj.served = served_rec; os.environ["S1182_TOP"] = "77"
    try:
        r182, X = _load("v3_s1182_joint_wind_judge").main(rk, rs, spread_dir, out + ".s1182_v5.json")
    finally:
        uwj.served = served0
    ARM, yk, h, blk, wB = X["ARM"], X["yk"], X["h"], X["blk"], X["wB"]; N, _, n, _ = ARM["joint"].shape
    assert sorted(REC) == list(range(N)), "v3 record does not cover every flight once"
    V3 = np.stack([REC[j] for j in range(N)]); assert np.isfinite(V3).all()
    assert np.array_equal(V3[..., h <= 34e3], ARM["joint"][..., h <= 34e3])
    nb = blk.max() + 1

    def crps(x, y):
        x = np.sort(x, 2); w = 2 * np.arange(1, n + 1) - n - 1
        return np.abs(x - y[:, :, None]).mean(2) - (x * w[None, None, :, None]).sum(2) / (n * (n - 1))

    def ratio(a_, b_):
        q = np.isfinite(a_) & np.isfinite(b_); sm = lambda v: np.bincount(blk, np.where(q, v, 0).reshape(N, -1).sum(1), nb)
        A_, B_ = sm(a_), sm(b_); t = (wB @ A_) / (wB @ B_) - 1
        return [round(float(100 * (A_.sum() / B_.sum() - 1)), 2), round(float(100 * np.quantile(t, .025)), 2), round(float(100 * np.quantile(t, .975)), 2)]
    res["c"] = {}
    for nm, z0, z1 in (("36_70", 36, 70), ("40_64", 40, 64), ("64_76", 64, 76)):
        g = (h >= z0 * 1e3) & (h <= z1 * 1e3) & np.isin(h, np.arange(z0, z1 + 1) * 1e3)
        s5, s3 = crps(ARM["joint"][..., g], yk[..., g]), crps(V3[..., g], yk[..., g])
        res["c"][nm] = {c: ratio(s5[:, q], s3[:, q]) for q, c in enumerate("uv")}
    print("(c) CRPS v5 vs v3 draw, rockets:", res["c"], flush=True)
    r182 = dict(r182); r182["v3_formula_max_mean_jump_ms_reference"] = r182["max_mean_jump_ms"]
    r182["max_mean_jump_ms"], r182["mean_jump_where_v5"] = mean_sweep(uwj, utv, B3, None, 0.1, 0.1, None)
    r182["rules"] = dict(r182["rules"]); r182["rules"]["5_no_jump_over_0p5"] = r182["max_mean_jump_ms"] <= JUMP
    res["s1182_with_v5"] = {k: r182[k] for k in ("scores", "energy", "roughness_34_36_38_66", "max_mean_jump_ms", "v3_formula_max_mean_jump_ms_reference", "rules") if k in r182}
    print("s1.182 rules with v5 (rule 5 on the v5 mean, .1 deg / .1 day):", r182["rules"], round(time.time() - t0), "s", flush=True)

    # s1.192 judge with v5 (both arms through the served function, form v5)
    uwj.FORM = "v5"
    try:
        r192 = dict(_load("v3_s1192_tide_v_judge").main(rk, rs, spread_dir, tide_path, bundle4, out + ".s1192_v5.json"))
    finally:
        uwj.FORM = "v3"
    r192["v3_formula_max_mean_jump_ms_reference"] = r192["max_mean_jump_ms"]; r192["max_mean_jump_ms"] = res["a_mean_jump_v4_tide_02deg_1day"]
    r192["rules"] = dict(r192["rules"]); r192["rules"]["7_mean_jump_le_0p5"] = r192["max_mean_jump_ms"] <= JUMP
    res["s1192_with_v5"] = {k: r192[k] for k in ("v_36_70", "station_share_better", "v_36_70_night", "u_36_70", "v_step1_36_70", "range90_v_40_66",
                                                   "balance_v_36_70_notide_vs_v3", "max_mean_jump_ms", "v3_formula_max_mean_jump_ms_reference", "rules") if k in r192}
    print("s1.192 rules with v5 (rule 7 on the v5 mean + tide):", r192["rules"], round(time.time() - t0), "s", flush=True)

    rules = {f"s1182_{k}": bool(v) for k, v in r182["rules"].items()}
    rules.update({f"s1192_{k}": bool(v) for k, v in r192["rules"].items()})
    rules["a_mean_jump_le_0p5_both"] = max(res["a_mean_jump_v3_bundle_02deg_1day"], res["a_mean_jump_v4_tide_02deg_1day"]) <= JUMP
    rules["b_member_fixed_seed_le_0p5_both"] = max(res["b_member"]["v3_bundle_v5"]["per_02deg"], res["b_member"]["v4_bundle_v5"]["per_02deg"]) <= JUMP
    rules["c_crps_u_v_36_70_upper_ci_le_0p5"] = all(res["c"]["36_70"][c][2] <= CRPS_HI for c in "uv")
    res["rules"] = rules; res["verdict"] = "PASS" if all(rules.values()) else "FAIL"; res["secs"] = round(time.time() - t0)
    res["verdict_s1182_part"] = "PASS" if all(r182["rules"].values()) else "FAIL"; res["verdict_s1192_part"] = "PASS" if all(r192["rules"].values()) else "FAIL"
    print("rules", rules, "\nVERDICT s1194", res["verdict"], "| s1.182 part", res["verdict_s1182_part"], "| s1.192 part", res["verdict_s1192_part"], flush=True)
    tmp = out + ".tmp"
    with open(tmp, "w") as fh: json.dump(res, fh, indent=1, default=str)
    os.replace(tmp, out)


if __name__ == "__main__":
    main(*sys.argv[1:7])
