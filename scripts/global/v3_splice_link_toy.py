"""Does the 11 km splice of the fine-tune targets break the T link above it? (s1.146 / dr.24, reading only, no verdict)

    python scripts/global/v3_splice_link_toy.py --base b5_i5e_base --arm b5_gxs_lr4nf4k_s100 --out OUT.json

Builds the T target of the fine-tune by hand on the 2019-21 b5 cases: balloon below 11 km; from 11 km up a base-net member + w x (balloon - member) at 10.5 km,
w = 1 at 11 km to 0 at 15.5 km (ft_anchor_taper 4500). Link = correlation about the base net's ensemble mean, station mean removed, as v3_tlink_read.py does for balloons."""
import argparse
import json
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
SEAM, TAPER = 11000., 4500.; PAIRS = ((9, 12), (9, 14), (11, 14), (12, 15), (13, 16), (14, 17), (15, 18))


def main():
    p = argparse.ArgumentParser(); p.add_argument("--base", required=True); p.add_argument("--arm", required=True); p.add_argument("--out", required=True); a = p.parse_args()
    import rebuild_bench as RB
    import rebuild_exp as RE
    import v3_screen_score as SS
    if os.path.exists(a.out):
        raise SystemExit(f"{a.out} exists")
    fc, ft = RB.case_files("b5"); c = pd.read_csv(fc); z = np.load(ft)
    if list(z["case"]) != c.case.tolist() or not c.year.between(*SS.YEARS).all():
        raise SystemExit("b5 cases: truth order or years are not 2019-21")
    H = np.asarray(RE.H, float); y = z["T"].astype(float); lat = np.abs(c.lat.to_numpy(float)); st = c.station.to_numpy(str)
    B, A = (x["T"].astype(float) for x in SS.load([a.base, a.arm], c, np.ones(len(c), bool)))
    j = int(np.flatnonzero(H >= SEAM)[0]); w = np.where(H >= SEAM, np.clip(1 - (H - H[j]) / TAPER, 0, 1), 0)
    off = (y[:, None] - B)[..., j - 1:j]; tgt = np.where(H >= SEAM, B + w * off, y[:, None])
    mean = B.mean(1, keepdims=True); R = {}
    for belt, (lo, hi) in {"<30": (0, 30), "30-60": (30, 60), ">60": (60, 91)}.items():
        for p0, p1 in PAIRS:
            h = [int(np.argmin(abs(H - q * 1000))) for q in (p0, p1)]; r = {}
            ok = (lat >= lo) & (lat < hi) & np.isfinite(y[:, h]).all(1) & np.isfinite(y[:, j - 1]); i = np.unique(st[ok], return_inverse=True)[1]
            for name, x, m, anom in (("balloon", y[:, None], mean, 1), ("target", tgt, mean, 1), ("base", B, mean, 0), ("fine-tune", A, A.mean(1, keepdims=True), 0)):
                e = (x - m)[ok][..., h]
                if anom:
                    s = np.stack([np.bincount(i, e[..., k].mean(1)) / np.bincount(i) for k in (0, 1)], 1); e = e - s[i][:, None]
                r[name] = float((e[..., 0] * e[..., 1]).sum() / np.sqrt((e[..., 0] ** 2).sum() * (e[..., 1] ** 2).sum()))
            R[f"{belt} {p0}-{p1} km"] = r; print(f"{belt:6s}{p0}-{p1} km " + "  ".join(f"{k} {v:+.2f}" for k, v in r.items()))
    with open(a.out, "x", encoding="utf-8") as f:
        json.dump(dict(row="s1.146 splice toy", verdict="READ", base=a.base, arm=a.arm, years=list(SS.YEARS), links=R), f, indent=1)


if __name__ == "__main__":
    main()
