"""PC2 M1: does the member-lapse terrain shift repair the temperature below 200 m? Reads finished b5 benches (2019-21), no sampling.

    python scripts/global/v3_m1_read.py --base b5_mr16_s100 --arm b5_mr16_s100_m1ml --out OUT.json

Rule (PC2 brief 4 A1, set before the run): PASS if the balloon's 10 -> 50 m T step lies outside the member range in <= 10 % of the cases, the T CRPS 0-200 m is
<= 1.02 x the station climatology's, and no CRPS level is more than 1 % worse than the base. FAIL if out of range > 15 %, ratio > 1.03 or a level is worse.
NEAR between. Also read, no veto: 90 % coverage of the 10-200 m lapse, share of members with one gradient over 10-50 and 50-100 m, change of u, v and of T above 2 km."""
import argparse
import json
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import v3_s2_score as S  # noqa: E402

H = S.H
I10, I50, I100, I200 = (int(np.flatnonzero(H == z)[0]) for z in (10, 50, 100, 200))
SAME = 5e-6         # K/m, float32 rounding of a T step over 40 m


def crps_low(T, o):
    """(n, heights <= 200 m) fair CRPS over the members present (station climatology members are soundings with gaps); NaN with fewer than 10"""
    k = H <= 200; e = np.sort(T[..., k].astype(float), 1); n = np.isfinite(e).sum(1); i = np.arange(1, e.shape[1] + 1)[None, :, None]
    with np.errstate(invalid="ignore", divide="ignore"):
        c = np.nansum(np.abs(e - o[:, None, k]), 1) / n - np.nansum((2 * i - n[:, None] - 1) * e, 1) / (n * (n - 1))
    return np.where((n >= 10) & np.isfinite(o[:, k]), c, np.nan)


def ratio(a, c):
    ok = np.isfinite(a) & np.isfinite(c); return float(a[ok].mean() / c[ok].mean())


def read(x, y):
    """bench members (n, m, 44), balloons (n, 44) -> what the lowest 200 m look like"""
    T, o = x["T"].astype(float), y["T"]; d, b = T[..., I50] - T[..., I10], o[:, I50] - o[:, I10]; ok = np.isfinite(b) & np.isfinite(d).any(1)
    lap, lb = T[..., I200] - T[..., I10], o[:, I200] - o[:, I10]; ol = np.isfinite(lb) & np.isfinite(lap).any(1); q = np.nanquantile(lap, (.05, .95), axis=1)
    same = np.abs(d / (H[I50] - H[I10]) - (T[..., I100] - T[..., I50]) / (H[I100] - H[I50])) < SAME
    known = np.isfinite(d) & np.isfinite(T[..., I100])
    return dict(out_of_range=float(((b < np.nanmin(d, 1)) | (b > np.nanmax(d, 1)))[ok].mean()), identical_gradient=float(same[known].mean()), lapse_cov90=float(((lb >= q[0]) & (lb <= q[1]))[ol].mean()))


def rule(out, ratio, hurt):
    word = "FAIL" if out > .15 or ratio > 1.03 or hurt else "PASS" if out <= .10 and ratio <= 1.02 else "NEAR"
    return word, f"T step 10-50 m out of range {100 * out:.1f} %, T CRPS 0-200 m {ratio:.3f} x climatology" + ("; " + "; ".join(hurt[:4]) if hurt else "")


def main(argv=None):
    import pandas as pd

    import rebuild_bench as RB
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument("--base", required=True); p.add_argument("--arm", required=True)
    p.add_argument("--clim", default="b5_clim_le2018"); p.add_argument("--out", required=True); a = p.parse_args(argv)
    if os.path.exists(a.out):
        raise SystemExit(f"{a.out} exists; a verdict is never overwritten")
    fc, ft = RB.case_files("b5"); c = pd.read_csv(fc); z = np.load(ft); y = {v: z[v].astype(float) for v in "uvT"}
    if list(z["case"]) != c.case.tolist():
        raise SystemExit("truth order differs from the cases")
    r, lev, low = {}, {}, {}
    for n in (a.clim, a.base, a.arm):
        with np.load(os.path.join(RB.OUT, n + ".npz")) as f:
            if list(f["case"]) != c.case.tolist():
                raise SystemExit(f"{n}: other cases than the truth")
            x = {v: f[v] for v in "uvT"}
        r[n] = read(x, y); low[n] = crps_low(x["T"], y["T"])
        if n != a.clim:
            lev[n] = np.nanmean(S.crps_levels(x, y), 0)
    for n in r:
        r[n]["ratio_to_climatology"] = ratio(low[n], low[a.clim])
    ch = 100 * (lev[a.arm] / lev[a.base] - 1); word, why = rule(r[a.arm]["out_of_range"], r[a.arm]["ratio_to_climatology"], S.guard(ch[None]))
    d = dict(verdict=f"{word} (M1, raw model): {why}", word=word, cases=len(c), base=a.base, arm=a.arm, read=r, change_uv_max=float(np.abs(ch[:2]).max()), change_T_above_2km_max=float(np.abs(ch[2, H > 2000]).max()), level_change=ch.round(3).tolist())
    with open(a.out, "x", encoding="utf-8", newline="\n") as f:
        json.dump(d, f, indent=1)
    for n, q in r.items():
        print(n, " ".join(f"{k} {v:.4f}" for k, v in q.items()))
    print(f"DONE {d['verdict']}", flush=True)


if __name__ == "__main__":
    main()
