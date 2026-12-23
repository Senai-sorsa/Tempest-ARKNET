"""FR-11 R5-S5 follow-up (2026-12-11): opt-in LLJ shape variants after the base check FAILED (freq ratio 0.38). Read-only.

Post-hoc on member speed profiles at SGP C1, 04 UTC, H = 100-2000 m (fr11_llj.py). Variants:
  igra_rand / igra_ana : R5-S1 balloon-rank reorder (tempest.calibrate.balloon_ranks), speed ranks per height, IGRA pool
  lid_rand / lid_ana   : same reorder, templates = SGP lidar profiles at 04 UTC (right hour, right site)
  qm                   : per-height quantile map of member speed -> lidar climatology (changes marginals)
  qm+lid_rand, qm+igra_rand : both
Protocol (no choosing on DEV): select on VAL = lidar nights May-Sep 2018-21 with templates / QM targets from 2010-17 and
IGRA < 2018; then refit pools on <= 2021 (IGRA < 2022) and apply the chosen variant once to DEV 2022-23 (fr11_llj_dev_s*.npz).
Same pass rule as FR-11 (FINISHING_PLAN).

  python -E -P -W ignore data/kit/rebuild/fr11_llj_shape.py check
  python -E -P -W ignore data/kit/rebuild/fr11_llj_shape.py run
"""
import argparse
import datetime as dt
import os
import sys

import numpy as np

sys.path.insert(0, os.getcwd())
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fr11_llj as F  # noqa: E402

CACHE = "data/kit/rebuild/fr11_shape_cache.npz"
VARIANTS = ("none", "igra_rand", "igra_ana", "lid_rand", "lid_ana", "qm", "qm+lid_rand", "qm+igra_rand")


def summer(y0, y1):
    out = []
    for y in range(y0, y1 + 1):
        d = dt.date(y, 5, 1)
        while d <= dt.date(y, 9, 30):
            out.append(d)
            d += dt.timedelta(days=1)
    return out


def lidar(y0, y1):
    assert y1 <= 2021
    days, S = [], []
    for d in summer(y0, y1):
        o = F.obs(d)
        if o is not None:
            days.append(d)
            S.append(np.hypot(*o))
    return np.array(days, "datetime64[D]"), np.array(S)


def igra_pool(before_year):
    """-> (K, len(H)) IGRA speed profiles near SGP, month +-1 of Jun-Aug (covers May-Sep), launch hour within 3 h of 04 UTC."""
    from tempest.calibrate.balloon_ranks import Pool, NH
    from tempest.profiles.to_heights import HEIGHTS
    p, out = Pool(before_year), []
    idx = [int(np.flatnonzero(HEIGHTS == h)[0]) for h in F.H]
    for m in (6, 7, 8):
        c = p.candidates(F.LAT, F.LON, np.datetime64(f"2001-{m:02d}-01T{F.HOUR:02d}"), 500.0, 3)
        out.append(np.hypot(c[:, idx], c[:, [NH + i for i in idx]]))
    s = np.concatenate(out)
    return s[np.isfinite(s).all(1)]


def reorder(S, pool, rng, analog):
    """S (nights, n, H) -> same values per (night, height), members re-ranked to n templates from pool (K, H)."""
    out = np.empty_like(S)
    sd = pool.std(0) + 1e-6
    for r in range(len(S)):
        n = S.shape[1]
        if analog:
            pick = np.argsort((((pool - S[r].mean(0)) / sd) ** 2).mean(1))[:n]
        else:
            pick = rng.choice(len(pool), n, replace=len(pool) < n)
        t = pool[pick] + rng.normal(0, 1e-6, (n, pool.shape[1]))        # break ties at random
        rk = np.argsort(np.argsort(t, 0), 0)                            # template rank per height
        out[r] = np.take_along_axis(np.sort(S[r], 0), rk, 0)
    return out


def qmap(S, member_ref, target):
    """Per-height empirical quantile map: member_ref (M, H) CDF -> target (K, H) quantiles."""
    out = np.empty_like(S)
    q = np.linspace(0, 1, 201)
    for h in range(S.shape[-1]):
        a, b = np.quantile(member_ref[:, h], q), np.quantile(target[:, h], q)
        out[..., h] = np.interp(S[..., h], a, b)                         # clamps beyond the fitted range
    return out


def apply(v, S, pools, rng):
    lid, ig, mref = pools
    if v.startswith("qm"):
        S = qmap(S, mref, lid)
    if v.endswith("igra_rand"):
        S = reorder(S, ig, rng, False)
    elif v == "igra_ana":
        S = reorder(S, ig, rng, True)
    elif v.endswith("lid_rand"):
        S = reorder(S, lid, rng, False)
    elif v == "lid_ana":
        S = reorder(S, lid, rng, True)
    return S


def score(S, so):
    L_o, nose_o, vx_o = F.llj(so)
    L_m, nose_m, vx_m = F.llj(S)
    fo, fm, dn, rv = F.summary(L_o, L_m.ravel(), nose_o, nose_m.ravel(), vx_o, vx_m.ravel())
    cells = dict(freq=bool(0.8 <= fm / fo <= 1.25), nose=bool(abs(dn) <= 250), vmax=bool(0.9 <= rv <= 1.1))
    dist = abs(np.log(fm / fo)) + abs(dn) / 250 + abs(np.log(rv))
    return fm / fo, dn, rv, cells, dist


def members_for(days, n, seed0):
    S = []
    for j, d in enumerate(days.astype(object)):
        um, vm = F.members(dt.datetime(d.year, d.month, d.day, F.HOUR, tzinfo=dt.timezone.utc), n, seed0 + j)
        S.append(np.hypot(um, vm))
    return np.array(S)


def run(args):
    if os.path.exists(CACHE):
        z = np.load(CACHE)
        lid_a, lid_b, val_days, val_obs, Sval = z["lid_a"], z["lid_b"], z["val_days"], z["val_obs"], z["Sval"]
    else:
        _, lid_a = lidar(2010, 2017)
        val_days, val_obs = lidar(2018, 2021)
        print(f"lidar 04 UTC May-Sep: 2010-17 {len(lid_a)} nights, 2018-21 {len(val_obs)} nights", flush=True)
        Sval = members_for(val_days, args.n, 7 * 100003)                    # members on the VAL nights (QM reference too)
        lid_b = np.concatenate([lid_a, val_obs])
        np.savez(CACHE, lid_a=lid_a, lid_b=lid_b, val_days=val_days, val_obs=val_obs, Sval=Sval)
    ig_a, ig_b = igra_pool(2018), igra_pool(2022)
    print(f"IGRA pool near SGP at {F.HOUR:02d}+-3 UTC: < 2018 {len(ig_a)}, < 2022 {len(ig_b)} soundings", flush=True)
    mref = Sval.reshape(-1, F.H.size)
    best = None
    print("VAL 2018-21 (templates/QM targets 2010-17, IGRA < 2018; QM member reference = these VAL members, in-sample):")
    for v in VARIANTS:
        if v.startswith("igra") or v.endswith("igra_rand"):
            if len(ig_a) < Sval.shape[1]:
                print(f"  {v:13s} skipped: IGRA pool {len(ig_a)} < n")
                continue
        S = apply(v, Sval, (lid_a, ig_a, mref), np.random.default_rng(3))
        r, dn, rv, cells, dist = score(S, val_obs)
        ok = all(cells.values())
        print(f"  {v:13s} freq ratio {r:.2f}  nose diff {dn:+.0f} m  Vmax ratio {rv:.2f}  {cells}  dist {dist:.3f} -> "
              f"{'PASS' if ok else 'FAIL'}", flush=True)
        if v != "none" and (best is None or (ok, -dist) > (best[1], -best[2])):
            best = (v, ok, dist)
    v = best[0]
    print(f"chosen on VAL: {v}; apply once to DEV 2022-23 with pools <= 2021", flush=True)
    res = {}
    for seed in (0, 1):
        z = np.load(f"data/kit/rebuild/fr11_llj_{args.dev_tag}_s{seed}.npz")
        so = np.hypot(z["uo"], z["vo"])
        S = apply(v, z["S"], (lid_b, ig_b, mref), np.random.default_rng(100 + seed))
        r, dn, rv, cells, _ = score(S, so)
        res[seed] = all(cells.values())
        print(f"DEV seed {seed}: {v}: freq ratio {r:.2f}  nose diff {dn:+.0f} m  Vmax ratio {rv:.2f}  {cells} -> "
              f"{'PASS' if res[seed] else 'FAIL'}", flush=True)
        print("   mean speed obs/members: " + "  ".join(f"{h:.0f}:{a:.1f}/{c:.1f}" for h, a, c in zip(F.H, so.mean(0), S.mean((0, 1)))))
    print(f"verdict: {'PASS' if res[0] and res[1] else 'FAIL'} (seed-1 twin {'same' if res[0] == res[1] else 'differs'})")


def _check():
    rng = np.random.default_rng(0)
    S = rng.gamma(4, 2, (3, 20, F.H.size))
    pool = rng.gamma(4, 3, (50, F.H.size))
    for an in (False, True):
        R = reorder(S, pool, rng, an)
        assert np.allclose(np.sort(R, 1), np.sort(S, 1)), "reorder must keep per-height values"
    Q = qmap(S, S.reshape(-1, F.H.size), pool)
    assert np.all(np.diff(Q[0, np.argsort(S[0, :, 0]), 0]) >= -1e-9), "qm must be monotone"
    assert abs(np.median(Q[..., 0]) - np.median(pool[:, 0])) < 1.5
    print("self-check ok")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["check", "run"])
    ap.add_argument("--n", type=int, default=50)
    ap.add_argument("--dev-tag", default="dev")
    a = ap.parse_args()
    _check() if a.cmd == "check" else run(a)
