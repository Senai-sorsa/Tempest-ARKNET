"""V3 s1.200 v3 (near-ground variant): fit per belt, lag, variable and layer (0-1, 1-5 km) on 2000-2021 pairs
  ca = carry factor on the balloon's carried departure: least squares of (truth - members' mean) on the carry, clipped 0-1;
  fs = size factor on the storm arm's fresh part: sqrt(mean residual^2 after ca / mean fresh^2), clipped .3-2.
Above 5 km both stay 1 (tempest/output/launch_day.py carry_factors). Same pairs and members as v3_s1200_fit_storm.py.
Writes <bank>/carry_coef.npz (ca_12, fs_12, ca_24, fs_24: (belts, 3, 2)); never overwrites.
usage: v3_s1200_fit_carry.py [--bank data/kit/v3/s1200] [--per 4] [--n 100] [--out FILE] [--smoke]
"""
import argparse
import json
import os
import sys
import time

sys.path[:0] = [".", "scripts/global"]
import numpy as np
import pandas as pd

from tempest_arknet import api
from tempest.output import launch_day as ld
import v3_s1200_fit_storm as FS

H = FS.H
LAY = np.digitize(H, ld.CARRY_EDGES_M, right=True)


def sums(c, d, f):
    """c (3, 44) carry, d (3, 44) truth - mean, f (n, 3, 44) fresh -> (4, 3, 2) sums of cd, cc, dd, mean ff per layer."""
    out = np.zeros((4, 3, 2))
    ff = (f ** 2).mean(0)
    for L in range(2):
        k = LAY == L
        out[:, :, L] = [(c * d)[:, k].sum(1), (c * c)[:, k].sum(1), (d * d)[:, k].sum(1), ff[:, k].sum(1)]
    return out


def factors(S):
    """(4, 3, 2) sums -> ca, fs (3, 2)."""
    cd, cc, dd, ff = S
    ca = np.clip(cd / np.maximum(cc, 1e-12), 0.0, 1.0)
    r2 = dd - 2 * ca * cd + ca ** 2 * cc
    fs = np.clip(np.sqrt(np.maximum(r2, 0) / np.maximum(ff, 1e-12)), 0.3, 2.0)
    return ca, fs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bank", default="data/kit/v3/s1200")
    ap.add_argument("--per", type=int, default=4)
    ap.add_argument("--n", type=int, default=100)
    ap.add_argument("--out", default=None, help="default <bank>/carry_coef.npz")
    ap.add_argument("--smoke", action="store_true")
    a = ap.parse_args()
    out = a.out or os.path.join(a.bank, "carry_coef.npz")
    if os.path.exists(out):
        raise SystemExit(f"{out} exists: not overwritten (give --out)")
    M = ld.load(a.bank)
    ga = api._global_runtime(api.GLOBAL_BUNDLE)
    st = FS.stations()
    if a.smoke:
        st = [q for k in range(len(M["E"])) for q in [r for r in st if ld.belt(M, r[1]) == k][:3]]
    rng = np.random.default_rng(1203)
    S = {(l, b): np.zeros((4, 3, 2)) for l in ld.LAGS for b in range(len(M["E"]))}
    N = {k: 0 for k in S}
    t0 = time.time()
    for si, (s, la, lo, el, d) in enumerate(st):
        b = ld.belt(M, la)
        for l in ld.LAGS:
            for i, j in FS.pairs(d, l, (2000, 2021), a.per, rng):
                bal = FS.profile(d, i)
                y = ld.balloon_levels(bal, H)
                tj = pd.Timestamp(d["time"][j].astype("M8[h]"))
                x1 = FS.members(ga, la, lo, el, tj, a.n, 23 + si)
                m0 = FS.members(ga, la, lo, el, bal["time_utc"], a.n, 23 + si + 1200).mean(0)
                m1, mu, fr, q, p = ld.pieces(x1, m0, y, l, b, M)
                c = ld._back(mu, b, M)[0]
                co = M["storm"][l][b]
                sc = np.exp(0.5 * (co[:, 0] + co[:, 1:] @ ld.storm_feature(p, q)))
                f = ld._back(fr * sc[ld.GR], b, M)
                z = sums(c, FS.full_on_H(d, j) - m1, f)
                if np.isfinite(z).all():
                    S[l, b] += z
                    N[l, b] += 1
        if si % 50 == 0:
            print(f"  {si + 1}/{len(st)} stations {time.time() - t0:.0f}s pairs " + " ".join(f"{k}:{v}" for k, v in N.items()), flush=True)
    res, rep = {}, {}
    for l in ld.LAGS:
        ca, fs = [], []
        for b in range(len(M["E"])):
            if N[l, b] < (3 if a.smoke else 30):
                raise SystemExit(f"lag {l} belt {b}: only {N[l, b]} pairs")
            x, y = factors(S[l, b])
            ca.append(x); fs.append(y)
            rep[f"{l}h belt {M['belts'][b]:g}"] = dict(pairs=N[l, b], carry=x.round(3).tolist(), fresh=y.round(3).tolist())
        res[f"ca_{l}"], res[f"fs_{l}"] = np.stack(ca), np.stack(fs)
    tmp = out + ".tmp.npz"
    np.savez(tmp, **res, fit_years=np.array([2000, 2021]), per=a.per, n=a.n)
    os.replace(tmp, out)
    print("s1.200 v3 carry fit (rows u, v, T; columns 0-1, 1-5 km):", json.dumps(rep), f"{time.time() - t0:.0f}s ->", out, flush=True)


if __name__ == "__main__":
    main()
