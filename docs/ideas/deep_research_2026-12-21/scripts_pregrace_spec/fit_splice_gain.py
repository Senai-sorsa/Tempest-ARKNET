"""dr.20: fit the regression-splice table for the train.py key ft_anchor_gain (method and checks: splice_resolution.md, scripts_splice_resolution/). One table per init checkpoint. CPU.
Rows: training table of the fine-tune, years <= 2021. usage: python fit_splice_gain.py --config configs/rebuild/gxs_lr4nf4k_s100.toml --data TABLE.npz --out GAIN.npz [--rows 16000]"""
import argparse
import hashlib
import os
import tomllib

import numpy as np
import torch

from tempest.generator import s25_models
from tempest.generator import train as tr

VARS, EDGES, YMAX = ["u", "v", "T"], [30.0, 50.0], 2021


def ridge(Sxx, Sxy, l=1e-3):
    d = np.sqrt(np.diag(Sxx))
    return (np.linalg.solve(Sxx / np.outer(d, d) + l * np.eye(len(d)), Sxy / d[:, None]) / d[:, None]).T


def fit(R, Rd, C, zi, H, seam):
    """R / Rd: data levels minus base mean without / with the departure (n, 3, nh); C: base within-row covariance per zone (3 nh, 3 nh).
    u, v: one predictor, the level below the seam, gain from the base; T: three predictors, Go from the data rows, Gb from the base, lam from the departed rows."""
    nh, nz = len(H), len(C)
    P = np.zeros((nh, 3))
    P[(H >= 1000) & (H < 5000), 0] = P[(H >= 5000) & (H < H[seam]), 1] = P[seam - 1, 2] = 1
    P /= P.sum(0)
    Gb = np.zeros((nz, 3, nh - seam, 3))
    Go, lam = Gb.copy(), np.ones((nz, 3, nh - seam))
    for k in range(nz):
        q = zi == k
        for v in range(3):
            c = C[k][v * nh:v * nh + nh, v * nh:v * nh + nh]
            if VARS[v] != "T":
                Gb[k, v, :, 2] = Go[k, v, :, 2] = c[seam - 1, seam:] / c[seam - 1, seam - 1]
                continue
            X, Y = R[q][:, v] @ P, R[q][:, v, seam:]
            Go[k, v], Gb[k, v] = ridge(X.T @ X, X.T @ Y), ridge(P.T @ c @ P, P.T @ c[:, seam:])
            B = np.eye(nh)[seam:] - Gb[k, v] @ P.T
            inner = np.einsum("ij,jk,ik->i", B, c, B)
            lam[k, v] = np.sqrt(np.clip((np.diag(c)[seam:] - (Rd[q][:, v] @ P @ Go[k, v].T).var(0)) / inner, .3, 1))
    return dict(P=P, Gb=Gb, Go=Go, lam=lam)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--data", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--rows", type=int, default=16000)
    ap.add_argument("--max-year", type=int, default=YMAX, help="last year of the rows; 2018 for the rule S screens")
    ap.add_argument("--draws", type=int, default=24, help="per init member")
    a = ap.parse_args()
    if a.max_year > YMAX:
        raise SystemExit(f"--max-year {a.max_year} is after {YMAX}")
    if os.path.exists(a.out):
        raise SystemExit(f"{a.out} exists; give a new name")
    torch.manual_seed(5)
    rng = np.random.default_rng(5)
    cfg = {**tr.DEFAULTS, **tr.load_config(a.config)}   # V3 s1.145: follows `base = ...` (a config may hold only its changes)
    D = tr.load_npz(a.data)
    yr = np.asarray(D["year"])
    idx = np.sort(rng.choice(np.flatnonzero(yr <= a.max_year), a.rows, replace=False))
    mb = torch.load(cfg["init"], map_location="cpu", weights_only=True)["members"][0]
    n, nc = {k: v.float() for k, v in mb["norm"].items()}, mb["n_cond"]
    nm = [str(x) for x in D["cond_names"]]
    if nm[:nc] != [str(x) for x in mb["cond_names"]]:
        raise SystemExit("the table's first input columns are not those of the init checkpoint")
    cond = np.asarray(D["cond"][idx], np.float32)
    col = lambda k: cond[:, nm.index(k)].astype(float)
    lat, doy = col("lat"), np.mod(np.arctan2(col("doy_sin"), col("doy_cos")) / (2 * np.pi) * 365.25, 365.25)
    H = np.asarray(tr.HEIGHTS, float)
    nh, tm, ts, seam = len(H), n["tm"], n["ts"], int(np.searchsorted(H, cfg["ft_anchor_zmin"]))
    lev = lambda y: (y[..., :3 * nh] * ts[:3 * nh] + tm[:3 * nh]).reshape(*y.shape[:-1], 3, nh).cumsum(-1)
    c = (torch.from_numpy(cond[:, :nc]) - n["cm"]) / n["cs"]
    t = (torch.from_numpy(np.asarray(D["target"][idx], np.float32)) - tm) / ts
    extra = {k: cfg["depart_" + k] for k in ("station_demean", "col_trim", "lowmode_gain") if cfg.get("depart_" + k)}   # dr.22 keys, when the fine-tune uses them (needs the patched train.py)
    dp = tr.depart_tables(cfg["depart_bank"], cfg["depart_vars"], ts.numpy(), lat, doy, len(tm), var_scale=cfg["depart_var_scale"], var_zmin=cfg["depart_var_zmin"], scale_anom=cfg["depart_scale_anom"],
                          scale_zmax=cfg["depart_scale_zmax"], scale_zmin=cfg["depart_scale_zmin"], scale_smooth=cfg["depart_scale_smooth"], **extra)
    j = dp["start"][dp["key"]] + (rng.random(len(idx)) * dp["cnt"][dp["key"]]).astype(int)
    on = (dp["cnt"][dp["key"]] > 0) & (rng.random(len(idx)) < cfg["depart_prob"])
    td = t + torch.as_tensor(dp["bank"][np.minimum(j, len(dp["bank"]) - 1)].astype(np.float32)) * torch.as_tensor(on)[:, None]
    net = s25_models.load_teacher(cfg["init"], n, "cpu")
    M, zi = a.draws * len(net.models), np.digitize(np.abs(lat), EDGES)
    C, w, mu = np.zeros((3, 3 * nh, 3 * nh)), np.zeros(3), []
    with torch.inference_mode():
        for i in range(0, len(idx), 500):
            L = lev(net(c[i:i + 500], M).float())
            m = L.mean(1)
            e = (L - m[:, None]).flatten(2).numpy()
            for z in range(3):
                q = zi[i:i + 500] == z
                f = e[q].reshape(-1, 3 * nh).astype(float)
                C[z] += f.T @ f
                w[z] += len(f) * (1 - 1 / M)
            mu.append(m.numpy())
    mu = np.concatenate(mu)
    tab = fit((lev(t).numpy() - mu).astype(float), (lev(td).numpy() - mu).astype(float), C / w[:, None, None], zi, H, seam)
    np.savez(a.out, **tab, heights=H, seam=seam, zone_edges=np.array(EDGES), vars=np.array(VARS), base_sha256=tr_sha(cfg["init"]), year_max=int(yr[idx].max()), n_rows=len(idx))
    print(f"rows {len(idx)}, years {yr[idx].min()}-{yr[idx].max()}, per zone {np.bincount(zi).tolist()}, base draws {M}, seam index {seam} ({H[seam]:.0f} m); lam T {tab['lam'][:, 2].min():.2f}-{tab['lam'][:, 2].max():.2f}; wrote {os.path.basename(a.out)}")


def tr_sha(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


if __name__ == "__main__":
    main()
