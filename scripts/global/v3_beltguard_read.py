"""Wind change between levels and near-ground T inversions of raw nets by latitude belt (dr.40, lines of the rule of `bsd1000_base` that no other reader prints).

    python scripts/global/v3_beltguard_read.py --names b5_mr16_base b5_X --out OUT.json

b5 cases 2019-21; the first name is the reference. Per belt: rms shear of u and v of the members over the balloon's at 1-3, 3-6 and 6-12 km, share of balloon values
outside the members' 5-95 % range (`guards()` of the layer stability reader), and the share of profiles with a T inversion near the ground: highest T at or below 1 km
more than 1 K above T at 10 m (the definition of v3_14_engmf.py), on cases where the balloon has T at 10 m and at 1 km, on the heights the balloon has.
Verdict lines for each later name: `shear 3-6 km` = u and v at least .95 in every belt; `inversion` = share at most .01 under the reference in every belt."""
import argparse
import json
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import v3_layerstab_read as LS  # noqa: E402

BELTS = {"<30": (0, 30), "30-60": (30, 60), ">60": (60, 91)}


def inversion_share(x, y, H):
    """(net, balloon) share of profiles with max T(<= 1 km) - T(10 m) > 1 K; each case has equal weight"""
    w = H <= 1000; o = y["T"][:, w]; t = x["T"][..., w].astype(float); ok = np.isfinite(o[:, 0]) & np.isfinite(o[:, -1]); o, t = o[ok], t[ok]
    seen = np.isfinite(o); up = lambda a, m: np.where(m, a, -np.inf).max(-1) - a[..., 0] > 1
    return float(up(t, seen[:, None]).mean()), float(up(np.where(seen, o, 0), seen).mean()), int(ok.sum())


def lines(ref, arm):
    """the two lines of the rule from the per-belt numbers"""
    return {"shear 3-6 km": all(arm[b][f"shear {k} 3-6 km"] >= .95 for b in arm for k in "uv"),
            "inversion": all(arm[b]["inversion"] >= ref[b]["inversion"] - .01 for b in arm)}


def main():
    p = argparse.ArgumentParser(); p.add_argument("--names", nargs="+", required=True); p.add_argument("--out", required=True); a = p.parse_args()
    import rebuild_bench as RB
    import rebuild_exp as RE
    import v3_screen_score as SS
    if os.path.exists(a.out):
        raise SystemExit(f"{a.out} exists")
    fc, ft = RB.case_files("b5"); c = pd.read_csv(fc); z = np.load(ft)
    if list(z["case"]) != c.case.tolist() or not c.year.between(*SS.YEARS).all():
        raise SystemExit("b5 cases: truth order or years are not 2019-21")
    H = np.asarray(RE.H, float); y = {k: z[k].astype(float) for k in "uvT"}; lat = np.abs(c.lat.to_numpy(float)); R = {}
    for name, x in zip(a.names, SS.load(a.names, c, np.ones(len(c), bool))):
        R[name] = {}
        for belt, (lo, hi) in BELTS.items():
            w = (lat >= lo) & (lat < hi); xb, yb = ({k: q[k][w] for k in "uvT"} for q in (x, y)); g = LS.guards(xb, yb, H)
            net, obs, n = inversion_share(xb, yb, H); g.update(inversion=net, inversion_balloon=obs, cases=int(w.sum()), inversion_cases=n); R[name][belt] = g
            print(f"{name:24s} {belt:5s} shear u, v " + ", ".join(f"{b} {g[f'shear u {b}']:.3f} {g[f'shear v {b}']:.3f}" for b in LS.BANDS) + f" | inversions {net:.3f}, balloons {obs:.3f} ({n} cases)")
    met = {n: lines(R[a.names[0]], R[n]) for n in a.names[1:]}
    for n, m in met.items():
        print(n, "PASS" if all(m.values()) else "FAIL", m)
    with open(a.out, "x", encoding="utf-8") as f:
        json.dump(dict(row="dr.40 belt guards", names=a.names, years=list(SS.YEARS), met=met, belts=R), f, indent=1)


if __name__ == "__main__":
    main()
