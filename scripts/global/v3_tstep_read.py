"""Line 4 of the donor exchange rule (dr.42, 0xd7): T step spread and inversion share of raw b5 nets against balloons and reference nets.

    python scripts/global/v3_tstep_read.py --base b5_A b5_B --arm b5_X --out OUT.json

Per band, on the layers the balloon has: T step rms and sd over the balloon's, share of layers with T rising. Then the share of profiles with T(200 m) > T(10 m),
each case with equal weight, change with a 95 % range over stations. Read only, no verdict."""
import argparse
import json
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]


def main():
    p = argparse.ArgumentParser(); p.add_argument("--base", nargs="+", required=True); p.add_argument("--arm", required=True); p.add_argument("--out", required=True); a = p.parse_args()
    if os.path.exists(a.out):
        raise SystemExit(f"{a.out} exists")
    import rebuild_bench as RB
    import rebuild_exp as RE
    import v3_screen_score as SS
    fc, ft = RB.case_files("b5"); c = pd.read_csv(fc); z = np.load(ft)
    if list(z["case"]) != c.case.tolist() or not c.year.between(*SS.YEARS).all():
        raise SystemExit("b5 cases: truth order or years are not 2019-21")
    H = np.asarray(RE.H, float); y = z["T"].astype(float); mid = .5 * (H[1:] + H[:-1]); names = [*a.base, a.arm]; R = {"bands": {}, "surface": {}}
    X = [np.asarray(x["T"]).astype(float) for x in SS.load(names, c, np.ones(len(c), bool))]
    o = np.diff(y, axis=-1); f = np.isfinite(o)
    for lo, hi in ((0, 1000), (1000, 3000), (3000, 6000), (6000, 12000), (12000, 18000)):
        q = (mid >= lo) & (mid < hi); w = f[:, q]; b = o[:, q][w]; r = R["bands"][f"{lo // 1000}-{hi // 1000} km"] = {"balloon_inverted": float((b > 0).mean())}
        for n, x in zip(names, X):
            d = np.diff(x, axis=-1)[..., q].transpose(0, 2, 1)[w]
            r[n] = dict(step_rms=float(np.sqrt((d ** 2).mean() / (b ** 2).mean())), step_sd=float(d.std() / b.std()), inverted=float((d > 0).mean()))
            print(f"{lo // 1000}-{hi // 1000} km {n:28s} T step rms {r[n]['step_rms']:.3f} sd {r[n]['step_sd']:.3f} of balloons, inverted {r[n]['inverted']:.4f} (balloons {r['balloon_inverted']:.4f})")
    lo, hi = (int(np.argmin(abs(H - h))) for h in (10, 200)); g = np.isfinite(y[:, lo] + y[:, hi]); us, i = np.unique(c.station.to_numpy(str)[g], return_inverse=True); n = len(us)
    s = [(y[:, hi] > y[:, lo])[g].astype(float)] + [(x[..., hi] > x[..., lo]).mean(1)[g] for x in X]
    k = np.random.default_rng(3).integers(0, n, (2000, n)); cnt = np.bincount(i, minlength=n); boot = np.stack([np.bincount(i, t, n) for t in s], 1)[k].sum(1) / cnt[k].sum(1)[:, None]
    for j, m in enumerate(["balloon", *names]):
        R["surface"][m] = dict(share=float(s[j].mean()), arm_minus=[float(s[-1].mean() - s[j].mean()), *map(float, np.percentile(boot[:, -1] - boot[:, j], [2.5, 97.5]))])
        print(f"T(200 m) > T(10 m) {m:28s} {s[j].mean():.4f}, arm minus this {R['surface'][m]['arm_minus']}")
    json.dump(R, open(a.out, "w"), indent=1)


if __name__ == "__main__":
    main()
