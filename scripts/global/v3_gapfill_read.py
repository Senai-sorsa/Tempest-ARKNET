"""iss.54: read the gap-fill arm (rule: V3_SPRINT_PLAN s1.145, 0xa5). Raw nets, 2019-21, Main's numbers for lines 1, 2 and the part of 3 below 1 km.

1. wind step 100 minus 10 m at the open masts by day and by night: masts, base, arm, and how much nearer to the masts the arm is
   (|base - mast| - |arm - mast| of the site means, 95 % range by site; line 1 holds if both ranges are above 0 and
   both gains reach MIN_GAIN: a second seed of the same net alone gives +.011 by day and +.055 [.030, .081] by night)
2. mast wind CRPS at 100 m, change in % (fails if > 1 % with the whole range above 0)
3. balloon u, v CRPS at 50-300 m, only launches that reported a wind at that height (raw reports), change in %
   (cells above 1 km come from v3_screen_score.py)

    python scripts/global/v3_gapfill_read.py --truth TRUTH.npz --ll LL_BASE.npz LL_ARM.npz --b5 B5_BASE B5_ARM --out OUT.json
"""
import argparse
import json
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.dirname(os.path.abspath(__file__))]
import balloon_wind_gaps as bg  # noqa: E402
import rebuild_bench as RB  # noqa: E402
import v3_mr18_lowlevel_judge as J  # noqa: E402
from tempest.geo import holdout  # noqa: E402
from tempest.profiles.to_heights import HEIGHTS  # noqa: E402

B = 2000
MIN_GAIN = 0.10     # m/s, about twice what a change of seed alone gives


def nearer(e, rng):
    """e (sites, 3): mast, base, arm -> gain |base - mast| - |arm - mast| of the means, with its 95 % range by site"""
    def g(m):
        return np.abs(m[..., 1] - m[..., 0]) - np.abs(m[..., 2] - m[..., 0])
    r = g(e[rng.integers(0, len(e), (B, len(e)))].mean(1))
    return [round(float(x), 3) for x in (g(e.mean(0)), *np.percentile(r, [2.5, 97.5]))]


def pct(base, arm, rng):
    p, lo, hi = J.boot(arm, base, rng)
    return [round(100 * (x - 1), 2) for x in (p, lo, hi)]


def member_crps(x, y):
    """x (n, m), y (n,) -> CRPS (n,), m^2 form"""
    x = np.sort(np.asarray(x, float), 1); m = x.shape[1]
    return np.abs(x - y[:, None]).mean(1) - (x * (2 * np.arange(1, m + 1) - m - 1)).sum(1) / m ** 2


def reported(c):
    """b5 case table -> (cases, 5) True where the raw report has a wind near the height"""
    t = pd.to_datetime(c.time_utc).to_numpy().astype("datetime64[h]"); ok = np.zeros((len(c), len(bg.HB)), bool)
    use = ~holdout.locked_mask(c.lat.to_numpy(), c.lon.to_numpy()) & (c.year.to_numpy() <= bg.LAST)
    for sid in np.unique(c.station[use]):
        r = np.flatnonzero(use & (c.station == sid).to_numpy()); q = bg.station((sid, r, t[r]))[1]
        if q is not None:
            ok[q[0]] = q[3] == 0
    return ok


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--truth", required=True); ap.add_argument("--ll", nargs=2, required=True)
    ap.add_argument("--b5", nargs=2, required=True); ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if os.path.exists(a.out):
        raise SystemExit(f"{a.out} exists: never overwritten")
    d = dict(np.load(a.truth)); z = [np.load(p) for p in a.ll]; cases = z[0]["case"]
    assert np.array_equal(cases, z[1]["case"]) and all(str(q["truth"]) == os.path.basename(a.truth) for q in z), "draws of different cases"
    k = [J.case_stats(d, q["x"], cases) for q in z]
    site, bins = d["site"][cases], d["bin"][cases]; G = d["group"][site]; rng = np.random.default_rng(54); rep = {"step_100_10": {}, "mast_crps_pct": {}}
    for g in ("tower", "tower_coast", "tower_forest"):
        q = G == g
        for nm, w in (("day", np.isin(bins, J.DAY)), ("night", np.isin(bins, J.NIGHT))):
            e = J.by_site(site[q & w], k[0]["shear_o"][q & w], k[0]["shear_m"][q & w], k[1]["shear_m"][q & w])
            if len(e) >= 2:
                rep["step_100_10"][f"{g}_{nm}"] = dict(sites=len(e), mast_base_arm=[round(float(x), 3) for x in e.mean(0)], nearer=nearer(e, rng))
        for b, h in enumerate(J.BANDS):
            e = J.by_site(site[q], k[0]["crps"][q, 0, b], k[1]["crps"][q, 0, b])
            if len(e) >= 2:
                rep["mast_crps_pct"][f"{g}_{h}"] = pct(e[:, 0], e[:, 1], rng)
    csv, truth = RB.case_files("b5"); c, t = pd.read_csv(csv), np.load(truth); ok = reported(c)
    n = [np.load(os.path.join(ROOT, "data", "kit", "rebuild", f"{x}.npz")) for x in a.b5]
    assert all(np.array_equal(x["case"], t["case"]) for x in n) and np.array_equal(c.case.to_numpy().astype(str), t["case"].astype(str))
    rep["b5_reported_crps_pct"] = {}
    for m, H in enumerate(bg.HB):
        L = int(np.flatnonzero(np.asarray(HEIGHTS, float) == H)[0])
        for v in "uv":
            y = t[v][:, L].astype(float); r = ok[:, m] & np.isfinite(y)
            if r.sum() < 30:
                continue
            e = J.by_site(c.station.to_numpy()[r], *(member_crps(x[v][r][:, :, L], y[r]) for x in n))
            rep["b5_reported_crps_pct"][f"{v}_{int(H)}"] = dict(cases=int(r.sum()), sites=len(e), pct=pct(e[:, 0], e[:, 1], rng))
    s = rep["step_100_10"]; m = rep["mast_crps_pct"]["tower_100"]
    rep["line1"] = all(s[f"tower_{w}"]["nearer"][1] > 0 and s[f"tower_{w}"]["nearer"][0] >= MIN_GAIN for w in ("day", "night"))
    rep["line2"] = not (m[0] > 1 and m[1] > 0)
    rep["line3_below_1km"] = not any(x["pct"][0] > 1 and x["pct"][1] > 0 for x in rep["b5_reported_crps_pct"].values())
    json.dump(rep, open(a.out, "w"), indent=1)
    print(json.dumps(rep, indent=1)); print("wrote", a.out)


if __name__ == "__main__":
    main()
