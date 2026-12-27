"""iss.51: how far nets go above each station's strong-wind limit (q90 of balloon speed 2019-21, per level) at 12-15 and 15-18 km, on all pair stations.
Per belt and layer: mean excess max(speed - q90, 0) of each net minus the balloons' on the same launches (complete to 18 km, stations with 60 or more);
threshold-weighted CRPS at 12-18 km of each net against the first one (every launch, level by level where the balloon arrived). Raw nets, no blend.
Wind step: mean size of the vector wind change between levels, net over balloons, complete launches (a tail cured by smoother profiles shows here).
Ranges: station bootstrap. Rows 2019-21, no locked station. CPU, read only.
usage: python scripts/global/v3_windtail_read.py --nets REF.pt ARM.pt [..] [--rows 6000] --out OUT.json"""
import argparse
import json
from pathlib import Path

import numpy as np
import torch

from tempest.generator.sample import Sampler
from tempest.generator.train import HEIGHTS, _load_one, load_npz
from tempest.geo.holdout import locked_mask

PAIRS = "data/train/balloon_pairs.npz"
COND = "data/train/rebuild_balloon_ft_uvrhT1kdb_ee_tfs_tfd25_ple16_ix_tle2018.npz"   # condition rows of the same launches
NH, H = len(HEIGHTS), np.asarray(HEIGHTS, float)
HI = H >= 12000
LAYERS = {"12-15": H[HI] < 15000, "15-18": H[HI] >= 15000}
STEPS = {"11-13.5": (H[1:] >= 11000) & (H[1:] <= 13500), "13.5-18": H[1:] > 13500}
BELTS = {"<30": (0, 30), "30-60": (30, 60), ">60": (60, 91)}


def excess(speed, q):
    """speed (case, member, level), q (case, level) -> mean of max(speed - q, 0) over members, per case and level"""
    return np.maximum(speed - q[:, None], 0).mean(1)


def wind_step(w):
    """w (.., 2, level) u and v -> size of the vector change between neighbouring levels (.., level - 1)"""
    return np.hypot(*np.moveaxis(np.diff(w, axis=-1), -2, 0))


def tw_crps(x, y, q):
    """Fair threshold-weighted CRPS (values below q count as q): x (case, member), y, q (case,)"""
    z = np.sort(np.maximum(x, q[:, None]), 1)
    m = z.shape[1]
    c = 2 * np.arange(1, m + 1) - m - 1
    return np.abs(z - np.maximum(y, q)[:, None]).mean(1) - (c * z).sum(1) / (m * (m - 1))


def ratio_boot(num, den, block, n=400):
    """100 * sum(num) / sum(den) with a 95 % range over blocks"""
    _, i = np.unique(block, return_inverse=True)
    a, b = np.bincount(i, num), np.bincount(i, den)
    r = [100 * a[k].sum() / b[k].sum() for k in (np.random.default_rng(s).integers(0, len(a), len(a)) for s in range(n))]
    return [round(float(v), 4) for v in (100 * a.sum() / b.sum(), *np.quantile(r, [.025, .975]))]


def load(rows):
    p, f = _load_one(PAIRS), load_npz(COND)
    names = [str(x) for x in f["cond_names"]]
    t, pt = np.asarray(p["time"]), np.asarray(p["point"])
    key = lambda a, b: a.astype(np.int64) * 10_000_000 + b
    kf = key(np.asarray(f["row_point"]), np.asarray(f["row_time"]).astype("M8[h]").astype(np.int64))
    kp = key(pt, t.astype("M8[h]").astype(np.int64))
    o = np.argsort(kf)
    fr = o[np.searchsorted(kf[o], kp).clip(0, len(o) - 1)]
    y = t.astype("M8[Y]").astype(int) + 1970
    new = np.flatnonzero((kf[fr] == kp) & (y >= 2019) & (y <= 2021))
    lat, lon = (np.asarray(f["cond"][:, names.index(k)])[fr[new]] for k in ("lat", "lon"))
    k = ~locked_mask(lat, lon)
    new, lat = new[k], np.abs(lat[k])
    uv = np.asarray(p["obs"][new][:, :2]).astype(np.float32)
    so = np.hypot(*np.moveaxis(uv[..., HI].astype(float), 1, 0))
    st = pt[new]
    full = np.isfinite(so).all(1)
    q_full, q_any = np.full(so.shape, np.nan), np.full(so.shape, np.nan)
    for s in np.unique(st):
        r = np.flatnonzero(st == s)
        if full[r].sum() >= 60:
            q_full[r] = np.quantile(so[r[full[r]]], .9, 0)
        c = np.isfinite(so[r]).sum(0) >= 20
        if c.all():
            q_any[r] = np.nanquantile(so[r], .9, 0)
    rng, sets = np.random.default_rng(3), {}
    for b, (lo, hi) in BELTS.items():
        z = (lat >= lo) & (lat < hi)
        for n, ok, q in (("complete", full & np.isfinite(q_full).all(1), q_full), ("arrived", np.isfinite(q_any).all(1), q_any)):
            j = np.flatnonzero(z & ok)
            j = np.sort(rng.choice(j, min(rows, len(j)), False))
            sets[b, n] = dict(cond=np.asarray(f["cond"][fr[new[j]]]), obs=so[j], uv=uv[j], q=q[j], st=st[j])
    return sets, names


def draw(sampler, cols, cond, members=8, seed=7):
    torch.manual_seed(seed)
    x = cond[:, cols]
    o = np.concatenate([sampler(np.repeat(x[i:i + 250], members, 0))[:, :2 * NH] for i in range(0, len(x), 250)])
    return o.reshape(len(x), members, 2, NH).astype(float).cumsum(-1)


def speed(w):
    return np.hypot(w[..., 0, :], w[..., 1, :])[..., HI]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--nets", nargs="+", required=True)
    ap.add_argument("--rows", type=int, default=6000)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    torch.set_num_threads(4)
    sets, names = load(a.rows)
    out, ref = {}, {}
    for path in a.nets:
        ck = torch.load(path, map_location="cpu", weights_only=True)
        s, cols, r = Sampler(ck, device="cpu"), [names.index(c) for c in ck["members"][0]["cond_names"]], {}
        pool = []
        for b in BELTS:
            c = sets[b, "complete"]
            w = draw(s, cols, c["cond"])
            d = excess(speed(w), c["q"]) - np.maximum(c["obs"] - c["q"], 0)
            r[b] = {"excess_minus_balloons": {k: [round(v / 100, 4) for v in ratio_boot(d[:, m].mean(1), np.ones(len(d)), c["st"])] for k, m in LAYERS.items()}}
            n, o = wind_step(w).mean(1), wind_step(c["uv"].astype(float))
            ok = np.isfinite(o).all(1)
            r[b]["wind_step_ratio"] = {k: [round(v / 100, 4) for v in ratio_boot(n[ok][:, m].mean(1), o[ok][:, m].mean(1), c["st"][ok])] for k, m in STEPS.items()}
            c = sets[b, "arrived"]
            sp, f = speed(draw(s, cols, c["cond"])), np.isfinite(c["obs"])
            sc = np.stack([np.where(f[:, l], tw_crps(sp[..., l], np.nan_to_num(c["obs"][:, l]), c["q"][:, l]), 0) for l in range(HI.sum())], 1).sum(1)
            base = ref.setdefault(b, sc)
            r[b]["tw_crps_change_pct"] = ratio_boot(sc - base, base, c["st"])
            pool.append((sc - base, base, c["st"]))
            print(Path(path).stem, b, r[b], flush=True)
        r["all"] = {"tw_crps_change_pct": ratio_boot(*(np.concatenate(v) for v in zip(*pool)))}
        print(Path(path).stem, "all belts", r["all"], flush=True)
        out[Path(path).stem] = r
    Path(a.out).write_text(json.dumps({"rows": a.rows, "nets": out}, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
