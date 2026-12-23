"""V3 E10 (0pw): vertical wind w for the V3 global build: the V2 side head re-fit on the V3 rows, judged on DEV.

    python scripts/global/v3_e10_whead.py train --inputs cond_phys --out models/rebuild/e10_wh_cp.pt
    python scripts/global/v3_e10_whead.py eval  --gen models/rebuild/e0_mini.pt --heads models/rebuild/e10_wh_cp.pt models/rebuild/e10_wh_c.pt

Data: data/train/rebuild_g4v3_1M_vfad.npz + its w sidecar (scripts/global/add_w_sidecar.py). Fit rows <= 2021 only
(early stopping on 2020-21); scoring rows 2022-23 (DEV) only; 2024+ is never read (rows filtered by year first).
Arms (--inputs): cond_phys = the V2 design (generator features + the row's TRUE physical profile in training, the
generator's SAMPLED profile at use, so w is coherent with each member's T / u / v); cond = features only (w drawn
independently of the member). eval: m generator members per DEV row (raw, no calibration), one w per member from each
head, CRPS per band vs the 2007-2021 climatology of w (same point group, month and hour bin, the whead.py baseline),
MAE of the median, 99 % coverage, spread / skill. Writes <head>_dev_eval.csv (new file per head).
"""
import argparse
import os
import sys
import tomllib

import numpy as np
import pandas as pd
import torch

DATA = "data/train/rebuild_g4v3_1M_vfad.npz"
BANDS = [(0, 1000), (1000, 5000), (5000, 12000), (12000, 18001)]
FIT_LAST, DEV = 2021, (2022, 2023)


def _load(a):
    from tempest.generator.train import load_npz
    d = load_npz(a.data)
    w = np.load(a.w)["w"]
    assert len(w) == len(d["year"]), (len(w), len(d["year"]))
    return d, w


def head_x(inputs, cond, phys):
    return np.asarray(cond, np.float32) if inputs == "cond" else np.concatenate([np.asarray(cond, np.float32), np.asarray(phys, np.float32)], 1)


def cmd_train(a):
    from tempest.generator.sample import to_physical
    from tempest.generator.train import train
    if os.path.exists(a.out):
        sys.exit(f"{a.out} exists (never overwrite)")
    d, w = _load(a)
    year = np.asarray(d["year"])
    ok = np.isfinite(w).all(1) & (year >= 1991) & (year <= FIT_LAST)
    idx = np.sort(np.random.default_rng(0).choice(np.flatnonzero(ok), min(a.rows, int(ok.sum())), replace=False))
    cond = np.asarray(d["cond"][idx], np.float32)
    phys = (np.concatenate([to_physical(np.asarray(d["target"][idx[i:i + 100_000]])).astype(np.float32) for i in range(0, len(idx), 100_000)])
            if a.inputs == "cond_phys" else None)                 # chunked: one float64 pass over 0.9 M rows needs > 1 GB
    x = head_x(a.inputs, cond, phys)
    names = [str(n) for n in d["cond_names"]] + ([f"x{i}" for i in range(phys.shape[1])] if phys is not None else [])
    cfg = dict(tomllib.load(open(a.config, "rb")), steps=a.steps, noise_dim=16, val_years=2, step_weight=0.0, es_weight=0.1, eval_every=500)
    cfg.pop("members", None)
    print(f"E10 head {a.inputs}: {len(idx):,} rows <= {FIT_LAST}, x {x.shape}", flush=True)
    train(x, w[idx].astype(np.float32), year[idx], cfg, out=a.out, meta=dict(cond_names=names, e10_inputs=a.inputs), members=2)
    print("wrote", a.out, flush=True)


def crps_ens(ens, y):
    """ens (n, m, H), y (n, H) -> (n, H) CRPS (fair form)."""
    m = ens.shape[1]
    e1 = np.abs(ens - y[:, None]).mean(1)
    s = np.sort(ens, 1)
    k = np.arange(1, m + 1)[None, :, None]
    e2 = ((2 * k - m - 1) * s).sum(1) / (m * (m - 1))
    return e1 - e2


def cmd_eval(a):
    from tempest.generator.features import FEATURES
    from tempest.generator.sample import Sampler, to_physical
    from tempest.profiles.to_heights import HEIGHTS
    torch.manual_seed(0)
    rng = np.random.default_rng(0)
    d, w = _load(a)
    year = np.asarray(d["year"])
    have = np.isfinite(w).all(1)
    rp = np.asarray(d["row_point"], np.int64)
    cond_all = d["cond"]
    doy = lambda c: np.arctan2(c[:, FEATURES.index("doy_sin")], c[:, FEATURES.index("doy_cos")]) % (2 * np.pi) / (2 * np.pi) * 12
    hr = lambda c: np.arctan2(c[:, FEATURES.index("hour_sin")], c[:, FEATURES.index("hour_cos")]) % (2 * np.pi) / (2 * np.pi) * 4
    dev = np.flatnonzero((year >= DEV[0]) & (year <= DEV[1]) & have)
    rows = np.sort(rng.choice(dev, min(a.rows, len(dev)), replace=False))
    rec = np.flatnonzero((year >= 2007) & (year <= FIT_LAST) & have)
    key = lambda r: (rp[r] // 50) * 1000 + np.floor(doy(np.asarray(cond_all[r]))).astype(np.int64) * 10 + np.floor(hr(np.asarray(cond_all[r]))).astype(np.int64)
    kr, kq = key(rec), key(rows)
    o = np.argsort(kr, kind="stable")
    rec, kr = rec[o], kr[o]
    lo, hi = np.searchsorted(kr, kq, "left"), np.searchsorted(kr, kq, "right")
    ok = hi > lo
    rows, lo, hi = rows[ok], lo[ok], hi[ok]
    m, n = a.m, len(rows)
    clim = w[rec[lo[:, None] + (rng.random((n, m)) * (hi - lo)[:, None]).astype(np.int64)]]
    truth = w[rows]
    cond = np.asarray(cond_all[rows], np.float32)
    rep = np.repeat(cond, m, 0)
    gcond = cond
    if a.gen_cond:                                        # the generator's own input file (overlay: base cond + extra columns, same rows)
        g = np.load(a.gen_cond, mmap_mode="r")
        assert g["cond"].shape[0] == len(year), (g["cond"].shape, len(year))
        gcond = np.asarray(g["cond"][rows], np.float32)
    gen = Sampler(torch.load(a.gen, map_location="cpu", weights_only=True))
    phys = to_physical(gen(np.repeat(gcond, m, 0))).astype(np.float32)
    from tempest.generator.train import load_npz
    load_npz(a.data)                                      # re-activate the base build's features / humidity target for the heads
    cr_c = crps_ens(clim, truth)
    print(f"E10 DEV eval: {n:,} rows 2022-23, m = {m}, generator {a.gen}", flush=True)
    for hp in a.heads:
        ck = torch.load(hp, map_location="cpu", weights_only=True)
        m0 = ck["members"][0] if "members" in ck else ck
        inputs = "cond" if int(m0["n_cond"]) == cond.shape[1] else "cond_phys"      # the head's own input width decides
        assert str(m0.get("e10_inputs", inputs)) == inputs, (hp, m0.get("e10_inputs"), inputs)
        head = Sampler(ck)
        ws = head(head_x(inputs, rep, phys)).reshape(n, m, -1)
        cr_m = crps_ens(ws, truth)
        cov = ((truth >= np.quantile(ws, 0.005, 1)) & (truth <= np.quantile(ws, 0.995, 1))).astype(float)
        sd = np.sqrt(ws.var(1, ddof=1).mean(0) * (m + 1) / m)
        rmse = np.sqrt(((ws.mean(1) - truth) ** 2).mean(0))
        out = []
        for b0, b1 in BANDS:
            s = (HEIGHTS >= b0) & (HEIGHTS < b1)
            out.append(dict(head=os.path.basename(hp), inputs=inputs, band=f"{b0 / 1000:g}-{min(b1, 18000) / 1000:g} km",
                            crps_cm_s=round(100 * cr_m[:, s].mean(), 3), clim15_crps_cm_s=round(100 * cr_c[:, s].mean(), 3),
                            skill_vs_clim=round(1 - cr_m[:, s].mean() / cr_c[:, s].mean(), 4), cov99=round(cov[:, s].mean(), 4),
                            mae_med_cm_s=round(100 * np.abs(np.median(ws, 1) - truth)[:, s].mean(), 3),
                            spread_over_skill=round(sd[s].mean() / rmse[s].mean(), 3)))
        t = pd.DataFrame(out)
        print(t.to_string(index=False), flush=True)
        csv = hp.rsplit(".", 1)[0] + "_dev_eval.csv"
        if not os.path.exists(csv):
            t.to_csv(csv, index=False)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for p in (t := sub.add_parser("train"), e := sub.add_parser("eval")):
        p.add_argument("--data", default=DATA)
        p.add_argument("--w", default=None, help="default: <data>_w.npz")
    t.add_argument("--inputs", choices=("cond_phys", "cond"), default="cond_phys")
    t.add_argument("--out", required=True)
    t.add_argument("--config", default="configs/generator.toml")
    t.add_argument("--rows", type=int, default=1_000_000)
    t.add_argument("--steps", type=int, default=4000)
    e.add_argument("--gen", required=True)
    e.add_argument("--heads", nargs="+", required=True)
    e.add_argument("--gen-cond", default="data/train/rebuild_g4v3_1M_vfad_tf_ee_tfd25.npz", help="the generator's input file (rows aligned with --data); '' = --data's cond")
    e.add_argument("--rows", type=int, default=2000)
    e.add_argument("--m", type=int, default=50)
    a = ap.parse_args()
    a.w = a.w or a.data[:-4] + "_w.npz"
    (cmd_train if a.cmd == "train" else cmd_eval)(a)


if __name__ == "__main__":
    main()
