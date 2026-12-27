"""dr.25, idea depart-pick-own-stability: take the mean T shift of the stability pick out of a departure bank.
The pick prefers departures that are cold low down. Measured on training rows <= 2018 with the training code's own tables, count and tie-break: mean T of the
picked departures minus the mean of their zone x month cells, one profile per |lat| zone (0-30, 30-60, 60-90). That profile is subtracted from T of every
bank row of the zone. The cell mean of a bank is carried at x1 (depart_scale_anom), so every draw moves by exactly this profile. Measured again
on the new bank, because the shift changes the row's stability a little and so the pick; what is printed is the shift still left. u, v, RH and the row order stay. Writes the bank and its pick count file; never overwrites.
usage: depart_bank_recentre.py --config C.toml --data D.npz --out-bank B.npz --out-count N.npz [--rows 48000] [--passes 3]"""
import argparse
import os
import sys

import numpy as np
import torch

sys.path[:0] = [".", "scripts/global"]
from tempest.generator.train import DEFAULTS, _load, depart_tables, file_sha256, load_config, load_pick_count, low_ri_count
from tempest.profiles.to_heights import HEIGHTS

NH = len(HEIGHTS)


def picked_shift(bank_path, nlow, cfg, x, lat, doy, seed):
    """(3 zones, NH) mean picked T departure minus the mean of its cell, K; and the standard error."""
    D = x.shape[1]
    tab = depart_tables(bank_path, cfg["depart_vars"], np.ones(D), lat, doy, D, cfg["depart_var_scale"], None, cfg["depart_demean"], cfg["depart_var_zmin"],
                        cfg["depart_scale_anom"], cfg["depart_scale_zmax"], cfg["depart_zone_scale"], cfg["depart_scale_zmin"])
    B, key, n, k = torch.from_numpy(np.asarray(tab["bank"])).float(), tab["key"], nlow[tab["order"]], cfg["depart_pick"]
    st, ct, rg = tab["start"][key], tab["cnt"][key], np.random.default_rng(seed)
    assert (ct > 0).all()
    s = slice(2 * NH, 3 * NH)
    cell = np.stack([np.asarray(B[a:a + c, s].double().mean(0)) if c else np.zeros(NH) for a, c in zip(tab["start"], tab["cnt"])])
    zero, one, d = torch.zeros(D), torch.ones(D), np.empty((len(x), NH))
    for r in np.array_split(np.arange(len(x)), max(1, len(x) // 4000)):
        j = st[r][:, None] + np.minimum((rg.random((len(r), k)) * ct[r][:, None]).astype(int), ct[r][:, None] - 1)
        c = low_ri_count(torch.from_numpy(x[r])[:, None] + B[torch.from_numpy(j)], zero, one, NH).numpy()
        b = np.argmin(abs(c - n[j]) + .5 * rg.random(j.shape), 1)
        d[r] = np.cumsum(B[torch.from_numpy(j[np.arange(len(r)), b]), s].double().numpy() - cell[key[r]], 1)
    z = np.digitize(abs(lat), [30, 60])
    return np.stack([d[z == i].mean(0) for i in range(3)]), np.stack([d[z == i].std(0) / np.sqrt((z == i).sum()) for i in range(3)])


def main():
    p = argparse.ArgumentParser()
    for k in ("config", "data", "out-bank", "out-count"):
        p.add_argument("--" + k, required=True)
    p.add_argument("--rows", type=int, default=48000); p.add_argument("--passes", type=int, default=3); a = p.parse_args()
    for f in (a.out_bank, a.out_count):
        if os.path.exists(f):
            raise SystemExit(f"{f} exists; give a new name")
    cfg = {**DEFAULTS, **load_config(a.config)}
    for k in ("depart_cond", "depart_by_shear", "depart_scale_smooth", "depart_var_zmax", "depart_station_demean", "depart_lowmode_gain"):
        if cfg[k]:
            raise SystemExit(f"{k} is not handled here")
    if cfg["depart_pick"] < 2 or not cfg["depart_scale_anom"] or cfg["depart_demean"] or cfg["depart_scale"] != 1:
        raise SystemExit("needs depart_pick >= 2, depart_scale_anom, no depart_demean and depart_scale = 1 (else a bank mean does not reach the target at x1)")
    src = cfg["depart_bank"]
    nlow = load_pick_count(cfg["depart_pick_count"], src)
    d = _load(a.data)
    year = np.asarray(d["year"]); q = np.flatnonzero(year <= 2018)
    q = np.sort(np.random.default_rng(1).choice(q, min(a.rows, len(q)), replace=False))
    names = [str(v) for v in d["target_names"]]
    assert names[2 * NH] == "T_sfc10" and names[0] == "u_sfc10", names[:2]
    cn, x, c = [str(v) for v in d["cond_names"]], np.asarray(d["target"][q], np.float32), np.asarray(d["cond"][q], float)
    lat = c[:, cn.index("lat")]
    doy = np.mod(np.arctan2(c[:, cn.index("doy_sin")], c[:, cn.index("doy_cos")]) / (2 * np.pi) * 365.25, 365.25)      # as train.py
    with np.load(src) as f:
        g = {k: np.asarray(f[k]) for k in f.files}
    zb, T0, tot = np.digitize(abs(g["lat"]), [30, 60]), g["depart"][:, 2].copy(), np.zeros((3, NH))
    part = a.out_bank[:-4] + ".part.npz"
    H = np.asarray(HEIGHTS); show = [int(np.argmin(abs(H - h))) for h in (10, 500, 1000, 2000, 3000, 6000, 10000, 16000)]
    for i in range(a.passes + 1):
        s, se = picked_shift(part if i else src, nlow, cfg, x, lat, doy, 10 + i)     # against the current bank's own cell mean, so it replaces `tot`
        left = s - tot                                                              # mean of the picked draws against the ORIGINAL cell mean
        for z in range(3):
            print(f"pass {i} zone {z}: K at 10, 500, 1000, 2000, 3000, 6000, 10000, 16000 m", np.round(left[z][show], 3), "| largest", round(float(abs(left[z]).max()), 3), "se", round(float(se[z].max()), 3), flush=True)
        if i == a.passes:
            break
        tot = s
        g["depart"][:, 2] = (T0 - tot[zb]).astype(g["depart"].dtype)
        np.savez(part, **g)
    os.replace(part, a.out_bank)
    with np.load(cfg["depart_pick_count"]) as f:
        c = {k: np.asarray(f[k]) for k in f.files}
    np.savez(a.out_count, **{**c, "bank_sha256": file_sha256(a.out_bank), "t_shift": tot, "source_bank_sha256": file_sha256(src)})
    load_pick_count(a.out_count, a.out_bank)
    print("wrote", a.out_bank, a.out_count, "rows", len(q), "years", year[q].min(), year[q].max())


if __name__ == "__main__":
    main()
