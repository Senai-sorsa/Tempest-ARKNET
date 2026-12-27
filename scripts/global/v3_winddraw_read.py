"""iss.56 / idea ft-wind-draw-at-need: is the wind of a fine-tune as rough as balloons? Raw b5 draws, 2019-21, arm against its reference.

rough   variance of wind steps between all model heights exactly 500 m apart (members) over that of the balloons,
        u and v at 1-5 and 5-11 km
eos     error of the member mean over the member spread (with 1 + 1/members), u and v at 0-.5, 1-5 and 5-11 km
shear   mean size of the wind difference between 100 and 500 m, m/s
Ranges are 95 %, stations resampled. Lines of the rule (sprint plan s1.145; the cell line comes from v3_screen_score.py):
line1 every rough within .90-1.10 | line2 rough falls with a clear range, u and v at 1-5 km | line3 eos <= 1.04 | line4 shear >= .97 of the reference

    python scripts/global/v3_winddraw_read.py --base B5_BASE --arm B5_ARM --out OUT.json
"""
import argparse
import json
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.dirname(os.path.abspath(__file__))]
import rebuild_bench as RB  # noqa: E402
from tempest.profiles.to_heights import HEIGHTS  # noqa: E402

H = np.asarray(HEIGHTS[:44], float)
ROUGH = {"1-5": (1000, 5000), "5-11": (5000, 11000)}
EOS = {"0-.5": (0, 500), "1-5": (1000, 5000), "5-11": (5000, 11000)}
PAIR = np.array(np.nonzero(H[None] - H[:, None] == 500))
B = 2000


def parts(x, y):
    """x dict v -> (cases, members, 44), y dict v -> (cases, 44) -> per case sums: name -> (cases, 2) numerator, denominator"""
    r = {}
    for v in "uv":
        for b, (lo, hi) in ROUGH.items():
            i, j = PAIR[:, (H[PAIR[0]] >= lo) & (H[PAIR[1]] <= hi)]; do, dm = y[v][:, j] - y[v][:, i], x[v][:, :, j] - x[v][:, :, i]; g = np.isfinite(do)
            r[f"rough {v} {b}"] = np.stack([np.where(g, (dm ** 2).mean(1), 0).sum(1), np.where(g, do ** 2, 0).sum(1)], 1)
        for b, (lo, hi) in EOS.items():
            s = (H >= lo) & (H <= hi); g = np.isfinite(y[v][:, s]); m = x[v][:, :, s]; k = m.shape[1]
            r[f"eos {v} {b}"] = np.stack([np.where(g, (m.mean(1) - y[v][:, s]) ** 2, 0).sum(1), np.where(g, m.var(1, ddof=1) * (1 + 1 / k), 0).sum(1)], 1)
    a, b = np.flatnonzero(H == 100)[0], np.flatnonzero(H == 500)[0]
    do = np.hypot(*(y[v][:, b] - y[v][:, a] for v in "uv")); g = np.isfinite(do)
    r["shear"] = np.stack([np.where(g, np.hypot(*(x[v][:, :, b] - x[v][:, :, a] for v in "uv")).mean(1), 0), g.astype(float)], 1)
    r["shear_balloon"] = np.stack([np.where(g, do, 0), g.astype(float)], 1)
    return r


def ratio(name, s):
    """s (..., 2) sums -> value"""
    q = s[..., 0] / s[..., 1]
    return np.sqrt(q) if name.startswith("eos") else q


def read(base, arm, station, seed=145):
    """per-case sums of both nets -> report with the four lines"""
    u, k = np.unique(station, return_inverse=True); pick = np.random.default_rng(seed).integers(0, len(u), (B, len(u))); rep = {}
    for n in base:
        z = []
        for p in (base[n], arm[n]):
            s = np.stack([np.bincount(k, p[:, i], len(u)) for i in (0, 1)], 1)
            z.append((float(ratio(n, s.sum(0))), ratio(n, s[pick].sum(1))))
        d = z[1][1] - z[0][1]
        rep[n] = dict(base=z[0][0], arm=z[1][0], arm_range=[*map(float, np.percentile(z[1][1], [2.5, 97.5]))], change=[z[1][0] - z[0][0], *map(float, np.percentile(d, [2.5, 97.5]))])
    rep["line1"] = all(.90 <= rep[f"rough {v} {b}"]["arm"] <= 1.10 for v in "uv" for b in ROUGH)
    rep["line2"] = all(rep[f"rough {v} 1-5"]["change"][2] < 0 for v in "uv")
    rep["line3"] = all(rep[f"eos {v} {b}"]["arm"] <= 1.04 for v in "uv" for b in EOS)
    rep["line4"] = rep["shear"]["arm"] >= .97 * rep["shear"]["base"]
    return rep


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--base", required=True); ap.add_argument("--arm", required=True); ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if os.path.exists(a.out):
        raise SystemExit(f"{a.out} exists: never overwritten")
    csv, npz = RB.case_files("b5"); c, t = pd.read_csv(csv), np.load(npz)
    if not (np.array_equal(c.case.to_numpy().astype(str), t["case"].astype(str)) and c.year.between(2019, 2021).all()):
        raise SystemExit("b5 cases: truth order or years are not 2019-21")
    y = {v: t[v].astype(float) for v in "uv"}; p = []
    for n in (a.base, a.arm):
        d = np.load(os.path.join(ROOT, "data", "kit", "rebuild", f"{n}.npz")); assert np.array_equal(d["case"].astype(str), t["case"].astype(str)), n
        p.append(parts({v: d[v].astype(float) for v in "uv"}, y))
    rep = dict(base=a.base, arm=a.arm, cases=len(c), **read(*p, c.station.to_numpy()))
    json.dump(rep, open(a.out, "w"), indent=1)
    for n, r in rep.items():
        print(n, r if not isinstance(r, dict) else {q: np.round(w, 3).tolist() for q, w in r.items()})
    print("wrote", a.out)


if __name__ == "__main__":
    main()
