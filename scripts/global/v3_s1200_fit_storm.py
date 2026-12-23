"""V3 s1.200: fit the storm sizes of the launch-day update (tempest/output/launch_day.py) on the TOOL's members.

As o2_storm_memory.py (docs/ideas/upper_levels_2026-12-22/scripts_flight), but "normal" and the fresh part come from the
global climate generator's members (api GLOBAL_BUNDLE) and not from the station's own balloons: per pattern group g
(wind 1-3, 4-10, 11+; T 1-3, 4+), size^2 = exp(a + b . log sizes of the earlier balloon's departure), a gamma regression
per belt and lag (12, 24 h). Pairs: unlocked IGRA stations, both balloons 2000-2021 (fit years only), PER a station and lag.
Writes <bank>/storm_coef.npz (co_12, co_24: (belts, 5, 6)); never overwrites (new name -> error).
usage: v3_s1200_fit_storm.py [--bank data/kit/v3/s1200] [--per 8] [--n 100] [--smoke]
"""
import argparse
import glob
import json
import os
import sys
import time

sys.path[:0] = [".", "scripts/global"]
import numpy as np
import pandas as pd

from tempest_arknet import api
from tempest.geo.holdout import locked_mask
from tempest.output import launch_day as ld

H = np.asarray(api._core.HEIGHTS, float)
V = ("u", "v", "T")


def stations():
    """-> list of (name, lat, lon, elev, dict) for unlocked IGRA stations with 200+ balloons."""
    out = []
    for f in sorted(glob.glob("data/igra_heights/*.npz")):
        d = dict(np.load(f))
        if len(d.get("time", [])) < 200:
            continue
        la, lo = float(np.ravel(d["lat"])[0]), float(np.ravel(d["lon"])[0])
        if locked_mask(np.array([la]), np.array([lo])).any():
            continue
        out.append((os.path.basename(f)[:-4], la, lo, float(np.ravel(d["elev"])[0]), d))
    return out


def profile(d, i):
    """balloon i of a station -> (dict for launch_day / api kw balloon=, (3, 44) on H with NaN)."""
    x = {}
    for v in V:
        z = d[v][i].astype(float)
        z = np.where(z <= -9000, np.nan, z / 10.0)
        x[v] = z
    if np.nanmean(x["T"]) < 100:
        x["T"] = x["T"] + 273.15
    t = pd.Timestamp(d["time"][i].astype("M8[h]"))
    s = dict(heights_m=np.asarray(d["heights"], float), u=x["u"], v=x["v"], T=x["T"], time_utc=t,
             lat=float(np.ravel(d["lat"])[0]), lon=float(np.ravel(d["lon"])[0]))
    return s


def full_on_H(d, i):
    """(3, 44) at the nearest stored heights, or None if a level is missing (truth must be complete)."""
    ih = [int(np.argmin(abs(d["heights"] - h))) for h in H]
    x = np.stack([d[v][i][ih] for v in V]).astype(float)
    if not (x > -9000).all():
        return None
    x = x / 10.0
    if x[2].mean() < 100:
        x[2] += 273.15
    return x


def pairs(d, lag, years, per, rng):
    """-> list of (i, j) balloon indices j = i + lag hours, both in `years` (inclusive), first with 30+ levels, second complete."""
    tm = d["time"].astype("M8[h]").astype(int)
    y = tm.astype("M8[h]").astype("M8[Y]").astype(int) + 1970
    pos = {q: k for k, q in enumerate(tm)}
    ok = (y >= years[0]) & (y <= years[1])
    cand = [k for k in np.flatnonzero(ok) if tm[k] + lag in pos and ok[pos[tm[k] + lag]]]
    out = []
    for k in rng.permutation(np.array(cand, int)):
        j = pos[tm[k] + lag]
        if full_on_H(d, j) is None or np.isfinite(ld.balloon_levels(profile(d, k), H)).sum() < 90:
            continue
        out.append((int(k), int(j)))
        if len(out) >= per:
            break
    return out


def members(ga, la, lo, el, t, n, seed):
    x = np.asarray(ga.sample(la, lo, pd.Timestamp(t).tz_localize(None) if pd.Timestamp(t).tzinfo else pd.Timestamp(t), n, seed,
                             elevation=el)[0], float)
    return x[:, :3 * api._core.NH].reshape(n, 3, api._core.NH)


SIZE_CAP = 100.0   # squared size in member-spread units (10 sigma)


def gamma_fit(X, Y):
    """log-link gamma regression with ridge 10 on the effects. v2 (s1.200 t23_v2): rows with a non-finite feature or size are
    dropped and sizes are capped at SIZE_CAP (one bad row made the 24 h belt-0 T 1-3 fit all NaN in v1), and a step that raises the penalised loss is halved."""
    k = np.isfinite(Y) & np.isfinite(X).all(1)
    X, Y = X[k], Y[k]
    big = int((Y > SIZE_CAP).sum())
    Y = np.minimum(Y, SIZE_CAP)
    A_ = np.c_[np.ones(len(X)), X]; c = np.zeros(A_.shape[1]); c[0] = np.log(Y.mean())
    P = 10 * np.diag([0] + [1] * X.shape[1])

    def loss(c):
        e = A_ @ c
        return float(np.sum(Y * np.exp(-e) + e) + 0.5 * c @ P @ c)
    L = loss(c)
    for _ in range(30):
        m = np.exp(A_ @ c)
        d = np.linalg.solve(A_.T @ A_ + P, A_.T @ (Y / m - 1) - P @ c)
        for _h in range(20):
            Ln = loss(c + d)
            if np.isfinite(Ln) and Ln <= L + 1e-12:
                break
            d = d / 2
        else:
            break
        c, L = c + d, Ln
    return c, (int((~k).sum()), big)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bank", default="data/kit/v3/s1200")
    ap.add_argument("--per", type=int, default=8)
    ap.add_argument("--n", type=int, default=100)
    ap.add_argument("--out", default=None, help="default <bank>/storm_coef.npz")
    ap.add_argument("--smoke", action="store_true")
    a = ap.parse_args()
    out = a.out or os.path.join(a.bank, "storm_coef.npz")
    if os.path.exists(out):
        raise SystemExit(f"{out} exists: not overwritten (give --out)")
    M = dict(np.load(os.path.join(a.bank, "m1_memory.npz")))
    L = dict(np.load(os.path.join(a.bank, "m3_law.npz")))
    MM = dict(np.load(os.path.join(a.bank, "m5_matrix.npz")))
    Mx = dict(E=M["E"].astype(float), wt=M["wt"].astype(float), sd=M["sd"].astype(float), belts=M["belts"].astype(float),
              tau=L["tau"].astype(float), p=L["p"].astype(float), K=int(MM["K"]), MM=MM)
    ga = api._global_runtime(api.GLOBAL_BUNDLE)
    st = stations()
    if a.smoke:
        st = [q for k in range(len(Mx["E"])) for q in [r for r in st if ld.belt(Mx, r[1]) == k][:4]]
    rng = np.random.default_rng(1200)
    FX = {(l, b): [] for l in ld.LAGS for b in range(len(Mx["E"]))}
    FY = {k: [] for k in FX}
    t0 = time.time()
    for si, (s, la, lo, el, d) in enumerate(st):
        b = ld.belt(Mx, la)
        for l in ld.LAGS:
            for i, j in pairs(d, l, (2000, 2021), a.per, rng):
                bal = profile(d, i)
                y = ld.balloon_levels(bal, H)
                tj = pd.Timestamp(d["time"][j].astype("M8[h]"))
                x1 = members(ga, la, lo, el, tj, a.n, 17 + si)
                m0 = members(ga, la, lo, el, bal["time_utc"], a.n, 17 + si + 1200).mean(0)
                m1, mu, fr, q, p = ld.pieces(x1, m0, y, l, b, Mx)
                fz = ld.storm_feature(p, q)
                vf = (fr ** 2).mean(0)
                truth = full_on_H(d, j)
                FX[l, b].append(fz)
                FY[l, b].append(ld._size(ld._amps(truth[None] - m1, b, Mx)[0] - mu[0], vf))
        if si % 50 == 0:
            print(f"  {si + 1}/{len(st)} stations {time.time() - t0:.0f}s pairs " + " ".join(f"{k}:{len(v)}" for k, v in FX.items()), flush=True)
    co, rep = {}, {}
    for l in ld.LAGS:
        rows = []
        for b in range(len(Mx["E"])):
            X, Y = np.array(FX[l, b]), np.array(FY[l, b])
            if len(X) < (3 if a.smoke else 30):
                raise SystemExit(f"lag {l} belt {b}: only {len(X)} pairs")
            fits = [gamma_fit(X, Y[:, g]) for g in range(5)]
            rows.append(np.stack([f[0] for f in fits]))
            if not np.isfinite(rows[-1]).all():
                raise SystemExit(f"lag {l} belt {b}: non-finite storm coefficients after the v2 fit")
            rep[f"{l}h belt {Mx['belts'][b]:g}"] = dict(pairs=len(X), mean_size2=np.exp(rows[-1][:, 0]).round(3).tolist(),
                                                        effect=rows[-1][:, 1:].round(3).tolist(), dropped_capped=[f[1] for f in fits])
        co[f"co_{l}"] = np.stack(rows)
    tmp = out + ".tmp.npz"
    np.savez(tmp, **co, fit_years=np.array([2000, 2021]), per=a.per, n=a.n)
    os.replace(tmp, out)
    print("s1.200 storm fit:", json.dumps(rep), f"{time.time() - t0:.0f}s ->", out, flush=True)


if __name__ == "__main__":
    main()
