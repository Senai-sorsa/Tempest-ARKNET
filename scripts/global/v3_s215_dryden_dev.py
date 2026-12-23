"""V3 s2.15: profile-coupled Dryden scales (tempest/gust/turbulence.py) on DEV 2022-23 members.

Gate (V3_SPRINT_PLAN s2.15, set before): on DEV members, sigma_w inside the day BLH > in the night inversion.
Day = local solar hour 09-17, night = 21-05 (hour = UTC hour + lon / 15). Per case: the member-median of the mean
sigma_w over member levels below that member's bulk-Ri BLH (day) or below its bulk-Ri top of the stable layer (night).
PASS: median over day cases > median over night cases, and the station block bootstrap 95 % CI of the difference > 0.
    python -I scripts/global/v3_s215_dryden_dev.py --tag s215 [--max N] [--members M]"""
import os, sys, json, argparse
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
os.chdir(ROOT)
import numpy as np
import pandas as pd


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="s215"); ap.add_argument("--max", type=int, default=500); ap.add_argument("--members", type=int, default=50)
    a = ap.parse_args()
    log = f"data/kit/v3/{a.tag}.log"
    if os.path.exists(log):
        raise SystemExit(f"{log} exists: use a new --tag")
    from tempest.output.global_atmosphere import GlobalAtmosphere
    from tempest.scoring.score import HEIGHTS
    from tempest.gust import turbulence as tb
    H = np.asarray(HEIGHTS, float); nh = len(H)
    c = pd.read_csv("data/kit/rebuild/dev_cases.csv")
    c = c[c.year.isin((2022, 2023))].reset_index(drop=True)
    t = pd.to_datetime(c.time_utc)
    hr = (t.dt.hour + c.lon / 15.0) % 24
    kind = np.where((hr >= 9) & (hr <= 17), "day", np.where((hr >= 21) | (hr <= 5), "night", ""))
    c = c[kind != ""].assign(kind=kind[kind != ""]).reset_index(drop=True)
    if len(c) > a.max:
        c = c.iloc[np.linspace(0, len(c) - 1, a.max).round().astype(int)].reset_index(drop=True)
    assert set(c.year) <= {2022, 2023}
    ga = GlobalAtmosphere("models/global/bundle_v3")
    val, blh_med = np.empty(len(c)), np.empty(len(c))
    for i, r in enumerate(c.itertuples()):
        X = ga.sample(r.lat, r.lon, r.time_utc, n=a.members, seed=int(i), elevation=float(r.elev))[0]
        u, v, T = X[:, :nh], X[:, nh:2 * nh], X[:, 2 * nh:3 * nh]
        o = tb.profile_scales(H, u, v, T, day=r.kind == "day")
        below = H[None, :] < np.maximum(o["blh"][:, None], H[1])          # at least the two lowest levels
        val[i] = np.median((o["sigma_w"] * below).sum(1) / below.sum(1)); blh_med[i] = np.median(o["blh"])
    d, n = (c.kind == "day").to_numpy(), (c.kind == "night").to_numpy()
    md, mn = float(np.median(val[d])), float(np.median(val[n]))
    rng = np.random.default_rng(5); st = c.station.to_numpy(); us = np.unique(st); diffs = []
    for _ in range(1000):
        pick = np.concatenate([np.flatnonzero(st == s) for s in rng.choice(us, len(us))])
        dd, nn = val[pick][d[pick]], val[pick][n[pick]]
        if len(dd) and len(nn):
            diffs.append(np.median(dd) - np.median(nn))
    lo, hi = np.percentile(diffs, [2.5, 97.5])
    ok = md > mn and lo > 0
    lines = [f"V3 s2.15 profile-coupled Dryden on DEV 2022-23 members (M {a.members}); {int(d.sum())} day / {int(n.sum())} night cases "
             f"of {c.station.nunique()} stations",
             f"sigma_w below the BLH: day median {md:.3f} m/s (BLH median {np.median(blh_med[d]):.0f} m); night median {mn:.3f} m/s "
             f"(stable-layer top median {np.median(blh_med[n]):.0f} m)",
             f"day - night {md - mn:+.3f} m/s, station block bootstrap 95 % CI [{lo:+.3f}, {hi:+.3f}]",
             f"RULE {'PASS' if ok else 'FAIL'}"]
    print("\n".join(lines))
    os.makedirs("data/kit/v3", exist_ok=True)
    open(log, "w").write("\n".join(lines) + "\n")
    json.dump(dict(day=md, night=mn, lo=float(lo), hi=float(hi), n_day=int(d.sum()), n_night=int(n.sum()), passed=bool(ok)),
              open(f"data/kit/v3/{a.tag}.json", "w"), indent=1)


if __name__ == "__main__":
    main()
