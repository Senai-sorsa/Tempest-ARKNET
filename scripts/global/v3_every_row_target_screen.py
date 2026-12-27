"""iss.56, idea depart-every-row: CPU target screen. 30 % of the training rows get no departure and stay plain ERA5, which is about half as rough as a balloon;
the net learns that mixture, so members of one launch differ too much in roughness. Here every row gets a departure, with factors lowered by sqrt(.7) to hold the spread.
Same bank, flights and measures as v3_pick_target_screen.py, plus the spread of log wind-step roughness and the 12-18 km band. Rule: data/kit/v3/mr49/rule_every_row_screen.md.
usage: v3_every_row_target_screen.py --out O.json [--cases 4000] [--draws 8] [--k 8] [--form 2]"""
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

H, NH = np.asarray(HEIGHTS, float), len(HEIGHTS)
MID, DZ = .5 * (H[1:] + H[:-1]), np.diff(H)
BANDS = {".1-1": (100, 1000), "1-3": (1000, 3000), "3-6": (3000, 6000), "6-12": (6000, 12000), "12-18": (12000, 18001)}
ROUGH = {"0-2": (0, 2000), "2-10": (2000, 10000), "10-18": (10000, 18000)}
R112 = (MID >= 1000) & (MID < 12000)
G = .7 ** .5
ARMS = {"now": (1.3, 1.4, 0, .7, 1.), "every_row": (1.3 * G, 1.4 * G, 0, 1., 1.), "pick_wide": (1.5, 1.6, 1, .7, 1.), "pick_every_row": (1.5 * G, 1.6 * G, 1, 1., 1.)}   # form 1: factors lowered
FORM2 = {"now": ARMS["now"], "every_row": (1.3, 1.4, 0, 1., G), "pick_wide": ARMS["pick_wide"], "pick_every_row": (1.5, 1.6, 1, 1., G)}                                 # form 2: depart_scale = sqrt(.7)


def rough(x):                                    # log rms wind change per level step; (..., 3 variables, heights) -> (..., bands)
    d = (np.diff(x[..., :2, :].astype(float), axis=-1) ** 2).sum(-2)
    return np.stack([.5 * np.log(d[..., (MID >= lo) & (MID < hi)].mean(-1) + 1e-6) for lo, hi in ROUGH.values()], -1)


def nlow(x):
    return layers(x[..., 0, :], x[..., 1, :], x[..., 2, :], H)[0][..., R112].sum(-1)


def main():
    p = argparse.ArgumentParser(); p.add_argument("--out", required=True); p.add_argument("--cases", type=int, default=5000)
    p.add_argument("--draws", type=int, default=8); p.add_argument("--k", type=int, default=8); p.add_argument("--form", type=int, choices=(1, 2), default=1); a = p.parse_args()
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
    lev = H >= 100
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
    out = {"cases": n, "form": a.form, "sites": int(site.max() + 1), "balloons": ob, "arms": {}}
    ro = rough(np.nan_to_num(obs)); ob.update({f"rough_sd_{b}": float(ro[:, i].std()) for i, b in enumerate(ROUGH)}, **{f"rough_med_{b}": float(np.exp(np.median(ro[:, i]))) for i, b in enumerate(ROUGH)})
    rg = np.random.default_rng(5); keep = {}
    boot = rg.integers(0, site.max() + 1, (1000, site.max() + 1)); cn = np.bincount(site)
    for name, (fw, ft, pick, prob, scale) in (ARMS if a.form == 1 else FORM2).items():
        T = depart_tables(bank, ["u", "v", "T"], np.ones(4 * NH), lat[point[J]], doy, 4 * NH, {"u": fw, "v": fw, "T": ft}, None, False, {"u": 1000., "v": 1000.}, True, 16000., None,
                          {"T": [4000., 0., 0.], "u": [1000.] * 3, "v": [1000.] * 3})
        bl, bm = F["lat"], F["month"]
        order = np.argsort(depart_key(bl, (bm - 1) * 30.44 + 15), kind="stable")
        nd = dn[order]; st, ct = T["start"][T["key"]], T["cnt"][T["key"]]; assert (ct > 0).all()
        x = np.empty((a.draws, n, 3, NH), np.float32)
        for s in range(a.draws):
            r = np.random.default_rng(50 + s); u = r.random((n, a.k)); on = r.random(n) < prob; tie = r.random((n, a.k)) * .5
            j = st[:, None] + np.minimum((u * ct[:, None]).astype(int), ct[:, None] - 1)
            if not pick:
                j = j[:, :1]
            d = np.cumsum(np.asarray(T["bank"][j.ravel()])[:, :3 * NH].astype(float).reshape(n, -1, 3, NH), -1)
            y = era[:, None] + scale * d
            if pick:
                b = np.argmin(abs(nlow(y) - nd[j]) + tie, 1)
                y = y[np.arange(n), b][:, None]
            x[s] = np.where(on[:, None, None], y[:, 0], era)
        res = {}
        sh = np.stack(layers(*(x[:, :, i].astype(float) for i in range(3)), H), 2)                    # draws, cases, measure, layers
        srt = np.sort(x, 0)
        rx = rough(x)
        for i, b in enumerate(ROUGH):
            res[f"rough_sd_{b}"], res[f"rough_within_{b}"] = float(rx[..., i].std()), float(np.sqrt(rx[..., i].var(0).mean()))
            res[f"rough_med_{b}"] = float(np.exp(np.median(rx[..., i])))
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
        ref = "pick_wide" if pick else "now"; res["ref"] = ref
        for v in "uvT":
            for b in BANDS:
                c, r0 = keep[name, v, b], keep[ref, v, b]
                A, B = np.bincount(site, c)[boot].sum(1), np.bincount(site, r0)[boot].sum(1)
                res[f"crps_{v}_{b}_pct"] = [round(100 * float(z), 2) for z in (c.sum() / r0.sum() - 1, *np.percentile(A / B - 1, [2.5, 97.5]))]
        out["arms"][name] = {kk: (round(v, 3) if isinstance(v, float) else v) for kk, v in res.items()}
        print(name, json.dumps(out["arms"][name]), flush=True)
    print("balloons", {kk: round(v, 1) for kk, v in ob.items()})
    json.dump(out, open(a.out, "w"), indent=1)


if __name__ == "__main__":
    main()
