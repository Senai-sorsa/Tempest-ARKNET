"""Global mode F evaluation (handover 2026-12-01 global mode F, Q1-Q6): the corrector against honest baselines.

    python -m tempest.forecast.modeF_global_eval eval --rows data/train/mfg_rows_p100.npz --model results/MF_global/ref.pt \
        --out results/MF_global/eval_ref_2021 [--years 2021 2021] [--b4 3000] [--copula] [--holdout-sectors 1 4 7 10]

Baselines (residual y = ERA5 - HRES, per profile column):
  B1  raw HRES as a point (CRPS = |y|), a sanity floor only;
  B2  dressed HRES: N(0, sd) with sd per column x lead day = the train-year RMS residual;
  B3  bias-corrected and dressed: N(mean, sd) per column x lead day x latitude zone, fitted on the train years;
  B4  the global climate generator (tempest.output.global_atmosphere, bundle_v3) at the row's place and valid time,
      on a seeded subsample (it is slow); the network and B3 are scored on the same rows for a paired comparison.
Groups: lead day (round(lead_h / 24), 0-10), variable, latitude zone (tropics < 23.5, mid 23.5-60, polar > 60),
land / sea (ERA5 lsm >= 0.5), height band (0-1, 1-5, 5-12, 12-18 km). Intervals: block bootstrap over 15 x 15 deg cells
(2,000 draws, 95 %), so nearby points on the same day do not count as independent.
Coherence (Q6): CRPS of the 0-1 km and 1-5 km differences (u, v, T) from sampled whole profiles: independent per-column
draws vs a Gaussian copula (residual correlation per lead bin, train years), against B2 dressed with correlated errors.
Every scoring of the test year (2022) is appended to results/MF_global/test_scorings.log; it needs --confirm-test.
"""
import argparse
import datetime as _dt
import os

import numpy as np
import pandas as pd

from tempest.forecast import modeF_global as mf
from tempest.profiles.to_heights import HEIGHTS, PROFILE

NH = len(HEIGHTS)
D = mf.D
ZONES = ("tropics", "mid", "polar")
BANDS = {"0-1km": (0, 1000), "1-5km": (1000, 5000), "5-12km": (5000, 12000), "12-18km": (12000, 18000)}
LEAD_BINS = {"0": (0, 0), "1-3": (1, 3), "4-6": (4, 6), "7-10": (7, 10)}
TEST_LOG = "results/MF_global/test_scorings.log"


def band_of_height():
    """(44,) band label per height: 10 m .. 1000 m -> 0-1km, (1000, 5000] -> 1-5km, ..."""
    h = np.asarray(HEIGHTS, float)
    return np.select([h <= 1000, h <= 5000, h <= 12000], ["0-1km", "1-5km", "5-12km"], "12-18km")


def zone(lat):
    a = np.abs(np.asarray(lat, float))
    return np.where(a < 23.5, 0, np.where(a <= 60, 1, 2))


def meta(r):
    from tempest.geo.statics import statics
    lon = (np.asarray(r["lon"], float) + 180) % 360 - 180
    return dict(lead_d=np.round(np.asarray(r["lead_h"], float) / 24).astype(int), zone=zone(r["lat"]),
                land=statics(r["lat"], r["lon"])["lsm"] >= 0.5,
                cell=(np.floor((np.asarray(r["lat"], float) + 90) / 15) * 100 + np.floor((lon + 180) / 15)).astype(int),
                sector=(np.floor((lon + 180) / 30).astype(int) % 12))


def subset(r, k):
    return {q: (v[k] if np.ndim(v) else v) for q, v in r.items()}   # audit S6-002: 0-D flags (fix_rh) pass through


def year_mask(r, years):
    return (r["year"] >= years[0]) & (r["year"] <= years[1])


# ---------------------------------------------------------------- statistical baselines (B2, B3)

def fit_baselines(r, years=mf.TRAIN):
    """-> dict(b2_sd (11, D), b3_mu (11, 3, D), b3_sd (11, 3, D)) from the train years."""
    k = year_mask(r, years)
    y = (r["obs"][k] - r["fc"][k]).astype(np.float64)
    m = meta(subset(r, k))
    L = 11
    b2 = np.zeros((L, D)); mu = np.zeros((L, 3, D)); sd = np.zeros((L, 3, D))
    for l in range(L):
        j = m["lead_d"] == l
        if not j.any():
            raise ValueError(f"no train rows at lead day {l}")
        b2[l] = np.sqrt((y[j] ** 2).mean(0))
        for z in range(3):
            jz = j & (m["zone"] == z)
            if not jz.any():   # zone absent (regional rows): fall back to the lead-day mean / sd
                jz = j
            mu[l, z], sd[l, z] = y[jz].mean(0), y[jz].std(0)
    eps = 1e-3
    return dict(b2_sd=np.maximum(b2, eps).astype(np.float32), b3_mu=mu.astype(np.float32), b3_sd=np.maximum(sd, eps).astype(np.float32))


def baseline_params(tab, m, kind):
    l = np.clip(m["lead_d"], 0, 10)
    if kind == "B2":
        return np.zeros((len(l), D), np.float32), tab["b2_sd"][l]
    return tab["b3_mu"][l, m["zone"]], tab["b3_sd"][l, m["zone"]]


def residual_corr(z, lead_d):
    """Standardised residuals z (n, D) -> correlation (4, D, D) per lead bin (LEAD_BINS order)."""
    out = []
    for lo, hi in LEAD_BINS.values():
        j = (lead_d >= lo) & (lead_d <= hi)
        c = np.corrcoef(z[j].astype(np.float64), rowvar=False)
        c[np.diag_indices(D)] = np.where(np.isnan(np.diag(c)), 1.0, np.diag(c))   # blueprint item 28: a zero-variance column kept a 1e-6 diagonal (no spread); other entries unchanged
        out.append(np.nan_to_num(c, nan=0.0) + np.eye(D) * 1e-6)
    return np.stack(out).astype(np.float32)


def lead_bin_index(lead_d):
    return np.select([lead_d <= 0, lead_d <= 3, lead_d <= 6], [0, 1, 2], 3)


def correlated_normals(C, idx, n, rng):
    """C (4, D, D) correlation per lead bin, idx (rows,) bin per row -> standard normals (rows, n, D) with that correlation."""
    L = np.linalg.cholesky(C.astype(np.float64))
    z = rng.standard_normal((len(idx), n, D))
    return np.einsum("rnd,red->rne", z, L[idx]).astype(np.float32)


# ---------------------------------------------------------------- scoring

def crps_ens(x, y, fair=False):
    """x (n, M, D) members, y (n, D) -> CRPS (n, D) (the usual energy form, sorted members). fair (audit S2-008, opt-in):
    the spread term over M (M - 1) (Ferro 2014), the M -> inf estimate, comparable with the analytic CRPS of F / B2 / B3."""
    x = np.sort(x, 1)
    M = x.shape[1]
    a = np.abs(x - y[:, None]).mean(1)
    w = (2 * np.arange(1, M + 1) - M - 1)[None, :, None]
    return a - (w * x).sum(1) / (M * (M - 1) if fair else M ** 2)


def variogram_ens(x, y, p=0.5, w=None, chunk=64):
    """V3-08: variogram score of order p (Scheuerer and Hamill 2015) per row, numpy, for evaluation (the s25 term is the torch
    loss). x (n, M, D) members, y (n, D) -> (n,). w (D, D) pair weights (upper triangle used), default 1 / |i - j|.
    Lower is better; it scores the dependence between columns that CRPS cannot see."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    D = y.shape[1]
    i, j = np.triu_indices(D, 1)
    wp = 1.0 / (j - i) if w is None else np.asarray(w, float)[i, j]
    out = np.empty(len(y))
    for a in range(0, len(y), chunk):
        xs, ys = x[a:a + chunk], y[a:a + chunk]
        ds = (np.abs(xs[..., i] - xs[..., j]) ** p).mean(1)
        dy = np.abs(ys[:, i] - ys[:, j]) ** p
        out[a:a + chunk] = ((dy - ds) ** 2 * wp).sum(1)
    return out


def boot_diff(d, cells, rng, nb=2000):
    """mean of d (n,) and a cell-block bootstrap 95 % interval."""
    u, inv = np.unique(cells, return_inverse=True)
    s, n = np.bincount(inv, d, len(u)), np.bincount(inv, None, len(u))
    b = rng.integers(0, len(u), (nb, len(u)))
    m = s[b].sum(1) / n[b].sum(1)
    return float(d.mean()), float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))


def var_cols(v):
    i = PROFILE.index(v)
    return slice(i * NH, (i + 1) * NH)


def summarise(crps, m, ref="B3", groups=("lead_d",), rng=None, cols_mask=None):
    """crps: {method: (n, D)} -> long table: group values, var, n, mean CRPS per method, skill vs each baseline,
    and the bootstrap interval of (corrected - ref)."""
    rng = rng or np.random.default_rng(0)
    keys = pd.DataFrame({g: m[g] for g in groups})
    out = []
    for gv, idx in keys.groupby(list(groups)).indices.items():
        gv = gv if isinstance(gv, tuple) else (gv,)
        for v in PROFILE:
            c = var_cols(v)
            sel = np.zeros(D, bool); sel[c] = True
            if cols_mask is not None:
                sel &= cols_mask
            if not sel.any():
                continue
            row = dict(zip(groups, gv), var=v, n=len(idx))
            per = {k: x[idx][:, sel].mean(1) for k, x in crps.items()}
            for k, p in per.items():
                row[f"crps_{k}"] = float(p.mean())
            if "F" in per:
                for k in per:
                    if k != "F":
                        row[f"skill_vs_{k}"] = 1 - row["crps_F"] / row[f"crps_{k}"]
                if ref in per:
                    row[f"d_vs_{ref}"], row[f"lo_vs_{ref}"], row[f"hi_vs_{ref}"] = boot_diff(per["F"] - per[ref], m["cell"][idx], rng)
            out.append(row)
    return pd.DataFrame(out)


def calibration(mu, sd, y, m):
    """cov90 and PIT flatness (mean |bin share - 0.1| over 10 bins) per lead day and variable."""
    from scipy.stats import norm
    p = norm.cdf((y - mu) / sd)
    out = []
    for l in np.unique(m["lead_d"]):
        j = m["lead_d"] == l
        for v in PROFILE:
            q = p[j][:, var_cols(v)].ravel()
            h = np.histogram(q, 10, (0, 1))[0] / len(q)
            out.append(dict(lead_d=int(l), var=v, cov90=float(((q > 0.05) & (q < 0.95)).mean()), pit_flat=float(np.abs(h - 0.1).mean())))
    return pd.DataFrame(out)


def b4_crps(s, n=100, bundle="models/global/bundle_v3", log=print, fair=False):
    """Climate generator CRPS (rows, D) at each row's place and valid time (n draws, seed = row index)."""
    from tempest.output.global_atmosphere import GlobalAtmosphere
    ga = GlobalAtmosphere(bundle)
    y = s["obs"]
    out = np.empty((len(y), D), np.float32)
    for i in range(len(y)):
        x, _ = ga.sample(float(s["lat"][i]), float(s["lon"][i]), str(np.datetime64(s["valid"][i], "h")), n, seed=i)
        out[i] = crps_ens(x[None, :, :D], y[i:i + 1], fair)[0]
        if i % 500 == 0:
            log(f"B4 {i}/{len(y)}")
    return out


def shear_scores(fc, y, mu, sd, C, m, B2sd, C2, n=50, seed=0):
    """CRPS of layer differences (0-1 km: 1000 m - 10 m, 1-5 km: 5000 m - 1000 m) for u, v, T from sampled profiles.
    Methods: F_indep (independent per-column draws), F_copula (copula with C), B2_corr (raw + N(0, sd) with the train
    residual correlation C2). -> DataFrame per lead bin x var x layer."""
    rng = np.random.default_rng(seed)
    h = list(np.asarray(HEIGHTS, float))
    pairs = {"0-1km": (h.index(10.0), h.index(1000.0)), "1-5km": (h.index(1000.0), h.index(5000.0))}
    lb = lead_bin_index(m["lead_d"])
    zi = rng.standard_normal((len(y), n, D)).astype(np.float32)
    zc = correlated_normals(C, lb, n, rng)
    z2 = correlated_normals(C2, lb, n, rng)
    samples = {"F_indep": mu[:, None] + sd[:, None] * zi, "F_copula": mu[:, None] + sd[:, None] * zc,
               "B2_corr": B2sd[:, None] * z2}
    out = []
    for name, (a, b) in pairs.items():
        for v in ("u", "v", "T"):
            ia, ib = PROFILE.index(v) * NH + a, PROFILE.index(v) * NH + b
            truth = (y[:, ib] - y[:, ia])[:, None]                       # residual differences: fc cancels in x - truth
            for k, x in samples.items():
                c = crps_ens(x[:, :, ib:ib + 1] - x[:, :, ia:ia + 1], truth)[:, 0]
                for bi, bl in enumerate(LEAD_BINS):
                    j = lb == bi
                    if j.any():
                        out.append(dict(lead_bin=bl, var=v, layer=name, method=k, n=int(j.sum()), crps=float(c[j].mean())))
    return pd.DataFrame(out)


def evaluate(r, ck, years, out, b4=0, copula=False, clim=None, sectors=None, log=print, b4_fair=False):
    """Score ck (a modeF_global checkpoint) on the given years against B1-B4; writes csvs into out/."""
    os.makedirs(out, exist_ok=True)
    tab = fit_baselines(r)
    k = year_mask(r, years)
    if sectors is not None:
        k &= np.isin(meta(r)["sector"], sectors)
    s = subset(r, k)
    m = meta(s)
    y = s["obs"] - s["fc"]
    X = mf.inputs(s, clim=clim if ck.get("clim") else None)
    if ck.get("engression"):                             # FC5a: fair 50-sample CRPS; mu / sd = sample moments (calibration.csv then reads them as Gaussian)
        cF, mu, sd = mf.ens_stats(ck, X, y)
    else:
        mu, sd = mf.predict(ck, X)
        cF = mf.crps_gauss(mu, sd, y)
    X = None
    b2 = baseline_params(tab, m, "B2")
    b3 = baseline_params(tab, m, "B3")
    crps = dict(F=cF, B1=np.abs(y), B2=mf.crps_gauss(*b2, y), B3=mf.crps_gauss(*b3, y))
    bandmask = {b: np.tile(band_of_height() == b, len(PROFILE)) for b in BANDS}
    res = [summarise(crps, m, groups=("lead_d",)).assign(zone="all", land="all", band="all")]
    m["zone_name"] = np.array(ZONES)[m["zone"]]
    m["surface"] = np.where(m["land"], "land", "sea")
    res.append(summarise(crps, m, groups=("lead_d", "zone_name")).rename(columns={"zone_name": "zone"}).assign(land="all", band="all"))
    res.append(summarise(crps, m, groups=("lead_d", "surface")).rename(columns={"surface": "land"}).assign(zone="all", band="all"))
    for b, bm in bandmask.items():
        res.append(summarise(crps, m, groups=("lead_d",), cols_mask=bm).assign(zone="all", land="all", band=b))
    df = pd.concat(res, ignore_index=True)
    df.to_csv(os.path.join(out, "scores.csv"), index=False)
    calibration(mu, sd, y, m).to_csv(os.path.join(out, "calibration.csv"), index=False)
    log(df[(df.zone == "all") & (df.land == "all") & (df.band == "all")][
        ["lead_d", "var", "n", "crps_F", "crps_B2", "crps_B3", "skill_vs_B2", "skill_vs_B3", "lo_vs_B3", "hi_vs_B3"]].to_string(index=False))
    if b4:
        rng = np.random.default_rng(1)
        i = np.sort(rng.choice(len(y), min(b4, len(y)), replace=False))
        si, mi = subset(s, i), {q: v[i] for q, v in m.items()}
        c4 = dict(F=crps["F"][i], B3=crps["B3"][i], B2=crps["B2"][i], B4=b4_crps(si, log=log, fair=b4_fair))
        d4 = pd.concat([summarise(c4, mi, ref="B4", groups=("lead_d",)).assign(zone="all"),
                        summarise(c4, mi, ref="B4", groups=("lead_d", "zone_name")).rename(columns={"zone_name": "zone"})], ignore_index=True)
        d4.to_csv(os.path.join(out, "scores_b4.csv"), index=False)
        log(d4[d4.zone == "all"][["lead_d", "var", "n", "crps_F", "crps_B3", "crps_B4", "skill_vs_B4", "lo_vs_B4", "hi_vs_B4"]].to_string(index=False))
    if copula and ck.get("engression"):
        raise ValueError("--copula fits a Gaussian copula on the Gaussian head; an engression checkpoint samples whole profiles already")
    if copula:
        tr = subset(r, year_mask(r, mf.TRAIN))
        rng = np.random.default_rng(2)
        i = np.sort(rng.choice(len(tr["lat"]), min(200000, len(tr["lat"])), replace=False))
        t = subset(tr, i)
        mt = meta(t)
        mut, sdt = mf.predict(ck, mf.inputs(t, clim=clim if ck.get("clim") else None))
        yt = t["obs"] - t["fc"]
        C = residual_corr((yt - mut) / sdt, mt["lead_d"])
        C2 = residual_corr(yt / baseline_params(tab, mt, "B2")[1], mt["lead_d"])
        np.savez(os.path.join(out, "copula.npz"), C=C, C2=C2, bins=np.array(list(LEAD_BINS)))
        j = np.sort(np.random.default_rng(3).choice(len(y), min(20000, len(y)), replace=False))
        sh = shear_scores(s["fc"][j], y[j], mu[j], sd[j], C, {q: v[j] for q, v in m.items()}, b2[1][j], C2)
        sh.to_csv(os.path.join(out, "shear.csv"), index=False)
        log(sh.pivot_table(index=["layer", "var", "lead_bin"], columns="method", values="crps").to_string())
    return df


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    e = sp.add_parser("eval")
    e.add_argument("--rows", required=True)
    e.add_argument("--model", required=True)
    e.add_argument("--out", required=True)
    e.add_argument("--years", type=int, nargs=2, default=list(mf.VAL))
    e.add_argument("--b4", type=int, default=0, help="rows scored against the climate generator (0 = skip)")
    e.add_argument("--copula", action="store_true")
    e.add_argument("--clim")
    e.add_argument("--sectors", type=int, nargs="+", help="score only these 30 deg longitude sectors (0 = 180W-150W)")
    e.add_argument("--confirm-test", action="store_true", help="needed to score the test year")
    e.add_argument("--b4-fair", action="store_true", help="audit S2-008: fair (M -> inf) CRPS for the B4 ensemble (default: the usual M-member form)")
    g = ap.parse_args()
    if g.years[1] >= 2026:
        raise SystemExit("never score 2026")
    if g.years[1] >= mf.TEST[0]:
        if not g.confirm_test:
            raise SystemExit("the test year needs --confirm-test (score it once per final candidate)")
        os.makedirs(os.path.dirname(TEST_LOG), exist_ok=True)
        with open(TEST_LOG, "a") as fh:
            fh.write(f"{_dt.datetime.now().isoformat(timespec='seconds')} model={g.model} rows={g.rows} years={g.years} out={g.out}\n")
    if os.path.exists(os.path.join(g.out, "scores.csv")):
        raise SystemExit(f"{g.out} already holds results: use a new --out")
    import torch
    r = dict(np.load(g.rows))
    ck = mf.load_ck(g.model)                      # audit S2-14: weights_only=True
    if ck.get("lag"):
        raise SystemExit("a BR13 lag checkpoint needs the previous run as a second member; this eval / bundle path feeds one member")
    clim = None
    if g.clim:
        from tempest.geo import clim_global as cg
        clim = cg.load(g.clim)
    evaluate(r, ck, tuple(g.years), g.out, b4=g.b4, copula=g.copula, clim=clim, sectors=g.sectors, b4_fair=g.b4_fair)


def export(ck, copula, rows_path, out, gates=None, version="modeF_v1", n_check=1000, members=(), mix=None):
    """Checkpoint + copula.npz (train-year correlation) -> runtime bundle (no torch needed to run it):
    corrector.onnx (input "x" = normalised inputs), tables.npz (xm, xs, ys, C), manifest.json, gates.json.
    Refuses to overwrite; checks ONNX against torch on n_check rows (max |diff| <= 1e-4 on the raw outputs).
    members (0nw, opt-in): more checkpoints of a seed ensemble (same rows, inputs and scaling) -> corrector_m1.onnx, ... and
    manifest "members"; global_forecast then moment-matches them (0nt). Default () = the one-net bundle, unchanged.
    mix (0nx, opt-in): dict(q=clim-arm checkpoint, w=(K, D) D5 weights over (ck, *members, q), clim=clim table path) ->
    corrector_q.onnx, tables_q.npz, clim.npz (copy), mix_w.npy and manifest "mix"; global_forecast.sample() then draws the D5
    mixture (modeF_global.mix_draw, copula normals) instead of the one Gaussian. correct() is unchanged. Default None.
    0ny: mix may add lead_hi (increasing band upper edges, h, last >= 240); w is then (L, K, D), one weight set per lead band
    (a lead uses the first band with lead_h <= lead_hi)."""
    import hashlib
    import json
    import onnxruntime as ort
    import torch
    if os.path.exists(out):
        raise SystemExit(f"{out} exists: export to a new folder")
    if ck.get("clim"):
        raise SystemExit("the runtime has no climate prior input: export a model trained without --clim")
    if ck.get("engression"):
        raise SystemExit("the runtime reads a Gaussian mean / sd head: an engression checkpoint (FC5a) has no export path yet")
    if ck.get("lag"):
        raise SystemExit("the runtime has no previous-run (lag) input: export a model trained without --lag")
    if ck.get("lead_basis"):
        raise SystemExit("the runtime does not build the A1 lead-basis inputs: export a model trained without lead_basis")
    for m in members:   # 0nw: a seed ensemble shares the input recipe and the scaling, so one tables.npz serves all members
        if any(m.get(k) for k in ("clim", "engression", "lag", "lead_basis")) or m["n_in"] != ck["n_in"] \
                or not all(np.array_equal(m[k], ck[k]) for k in ("xm", "xs", "ys")):
            raise SystemExit("members must be Gaussian nets with the first net's inputs and scaling (xm, xs, ys)")
    if mix is not None:   # 0nx: validate before writing anything
        from tempest.geo import clim_global as cg
        q, w = mix["q"], np.asarray(mix["w"], np.float64)
        if not q.get("clim") or any(q.get(k) for k in ("engression", "lag", "lead_basis", "lead_gate")):
            raise SystemExit("the mix arm q must be a plain Gaussian net trained with --clim (no engression, lag, lead_basis, lead gate)")
        clim_tab = cg.load(mix["clim"])
        mf._clim_years_ok(clim_tab)
        kd = (2 + len(members), mf.D)
        lead_hi = None if mix.get("lead_hi") is None else np.asarray(mix["lead_hi"], float)
        if lead_hi is not None and not (lead_hi.ndim == 1 and len(lead_hi) and (np.diff(lead_hi) > 0).all() and lead_hi[-1] >= 240):
            raise SystemExit("mix lead_hi must be increasing band upper edges (h) ending at >= 240")
        shape = kd if lead_hi is None else (len(lead_hi), *kd)
        if w.shape != shape or not (np.isfinite(w).all() and (w >= 0).all() and np.allclose(w.sum(-2), 1.0)):
            raise SystemExit(f"mix w must be {shape} ((L,) K, D), >= 0, summing to 1 over the arms")
    os.makedirs(out)
    nets, names = [], ["corrector.onnx"] + [f"corrector_m{k}.onnx" for k in range(1, len(members) + 1)]
    qs = [] if mix is None else [mix["q"]]
    for c, nm in zip((ck, *members, *qs), names + ["corrector_q.onnx"] * len(qs)):
        net = mf._net(c["n_in"], c["width"], c["depth"], c.get("dropout", 0.0), None, 0, c.get("conv", 0))   # conv 0 = the plain MLP
        net.load_state_dict(c["state"])
        net.eval()
        torch.onnx.export(net, torch.zeros(1, c["n_in"]), os.path.join(out, nm), input_names=["x"], output_names=["o"],
                          dynamic_axes={"x": {0: "n"}, "o": {0: "n"}}, opset_version=17, dynamo=False)
        nets.append(net)
    with np.load(copula) as c:
        C = c["C"]
    extra = {} if ck.get("rep_sd") is None else dict(rep_sd=np.asarray(ck["rep_sd"], np.float32))   # RK2c: global_forecast reads it
    np.savez(os.path.join(out, "tables.npz"), xm=ck["xm"], xs=ck["xs"], ys=ck["ys"], C=C, **extra)
    r = dict(np.load(rows_path))
    rng = np.random.default_rng(0)
    i = np.sort(rng.choice(len(r["fc"]), min(n_check, len(r["fc"])), replace=False))
    X = ((mf.inputs(subset(r, i)) - ck["xm"]) / ck["xs"]).astype(np.float32)
    diff = 0.0
    if mix is not None:
        import shutil
        np.savez(os.path.join(out, "tables_q.npz"), xm=q["xm"], xs=q["xs"], ys=q["ys"])
        np.save(os.path.join(out, "mix_w.npy"), w)
        shutil.copyfile(mix["clim"], os.path.join(out, "clim.npz"))
    Xs = [X] * len(names) + ([] if mix is None else [((mf.inputs(subset(r, i), clim=clim_tab) - q["xm"]) / q["xs"]).astype(np.float32)])
    for net, nm, X in zip(nets, names + ["corrector_q.onnx"] * len(qs), Xs):
        with torch.no_grad():
            ot = net(torch.as_tensor(X)).numpy()
        oo = ort.InferenceSession(os.path.join(out, nm), providers=["CPUExecutionProvider"]).run(None, {"x": X})[0]
        diff = max(diff, float(np.abs(ot - oo).max()))
    h = hashlib.sha256()
    with open(rows_path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    man = dict(version=version, years={k: list(v) for k, v in ck["years"].items()}, lead_h=[0, 240],
               variables=["u", "v", "T", "RH"], heights_m=[int(x) for x in HEIGHTS], extra=["t2m", "sp", "rh2m"],
               input="deterministic IFS (HRES archive / Open-Meteo ecmwf_ifs025), 13 levels -> levels_to_store -> "
                     "global_store.profiles, grid orography surface; inputs = modeF_global.inputs (no members, no clim)",
               net=dict(n_in=int(ck["n_in"]), width=int(ck["width"]), depth=int(ck["depth"]), cosine=bool(ck.get("cosine")),
                        dropout=float(ck.get("dropout", 0.0)), wd=float(ck.get("wd", 1e-4))),
               val_crps_std=float(ck["val_crps"]), rows=os.path.basename(rows_path), rows_sha256=h.hexdigest(),
               copula=os.path.relpath(copula), onnx_vs_torch_maxabs=diff)
    if ck.get("conv"):
        man["net"]["conv"] = int(ck["conv"])
    if bool(r.get("fix_rh", False)):   # freeze 2026-12-12: rows on the fix_rh RH convention -> the runtime builds d2m the same way
        man["rh"] = "fix_rh"
    if members:
        man["members"] = names[1:]
        man["ensemble"] = "moment-matched Gaussian over corrector.onnx + members: mu = mean mu_i, sd^2 = mean sd_i^2 + var mu_i (0nt)"
    if mix is not None:
        man["mix"] = dict(arms=names + ["corrector_q.onnx"], q="corrector_q.onnx", q_tables="tables_q.npz", clim="clim.npz",
                          clim_last=int(clim_tab["last"]), weights="mix_w.npy", **({} if lead_hi is None else dict(lead_hi=lead_hi.tolist())),
                          draw="D5 mixture per column (modeF_global.mix_draw) of the arms' Gaussians (+ rep_sd), copula normals (0nu / 0nx)")
    with open(os.path.join(out, "manifest.json"), "w") as fh:   # audit S2-14: closed handle
        json.dump(man, fh, indent=1)
    g = dict(status="pending", note="gate not decided yet") if gates is None else json.load(open(gates))
    g["onnx_vs_torch_maxabs"] = diff
    g["onnx_parity_ok"] = diff <= 1e-4
    if diff > 1e-4:
        g["status"] = "fail"
    with open(os.path.join(out, "gates.json"), "w") as fh:
        json.dump(g, fh, indent=1)
    return man, g


def _export_main(argv=None):
    import argparse
    import torch
    ap = argparse.ArgumentParser(prog="modeF_global_eval export")
    ap.add_argument("--model", required=True)
    ap.add_argument("--copula", required=True, help="copula.npz from an eval run (train-year correlation)")
    ap.add_argument("--rows", required=True, help="rows file the model was trained on (hash + parity rows)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--gates", help="gates.json with the gate decision (default: status pending)")
    ap.add_argument("--version", default="modeF_v1")
    g = ap.parse_args(argv)
    ck = mf.load_ck(g.model)
    man, gt = export(ck, g.copula, g.rows, g.out, g.gates, g.version)
    print(f"wrote {g.out}: onnx vs torch max |diff| {man['onnx_vs_torch_maxabs']:.2e}, gate status {gt['status']}")


if __name__ == "__main__":
    import sys
    if sys.argv[1:2] == ["export"]:
        _export_main(sys.argv[2:])
    else:
        main()
