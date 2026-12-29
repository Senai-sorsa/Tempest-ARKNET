"""V3 depart-turn-nofade (proactive_074 + 075): CPU check of the training target with the real depart_tables of the 2.1 recipe. Donors from half the places, judged at
the other half, then swapped; no locked station. Rule, written first: data/kit/v3/turn/rule_target_check.md.
usage: v3_depart_turn_target_check.py --out O.json [--cases 20000] [--draws 8]"""
import argparse
import json
import os
import sys

import numpy as np
import torch

sys.path[:0] = [".", "scripts/global"]
from tempest.generator.train import _load_one, depart_tables, turn_wind
from tempest.geo.global_store import STORE, points
from tempest.geo.holdout import locked_mask
from tempest.profiles.to_heights import HEIGHTS
from v3_layerstab_read import layers

BANK, FLOW = "data/train/depart_bank_le2018_siteT10_turn.npz", "data/kit/v3/mr45/depart_flow10_le2018_siteT10.npz"
H, NH = np.asarray(HEIGHTS, float), len(HEIGHTS)
MID = .5 * (H[1:] + H[:-1])
K3, LOW = int(np.flatnonzero(H == 300)[0]), np.flatnonzero(H < 1000)
BANDS = {"<1": H < 1000, "1-10": (H >= 1000) & (H < 10000), ">10": H >= 10000}
FULL, NONE = {"u": 1000., "v": 1000.}, {"u": 0., "v": 0.}
ARMS = {"today": (False, FULL), "arm": (True, NONE), "nofade_unturned": (False, NONE)}
NET_RATIO = 1.182                                                             # 2.1's own 10 m >8 ratio, 1000 members


def tie_parts(s, site, ns):
    """Speeds (..., n, levels) -> per-station sums of the exceedance products and counts at pooled 90 % thresholds."""
    s = s.reshape(-1, s.shape[-2], s.shape[-1])
    e = (s > np.quantile(s, .9, axis=(0, 1))).astype(np.float32)
    P, C = np.zeros((ns, len(LOW), len(LOW))), np.zeros((ns, len(LOW)))
    for x in e:
        np.add.at(P, site, x[:, :, None] * x[:, None, :]); np.add.at(C, site, x)
    return P, C


def tie(P, C):                                                                # (..., stations, L, L) already summed
    m = P / np.maximum(C, 1)[..., :, None]
    return m[..., ~np.eye(len(LOW), dtype=bool)].mean(-1)


def period(pr, pts, F, B, years, donors, a):
    year = np.asarray(pr["time"]).astype("datetime64[Y]").astype(int) + 1970
    point, lat = np.asarray(pr["point"]), np.asarray(pts["lat"])
    good = ~locked_mask(lat, np.asarray(pts["lon"]))
    J = np.flatnonzero((year >= years[0]) & (year <= years[1]) & good[point])
    J = np.sort(np.random.default_rng(3).choice(J, min(len(J), 2 * a.cases), replace=False))
    era, obs = pr["era"][J][:, :3].astype(float), pr["obs"][J][:, :3].astype(float)
    k = np.flatnonzero(np.isfinite(era).all((1, 2)) & np.isfinite(obs[:, :, H <= 10000]).all((1, 2)))
    k = np.sort(np.random.default_rng(4).choice(k, min(len(k), a.cases), replace=False))
    J, era, obs = J[k], era[k], obs[k]
    n, pj = len(J), point[J]
    _, site = np.unique(pj, return_inverse=True); ns = site.max() + 1
    doy = (np.asarray(pr["time"])[J].astype("datetime64[M]").astype(int) % 12) * 30.44 + 15
    ang, spd = np.arctan2(era[:, 1, K3], era[:, 0, K3]), np.hypot(era[:, 0, K3], era[:, 1, K3])
    ok = donors(year[F["pair_row"]])
    perm = np.random.default_rng(1).permutation(np.unique(np.r_[point, F["point"]]))
    half = np.isin(np.arange(len(lat)), perm[:len(perm) // 2])
    X = {m: np.zeros((a.draws, n, 3, NH), np.float32) for m in ARMS}
    thin, tmp = 0, a.out + ".half.npz"
    for side in (True, False):
        don, q = np.flatnonzero((half[F["point"]] == side) & ok), np.flatnonzero(half[pj] != side)
        np.savez(tmp, **{x: v[don] for x, v in B.items() if np.ndim(v)})
        for m, (turn, fade) in ARMS.items():
            T = depart_tables(tmp, ["u", "v", "T"], np.ones(4 * NH), lat[pj[q]], doy[q], 4 * NH, {"u": 1.3, "v": 1.3, "T": 1.0}, None, False, fade, True, 16000., None,
                              {"T": [4000., 0., 0.], "u": [1000.] * 3, "v": [1000.] * 3}, row_turn=(ang[q], spd[q]) if turn else None)
            st, ct = T["start"][T["key"]], T["cnt"][T["key"]]
            if turn:
                thin += int((ct < 20).sum())
            for s in range(a.draws):
                r = np.random.default_rng(100 * s + side)
                u, on = r.random(len(q)), (r.random(len(q)) < .7) & (ct > 0)
                d = torch.from_numpy(np.asarray(T["bank"][np.minimum(st + np.minimum((u * ct).astype(int), np.maximum(ct - 1, 0)), len(don) - 1)]).astype(np.float32))
                if turn:
                    d = turn_wind(d, torch.from_numpy(ang[q].astype(np.float32)), torch.ones(4 * NH), NH)
                X[m][s, q] = era[q] + np.cumsum(d[:, :3 * NH].numpy().reshape(-1, 3, NH), 2) * on[:, None, None]
    boot = np.random.default_rng(5).integers(0, ns, (1000, ns))
    so = np.hypot(obs[:, 0], obs[:, 1]); rb = layers(*(obs[:, i] for i in range(3)), H)[0]
    ref = {"tie": tie_parts(so[:, LOW], site, ns)}
    out = {"cases": n, "places": int(ns), "donors": int(ok.sum()), "thin_rows": round(thin / n, 4), "balloon_tie": round(float(tie(*(z.sum(0) for z in ref["tie"]))), 4), "arms": {}}
    bands_ri = {"0-1": MID < 1000, "1-3": (MID >= 1000) & (MID < 3000)}
    out["balloon_lowRi"] = {b: round(float(np.nanmean(rb[:, w])), 4) for b, w in bands_ri.items()}
    P, C, crps = {}, {}, {}
    for m, x in X.items():
        s = np.hypot(x[:, :, 0], x[:, :, 1])
        P[m], C[m] = tie_parts(s[..., LOW], site, ns)
        e = dict(tie=round(float(tie(P[m].sum(0), C[m].sum(0))), 4))
        for name, f, o in (("ten_over8", s[..., 0] > 8, so[:, 0] > 8), ("ten_over10", s[..., 0] > 10, so[:, 0] > 10), ("calm", s[..., 0] < 1.5, so[:, 0] < 1.5),
                           ("w300_over20", s[..., K3] > 20, so[:, K3] > 20)):
            num, den = np.bincount(site, f.mean(0), ns), np.bincount(site, o, ns)
            e[name] = [round(float(z), 3) for z in (num.sum() / den.sum(), *np.percentile(num[boot].sum(1) / den[boot].sum(1), [2.5, 97.5]))]
        e["ten_speed_by_w300"] = {b: round(float(s[:, w, 0].mean() / so[w, 0].mean()), 3) for b, w in
                                  {"<2": spd < 2, "2-5": (spd >= 2) & (spd < 5), "5-10": (spd >= 5) & (spd < 10), ">10": spd >= 10}.items()}
        ri = layers(*(x[:, :, i].astype(float) for i in range(3)), H)[0]
        e["lowRi"] = {b: round(float(np.nanmean(ri[..., w])), 4) for b, w in bands_ri.items()}
        w = BANDS["1-10"]
        e["sd_1-10"] = {v: round(float(np.nanstd(x[:, :, i][..., w] - era[:, i][:, w]) / np.nanstd((obs - era)[:, i][:, w])), 3) for i, v in enumerate("uv")}
        srt, M = np.sort(x[:, :, :2], 0), a.draws
        g = (srt * (2 * np.arange(1, M + 1) - M - 1)[:, None, None, None]).sum(0) / (M * (M - 1))
        c = np.abs(x[:, :, :2] - obs[None, :, :2]).mean(0) - g
        crps[m] = {(v, b): np.nan_to_num(np.nanmean(np.where(w.any(), c[:, i][:, w], np.nan), 1)) for i, v in enumerate("uv") for b, w in BANDS.items()}
        out["arms"][m] = e
    for m in ("arm", "nofade_unturned"):
        dt = tie(P[m][boot].sum(1), C[m][boot].sum(1)) - tie(P["today"][boot].sum(1), C["today"][boot].sum(1))
        e, t = out["arms"][m], out["arms"]["today"]
        e["tie_minus_today"] = [round(float(z), 4) for z in (e["tie"] - t["tie"], *np.percentile(dt, [2.5, 97.5]))]
        for (v, b), c in crps[m].items():
            A, R = np.bincount(site, c, ns), np.bincount(site, crps["today"][v, b], ns)
            e[f"crps_{v}_{b}_pct"] = [round(100 * float(z), 2) for z in (A.sum() / R.sum() - 1, *np.percentile(A[boot].sum(1) / R[boot].sum(1) - 1, [2.5, 97.5]))]
    e, t = out["arms"]["arm"], out["arms"]["today"]
    out["net_ten_over8_estimate"] = round(NET_RATIO * e["ten_over8"][0] / t["ten_over8"][0], 3)
    out["lines"] = {"1_tie": e["tie_minus_today"][0] <= -.024 and e["tie_minus_today"][2] < 0, "2_ten_over8": out["net_ten_over8_estimate"] <= 1.35,
                    "3_crps": all(e[f"crps_{v}_<1_pct"][2] < 0 and max(e[f"crps_{v}_1-10_pct"][0], e[f"crps_{v}_>10_pct"][0]) <= .5 for v in "uv"),
                    "4_lowRi": not all(e["lowRi"][b] > out["balloon_lowRi"][b] and e["lowRi"][b] > 1.05 * t["lowRi"][b] for b in bands_ri), "5_thin": out["thin_rows"] <= .05}
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", required=True); ap.add_argument("--cases", type=int, default=20000); ap.add_argument("--draws", type=int, default=8)
    a = ap.parse_args()
    if os.path.exists(a.out):
        raise SystemExit(f"{a.out} exists; give a new name")
    pr, pts, F = _load_one("data/train/balloon_pairs.npz"), points(STORE), np.load(FLOW)
    F = {k: F[k] for k in ("pair_row", "point")}
    with np.load(BANK) as d:
        B = {k: d[k] for k in d.files}
    res = {"A_2019-21": period(pr, pts, F, B, (2019, 2021), lambda y: y <= 2018, a), "B_2001-09": period(pr, pts, F, B, (2001, 2009), lambda y: (y < 2000) | (y > 2010), a)}
    res["verdict"] = "PASS" if all(v for p in res.values() for v in p["lines"].values()) else "FAIL"
    json.dump(res, open(a.out, "w"), indent=1); print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
