"""iss.12 / iss.16, idea depart-pick-own-stability: CPU target screen on the real departure bank, with the control the toy lacked.
Of K departures drawn from the row's zone x month cell, keep the one whose sum with the row has as many low-Ri layers at 1-12 km as the donor balloon itself had.
A pick also favours small departures, so it is read beside plain draws with weaker factors: it is worth a GPU run only if it beats those at the same spread.
Donors <= 2018 (siteT10 bank), judged on balloon flights 2019-21, no locked station. Departure on 70 % of rows, as in training.
usage: v3_pick_target_screen.py --out O.json [--cases 5000] [--draws 8] [--k 8] [--pick-bank B.npz] [--arms now,pick_wide]"""
import argparse
import json
import os
import sys

import numpy as np

sys.path[:0] = [".", "scripts/global"]
from tempest.generator.train import _load_one, depart_key, depart_tables
from tempest.geo.global_store import STORE, points
from tempest.geo.holdout import locked_mask
from tempest.profiles.to_heights import HEIGHTS
from v3_layerstab_read import layers

H, NH, PROB = np.asarray(HEIGHTS, float), len(HEIGHTS), .7
MID, DZ = .5 * (H[1:] + H[:-1]), np.diff(H)
BANDS = {"1-3": (1000, 3000), "3-6": (3000, 6000), "6-12": (6000, 12000)}
R112 = (MID >= 1000) & (MID < 12000)
ARMS = {"now": (1.3, 1.4, 0), "pick": (1.3, 1.4, 1), "factors_half": (1.15, 1.2, 0), "factors_off": (1., 1., 0), "T_factor_off": (1.3, 1., 0),
        "pick_factors_off": (1., 1., 1), "pick_wide": (1.5, 1.6, 1)}


def nlow(x):
    return layers(x[..., 0, :], x[..., 1, :], x[..., 2, :], H)[0][..., R112].sum(-1)


def main():
    p = argparse.ArgumentParser(); p.add_argument("--out", required=True); p.add_argument("--cases", type=int, default=5000)
    p.add_argument("--draws", type=int, default=8); p.add_argument("--k", type=int, default=8)
    p.add_argument("--pick-bank", default="", help="another bank in the same row order for the pick arms (re-centred T); the other arms keep the plain bank")
    p.add_argument("--arms", default="", help="comma list, `now` first; empty = all"); a = p.parse_args()
    if os.path.exists(a.out):
        raise SystemExit(f"{a.out} exists; give a new name")
    pr, pts = _load_one("data/train/balloon_pairs.npz"), points(STORE)
    bank = "data/train/depart_bank_le2018_siteT10.npz"
    F = np.load("data/kit/v3/mr45/depart_flow10_le2018_siteT10.npz")
    year = np.asarray(pr["time"]).astype("datetime64[Y]").astype(int) + 1970
    point, lat = np.asarray(pr["point"]), np.asarray(pts["lat"])
    ok = ~locked_mask(lat, np.asarray(pts["lon"]))
    J = np.flatnonzero((year >= 2019) & (year <= 2021) & ok[point])
    J = np.sort(np.random.default_rng(3).choice(J, 2 * a.cases, replace=False))
    era, obs = pr["era"][J][:, :3].astype(float), pr["obs"][J][:, :3].astype(float)
    lev = (H >= 500) & (H <= 12000)
    k = np.flatnonzero(np.isfinite(era).all((1, 2)) & np.isfinite(obs[:, :, lev]).all((1, 2)))[:a.cases]
    J, era, obs = J[k], era[k], obs[k]
    n, site = len(J), np.unique(point[J], return_inverse=True)[1]
    zone = np.digitize(abs(lat[point[J]]), [30, 60])
    doy = (np.asarray(pr["time"])[J].astype("datetime64[M]").astype(int) % 12) * 30.44 + 15
    dn = np.concatenate([np.nansum(layers(*(pr["obs"][r][:, i].astype(float) for i in range(3)), H)[0][:, R112], 1)    # the donor balloon's own count
                         for r in np.array_split(F["pair_row"], 20)])
    oi = np.stack(layers(*(obs[:, i] for i in range(3)), H), 1)
    sd_o = {b: [float(np.std((obs - era)[:, i][:, (H >= lo) & (H < hi)])) for i in range(3)] for b, (lo, hi) in BANDS.items()}
    ob = {f"{m}_{b}": 1000 * float(oi[:, i][:, (MID >= lo) & (MID < hi)].mean()) for i, m in enumerate(("lowRi", "steep")) for b, (lo, hi) in BANDS.items()}
    out = {"cases": n, "sites": int(site.max() + 1), "balloons": ob, "arms": {}}
    rg = np.random.default_rng(5); keep = {}
    boot = rg.integers(0, site.max() + 1, (1000, site.max() + 1)); cn = np.bincount(site)
    if a.pick_bank:
        with np.load(a.pick_bank) as b1:
            if not (np.array_equal(b1["lat"], F["lat"]) and np.array_equal(b1["month"], F["month"])):
                raise SystemExit("--pick-bank is not in the row order of the plain bank")
    for name, (fw, ft, pick) in ((k_, ARMS[k_]) for k_ in (a.arms.split(",") if a.arms else ARMS)):
        T = depart_tables(a.pick_bank if a.pick_bank and pick else bank, ["u", "v", "T"], np.ones(4 * NH), lat[point[J]], doy, 4 * NH, {"u": fw, "v": fw, "T": ft}, None, False, {"u": 1000., "v": 1000.}, True, 16000., None,
                          {"T": [4000., 0., 0.], "u": [1000.] * 3, "v": [1000.] * 3})
        bl, bm = F["lat"], F["month"]
        order = np.argsort(depart_key(bl, (bm - 1) * 30.44 + 15), kind="stable")
        nd = dn[order]; st, ct = T["start"][T["key"]], T["cnt"][T["key"]]; assert (ct > 0).all()
        x = np.empty((a.draws, n, 3, NH), np.float32)
        for s in range(a.draws):
            r = np.random.default_rng(50 + s); u = r.random((n, a.k)); on = r.random(n) < PROB; tie = r.random((n, a.k)) * .5
            j = st[:, None] + np.minimum((u * ct[:, None]).astype(int), ct[:, None] - 1)
            if not pick:
                j = j[:, :1]
            d = np.cumsum(np.asarray(T["bank"][j.ravel()])[:, :3 * NH].astype(float).reshape(n, -1, 3, NH), -1)
            y = era[:, None] + d
            if pick:
                b = np.argmin(abs(nlow(y) - nd[j]) + tie, 1)
                y = y[np.arange(n), b][:, None]
            x[s] = np.where(on[:, None, None], y[:, 0], era)
        res = {}
        sh = np.stack(layers(*(x[:, :, i].astype(float) for i in range(3)), H), 2)                    # draws, cases, measure, layers
        srt = np.sort(x, 0)
        for b, (lo, hi) in BANDS.items():
            q, w = (MID >= lo) & (MID < hi), (H >= lo) & (H < hi)
            for i, m in enumerate(("lowRi", "steep")):
                res[f"{m}_{b}"] = 1000 * float(sh[:, :, i][..., q].mean())
            for i, v in enumerate("uvT"):
                dep = x[:, :, i][..., w] - era[None, :, i][..., w]
                res[f"sd_{v}_{b}"] = float(dep.std() / sd_o[b][i])
                e = abs(x[:, :, i][..., w] - obs[None, :, i][..., w]).mean(0)
                s_ = srt[:, :, i][..., w]; m_ = a.draws
                gini = (s_ * (2 * np.arange(1, m_ + 1) - m_ - 1)[:, None, None]).sum(0) / (m_ * (m_ - 1))
                keep[name, v, b] = (e - gini).mean(1)
            for i, v in enumerate("uv"):
                gd = np.diff(x[:, :, i].astype(float), axis=-1)[..., q] / DZ[q]; go = np.diff(obs[:, i], axis=-1)[:, q] / DZ[q]
                res[f"shear_{v}_{b}"] = float(np.sqrt((gd ** 2).mean() / (go ** 2).mean()))
        res["inversion_10m_1km"] = float((x[:, :, 2, int(np.argmin(abs(H - 1000)))] > x[:, :, 2, 0]).mean())
        q = (MID >= 3000) & (MID < 6000)
        res["lowRi_3-6_by_belt"] = [1000 * float(sh[:, zone == z, 0][..., q].mean()) for z in range(3)]
        for v in "uvT":
            for b in BANDS:
                c, r0 = keep[name, v, b], keep["now", v, b]
                A, B = np.bincount(site, c)[boot].sum(1), np.bincount(site, r0)[boot].sum(1)
                res[f"crps_{v}_{b}_pct"] = [round(100 * float(z), 2) for z in (c.sum() / r0.sum() - 1, *np.percentile(A / B - 1, [2.5, 97.5]))]
        out["arms"][name] = {kk: (round(v, 3) if isinstance(v, float) else v) for kk, v in res.items()}
        print(name, json.dumps(out["arms"][name]), flush=True)
    print("balloons", {kk: round(v, 1) for kk, v in ob.items()})
    json.dump(out, open(a.out, "w"), indent=1)


if __name__ == "__main__":
    main()
