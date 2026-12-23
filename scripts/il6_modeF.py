"""IL-73: train and evaluate mode F (HRES forecast -> distribution of the 44-height profile). Train starts 2016-2019 (2020 early-stopping validation), range map 2021,
TEST 2022 (the archive ends 2023-01, so 2024-25 is not available). Needs data/modeF/<year>.npz from scripts/il6_build.py.

    PYTHONPATH=. python scripts/il6_modeF.py [--steps 3000] [--device cpu] [--retrain]

Methods per lead (1, 3, 5, 7 days): raw HRES profile (one value), HRES + empirical error pool of the same lead, residual network (raw), network + range map,
and a short-record climatology (2016-2020 truth rows of the same season and altitude). Reports CRPS, skill vs that climatology, MAE of the median, 99 % coverage,
PIT distance, per lead and variable x band.
"""
import argparse
import os

import numpy as np
import pandas as pd
import torch

from tempest.calibrate import pit_recal as PR
from tempest.calibrate import spread
from tempest.forecast import modeF as F
from tempest.forecast import modeP as P
from tempest.generator.sample import Sampler
from tempest.generator.train import train
from tempest.scoring import metrics_ext as M
from tempest.scoring.score import coverage90, crps_ensemble

ap = argparse.ArgumentParser()
ap.add_argument("--steps", type=int, default=3000)
ap.add_argument("--width", type=int, default=256)
ap.add_argument("--depth", type=int, default=3)
ap.add_argument("--members", type=int, default=2)
ap.add_argument("--device", default="cpu")
ap.add_argument("--m", type=int, default=199)
ap.add_argument("--rows", type=int, default=8000)
ap.add_argument("--out", default="models/modeF.pt")
ap.add_argument("--retrain", action="store_true")
ap.add_argument("--wd", type=float, default=1e-4)
ap.add_argument("--lr", type=float, default=1e-3)
ap.add_argument("--coarse", type=int, default=1, help="use every k-th height of the forecast profile as network input")
ap.add_argument("--noise-dim", type=int, default=16)
ap.add_argument("--ens", action="store_true", help="L14: append the 24 IFS-ensemble features (rows from scripts/il14_ens_rows.py, field `ens`) to the network input; off = HRES only")
ap.add_argument("--ens-cols", choices=("all", "spread", "mean"), default="all", help="IL-195: with --ens, which of the 24 ensemble features to use (columns alternate mean, sd); default all = as before")
ap.add_argument("--ens-mask", type=float, default=0.0, help="N4 (New_Plan 10.4): with --ens, zero the ensemble inputs on this share of TRAINING rows and append an 'ensemble present' bit (1 = present); 0 = off (as before)")
ap.add_argument("--ens-absent", action="store_true", help="N4: evaluate an --ens-mask network as if the feed were missing (ensemble inputs 0, bit 0); range map and tables get the suffix _noens, the network is reused")
ap.add_argument("--bootstrap", type=int, default=0, help="IL-87: date-block bootstrap of the PIT distance (resample whole forecast start dates N times); 0 = off (as before)")
ap.add_argument("--seed", type=int, default=0, help="torch seed of the training (network init and noise); the row subsets do not change")
ap.add_argument("--fit-years", type=int, default=4, help="N3 step 0 (New_Plan 10.4): train on the last N years before the 2020 validation year (1-4); 4 = 2016-19 + 2020, as before")
ap.add_argument("--levels13", action="store_true", help="N2 step 0 (New_Plan 10.4): forecast-profile input only at the heights nearest the 13 pressure levels of the world HRES store (standard-atmosphere height minus the rows' median ground height) plus the 10 m / 2 m surface level (u10, v10, t2m are in the store), in place of --coarse")
ap.add_argument("--no-place", action="store_true", help="N2 step 0: lat and lon inputs set to 0 (the world model has no place input)")
ap.add_argument("--place-clim", action="store_true", help="N2 modification C (New_Plan 10.4): append 12 climate descriptors of the row's grid point (mean truth at the lowest and the middle height, sd at the lowest, 4 variables; from fit-year rows <= 2020 only); use with --no-place; off = as before")
ap.add_argument("--fit-rows-dir", default="", help="N2 full run (New_Plan 10.4): fit the network on these rows (2016-19 train, 2020 validation; e.g. data/modeF_world) instead of --rows-dir; range map, test and the pool / ridge / Schaake templates stay on --rows-dir. Empty = as before")
ap.add_argument("--save-rows", action="store_true", help="N2: also write <out>_rows.npz: per test row lead bin, valid day and mean CRPS over the 16 variable x band cells of 'network + PIT recal + range map + Schaake shuffle' (for paired day-block intervals); off = as before")
ap.add_argument("--fit-only", action="store_true", help="N6 (New_Plan 10.4): stop after the network fit (no range map, no evaluation: those peak at 14-17 GB RAM); off = as before")
ap.add_argument("--init", default="", help="N2: start the network from this saved .pt (fine-tune, with its normalisation); empty = fresh start (as before)")
ap.add_argument("--all-leads", action="store_true", help="N5 full run (New_Plan 10.4): keep rows beyond 7.5 d as lead bin 9 and score leads 1 / 3 / 5 / 7 / 9; the network is still fit on leads <= 7.5 d unless --fit-beyond. Off = as before")
ap.add_argument("--fit-beyond", action="store_true", help="N5: with --all-leads, fit the network on all leads plus 10 %% climate-anchor rows (forecast = a random same-season truth profile, lead 15 d)")
ap.add_argument("--nest", action="store_true", help="SIGMA stage 3 NEST (New_Plan 14.3): with --sigma, lead day d uses the first k_d of --width hidden units, k_d = width x (4 - 3 x (s_d - s_min) / (s_max - s_min)) / 4 rounded to quarters, s_d = mean SIGMA s / climate spread of that day (small noise -> all units, largest -> a quarter); off = as before")
ap.add_argument("--noise-t-dims", type=int, default=0, help="AV30 (Gemini idea 1): the first N of --noise-dim noise numbers are Student-t with --noise-t-nu (unit variance; model noise_t), for heavier tails; 0 = Gaussian, as before")
ap.add_argument("--noise-t-nu", type=float, default=4.0)
ap.add_argument("--sigma", action="store_true", help="SIGMA stage 2 (New_Plan 14.3): with --all-leads, fit on all leads with the target (truth - base) / s, base = climate + beta x forecast anomaly, beta and s tabled per lead day (tempest/forecast/sigma.py, from the fit rows); members = base + s x network. Off = as before")
ap.add_argument("--rows-dir", default="data/modeF", help="F-V2: per-year rows (data/modeF_v2 or data/modeF_v2_denver from scripts/il6_build_v2.py); leads are grouped to 1 / 3 / 5 / 7 d by modeF.lead_bin, beyond 7.5 d dropped")
ap.add_argument("--save-members", default="", help="UR1 / UR2 (New_Plan 17): also write this .npz with the test rows' members of 'network + PIT recal + range map + Schaake shuffle' (row median float32 + deviations float16), truth, lead bin, lead days and valid day, for the tail table (tempest/forecast/tailcal.py); empty = off (as before)")
ap.add_argument("--save-cell-rows", action="store_true", help="UR15 (New_Plan 17): with --save-rows, also keep each test row's CRPS of the 16 variable x band cells (crps16) so a verdict can leave a band out; off = the rows file as before")
ap.add_argument("--stem-suffix", default="", help="New_Plan 17: appended to the output stem (e.g. _mem), so a re-score never overwrites an earlier run's files; empty = as before")
ap.add_argument("--test-file", default="", help="UR15 (New_Plan 17): score an EXISTING network on the rows of this .npz (same fields as a rows-dir year file) instead of --test-year; range map as for --test-year 2022 (fit on 2021); outputs get _tf<file stem>; empty = off")
ap.add_argument("--sigma-ens-scale", action="store_true", help="UR2 stage 5 (New_Plan 17): with --sigma, scale s per row by the IFS-ensemble spread (rows need the `ens` field, e.g. data/modeF_ens): factor = ens sd / its fit-row median for that lead day, held to 0.8-1.5 (tempest/forecast/sigma.py); the ensemble never enters the network input; off = as before")
ap.add_argument("--test-year", type=int, choices=(2021, 2022), default=2022, help="AV1 (New_Plan 13.1): 2021 = score on 2021 with the range map fit on 2022 (a year no network saw in fit or step choice); outputs get the suffix _t2021, so the 2022 tables stay. Default 2022 = as before")
a = ap.parse_args()
rng = np.random.default_rng(0)
torch.manual_seed(a.seed)                                                      # F-V2: --seed for a second training seed (default 0 = as before; the evaluation rows stay the same)
yrs = {y: dict(np.load(f"{a.rows_dir}/{y}.npz")) for y in range(2016, 2023)}
for y, d_ in yrs.items():                                                    # F-V2: lead groups (identity for the old whole-day rows)
    d_["lead_bin"] = F.lead_bin(d_["lead_days"])
    if a.all_leads:                                                          # N5: beyond 7.5 d kept as bin 9
        d_["lead_bin"] = np.where(d_["lead_bin"] == 0, 9, d_["lead_bin"])
    yrs[y] = {k: v[d_["lead_bin"] > 0] for k, v in d_.items()}
cat = lambda ys: {k: np.concatenate([yrs[y][k] for y in ys]) for k in yrs[2016]}
assert 1 <= a.fit_years <= 4, "--fit-years 1-4"
tr, cal, te = cat(range(2020 - a.fit_years, 2021)), cat([2021 if a.test_year == 2022 else 2022]), cat([a.test_year])
if a.test_file:                                                              # UR15: external test rows (no training); default off = as before
    assert a.test_year == 2022, "--test-file replaces --test-year (range map on 2021)"
    _tf = dict(np.load(a.test_file))
    _tf["lead_bin"] = F.lead_bin(_tf["lead_days"])
    if a.all_leads:
        _tf["lead_bin"] = np.where(_tf["lead_bin"] == 0, 9, _tf["lead_bin"])
    te = {k: _tf[k][_tf["lead_bin"] > 0] for k in yrs[2016] if k in _tf}
    _need = {"obs", "hres", "lead_days", "lead_bin", "year", "doy", "z_sfc", "lat", "lon", "valid", "valid_utc_hour"} | ({"ens"} if a.ens or a.sigma_ens_scale else set())
    assert _need <= set(te), f"--test-file lacks fields {sorted(_need - set(te))}"
    assert np.asarray(te["year"]).min() >= 2023 and np.asarray(te["year"]).max() <= 2025, "--test-file rows must be 2023-2025 (never 2026, never the fit years)"
    _top = int(np.asarray(te["year"]).max())                                  # V3 s1.07: 2024-25 are locked test years
    if _top >= 2024 and os.environ.get("TEMPEST_FINAL_GLOBAL") != "1":
        raise SystemExit(f"--test-file rows reach {_top}: 2024-25 are locked (DEV is 2022-23)")
assert a.all_leads or not a.fit_beyond, "--fit-beyond needs --all-leads"
assert not a.sigma or (a.all_leads and not a.fit_beyond), "--sigma needs --all-leads, without --fit-beyond"
assert not a.sigma_ens_scale or (a.sigma and not a.ens), "--sigma-ens-scale needs --sigma and no --ens (the ensemble scales s, it is not a network input)"
LEADS = (1, 3, 5, 7, 9) if a.all_leads else (1, 3, 5, 7)
def sub(d, n):
    """random subset of rows; ONE index for all arrays (drawing a new index per array once misaligned forecast and truth)"""
    i = np.sort(rng.choice(len(d['obs']), min(n, len(d['obs'])), replace=False))
    return {k: v[i] for k, v in d.items()}

cal, te = sub(cal, a.rows), sub(te, a.rows)
if a.levels13 or a.no_place:                                                    # N2 step 0: both off = as before
    _z13 = np.array([111, 762, 1457, 3012, 4206, 5574, 7185, 9164, 10363, 11784, 13608, 16180, 20576.0])   # 1000 ... 50 hPa, standard atmosphere, m above sea level
    _agl = _z13 - float(np.median(tr["z_sfc"]))                                   # z_sfc is in m in the row files (NM/TX 1244, Denver 1872)
    _h13 = np.unique([0] + [int(np.argmin(np.abs(np.asarray(F.HEIGHTS) - h))) for h in _agl if h > 0])   # + the 10 m / 2 m level: the world store has u10, v10, t2m
    print(f"N2 step 0 input: levels13 {a.levels13} (height indices {_h13.tolist()}), no-place {a.no_place}", flush=True)
    _cm = F.cond_matrix

    def _cond13(d, coarse=1):
        c = _cm(d, 1 if a.levels13 else coarse)
        if a.levels13:
            hr = d["hres"]
            c = np.concatenate([c[:, :6], hr[:, :, _h13].reshape(len(hr), -1).astype(np.float32)], 1)
        if a.no_place:
            c[:, :2] = 0.0
        return c
    F.cond_matrix = _cond13
if a.place_clim:                                                               # N2 modification C: off = as before
    _clim, _cm2 = {}, F.cond_matrix
    _pkey = lambda d: np.round(d["lat"] * 1e5).astype(np.int64) * 10**9 + np.round(d["lon"] * 1e5).astype(np.int64)

    def _clim_add(d):
        """per grid point: mean truth at the lowest and the middle height and sd at the lowest (4 variables each)"""
        assert d["year"].max() <= 2020, "climate descriptors only from the fit years"
        k, inv = np.unique(_pkey(d), return_inverse=True)
        o = d["obs"].astype(np.float64)
        t = np.zeros((len(k), 12))
        np.add.at(t, inv, np.concatenate([o[:, :, 0], o[:, :, F.NH // 2], o[:, :, 0] ** 2], 1))
        t /= np.bincount(inv)[:, None]
        t[:, 8:] = np.sqrt(np.maximum(t[:, 8:] - t[:, :4] ** 2, 0))
        _clim.update(zip(k.tolist(), t.astype(np.float32)))

    _clim_add(tr)                                                              # shortcut: a box point has only ~20 fit rows, so its descriptors are noisy; build them from the full truth store if C passes
    F.cond_matrix = lambda d, coarse=1: np.concatenate([_cm2(d, coarse), np.stack([_clim[k] for k in _pkey(d).tolist()])], 1)
ENS_COLS = {"all": slice(None), "spread": slice(1, None, 2), "mean": slice(0, None, 2)}[a.ens_cols]                  # IL-195: columns alternate (mean, sd); default all 24
cmat = (lambda d: np.concatenate([F.cond_matrix(d, a.coarse), d["ens"].astype(np.float32)[:, ENS_COLS]], 1)) if a.ens else (lambda d: F.cond_matrix(d, a.coarse))   # L14: + 24 IFS-ensemble features
if a.ens_mask > 0:                                                             # N4: one network for both cases; own rng so every other draw stays as before
    assert a.ens, "--ens-mask needs --ens"
    _absent_tr = np.random.default_rng(1000 + a.seed).random(len(tr["obs"])) < a.ens_mask

    def cmat(d):
        absent = _absent_tr if d is tr else np.full(len(d["obs"]), a.ens_absent)
        e = np.where(absent[:, None], 0.0, d["ens"].astype(np.float32)[:, ENS_COLS]).astype(np.float32)
        return np.concatenate([F.cond_matrix(d, a.coarse), e, (~absent).astype(np.float32)[:, None]], 1)
assert a.ens_mask > 0 or not a.ens_absent, "--ens-absent needs an --ens-mask network"
STEM = a.out.rsplit(".", 1)[0] + ("_noens" if a.ens_absent else "") + a.stem_suffix + ("" if a.test_year == 2022 else f"_t{a.test_year}") + (f"_tf{os.path.splitext(os.path.basename(a.test_file))[0]}" if a.test_file else "")
print(f"rows: train {len(tr['obs']):,}  range map {len(cal['obs']):,}  test {len(te['obs']):,}", flush=True)
assert a.test_year == 2022 or (os.path.exists(a.out) and not a.retrain), "--test-year 2021 scores an existing network only (no training)"
assert not a.test_file or (os.path.exists(a.out) and not a.retrain), "--test-file scores an existing network only (no training)"
if a.sigma:                                                                    # SIGMA: tables from the fit rows; rebuilt the same way for a re-score
    from tempest.forecast import sigma as SG
    _sg = SG.fit(tr, ens_scale=a.sigma_ens_scale)
    print(f"SIGMA: beta at lead day 1 / 5 / 10 (mean over columns) {_sg['beta'][[0, 4, 9]].mean(1).round(2).tolist()}", flush=True)
assert not a.nest or a.sigma, "--nest needs --sigma"
if a.retrain or not os.path.exists(a.out):
    cfg = dict(width=a.width, depth=a.depth, noise_dim=a.noise_dim, m=4, batch=1024, steps=a.steps, eval_every=125, patience=6, val_years=1, lr=a.lr, weight_decay=a.wd, es_weight=0.1,
               step_weight=0.0, linear_features=[], seed=a.seed, **({"nest_widths": SG.nest_widths(_sg, a.width)} if a.nest else {}), **({"noise_t_dims": a.noise_t_dims, "noise_t_nu": a.noise_t_nu} if a.noise_t_dims else {}))   # 2026-11-10: train() seeds from cfg['seed'] (torch.manual_seed alone did nothing)
    fit = tr if a.fit_beyond or a.sigma or not a.all_leads else {k: v[tr["lead_bin"] != 9] for k, v in tr.items()}   # N5 binned arm: as shipped, leads <= 7.5 d
    if a.fit_beyond:                                                           # N5: climate anchors; own rng so every other draw stays as before
        _ar = np.random.default_rng(500 + a.seed)
        _i = _ar.choice(len(tr["obs"]), len(tr["obs"]) // 10, replace=False)
        _o = np.argsort(tr["doy"], kind="stable")
        _ds = tr["doy"][_o]
        _lo, _hi = np.searchsorted(_ds, tr["doy"][_i] - 20), np.searchsorted(_ds, tr["doy"][_i] + 20, "right")   # shortcut: no wrap at the year end (late Dec / early Jan get a one-sided window); fine for a 10 % anchor share
        _j = _o[_lo + (_ar.random(len(_i)) * (_hi - _lo)).astype(int)]
        anc = {k: v[_i].copy() for k, v in tr.items()}
        anc["hres"], anc["lead_days"] = tr["obs"][_j].astype(anc["hres"].dtype), np.full(len(_i), 15.0, anc["lead_days"].dtype)
        fit = {k: np.concatenate([tr[k], anc[k]]) for k in tr}
        print(f"N5: fit on all leads + {len(_i):,} climate-anchor rows", flush=True)
    _sgf = _sg if a.sigma else None
    if a.fit_rows_dir:
        _fy = [dict(np.load(f"{a.fit_rows_dir}/{y}.npz")) for y in range(2016, 2021)]
        _keep = (lambda d_: (d_["lead_days"] > 0) & (d_["lead_days"] <= 10)) if a.sigma else (lambda d_: F.lead_bin(d_["lead_days"]) > 0)   # UR2 stage 3: SIGMA keeps every lead to 10 d
        _fy = [{k: v[_keep(d_)] for k, v in d_.items()} for d_ in _fy]
        fit = {k: np.concatenate([d_[k] for d_ in _fy]) for k in ("year", "lat", "lon", "z_sfc", "doy", "lead_days", "hres", "obs") + (("valid", "valid_utc_hour") if a.sigma else ())}
        if a.place_clim:
            _clim_add(fit)
        if a.sigma:                                                            # UR2 stage 3: the world network learns the world's SIGMA target; evaluation uses the box tables (_sg)
            _sgf = SG.fit(fit)
            if a.nest:
                cfg["nest_widths"] = SG.nest_widths(_sgf, a.width)
            print(f"UR2 stage 3: SIGMA tables from the {len(fit['obs']):,} world fit rows (beta at lead day 1 / 5 / 10: {_sgf['beta'][[0, 4, 9]].mean(1).round(2).tolist()}); box tables for evaluation", flush=True)
        print(f"N2: network fit on {a.fit_rows_dir}: {len(fit['obs']):,} rows", flush=True)
    if a.init:
        cfg["init"] = a.init
        if a.nest:                                                             # UR2: a fine-tune keeps the start network's nested widths (units stay with the leads they learned)
            _ick = torch.load(a.init, map_location="cpu", weights_only=True)
            _ick = _ick["members"][0] if "members" in _ick else _ick
            _nw = _ick.get("model_kw", {}).get("nest", {}).get("widths")
            if _nw:
                cfg["nest_widths"] = [int(w) for w in _nw]
                print(f"NEST widths from the start network: {cfg['nest_widths']}", flush=True)
    train(cmat(fit), SG.target(_sgf, fit) if a.sigma else F.residual(fit), fit["year"], cfg, out=a.out, device=a.device, meta=dict(cond_names=F.COND_NAMES), members=a.members)
    if a.fit_only:
        raise SystemExit(0)
net = Sampler(torch.load(a.out, map_location="cpu", weights_only=True), device=a.device)
m = a.m


def draw_net(d):
    c = cmat(d)
    out = np.empty((len(c), m, F.D), np.float32)
    for i in range(0, len(c), 500):
        out[i:i + 500] = net(np.repeat(c[i:i + 500], m, 0)).reshape(len(c[i:i + 500]), m, -1)
    return F.to_physical(d["hres"].reshape(len(c), -1), SG.to_residual(_sg, d, out) if a.sigma else out)


# alignment guard: forecast error must grow with lead time, otherwise forecast and truth are not the same cases
_e = np.abs(te["obs"] - te["hres"]).mean((1, 2))
_m = [_e[te["lead_bin"] == L].mean() for L in (1, 7)]
assert _m[0] < _m[1], f"raw forecast error does not grow with lead ({_m}): arrays misaligned?"
truth_cal, truth = cal["obs"].reshape(len(cal["obs"]), -1), te["obs"].reshape(len(te["obs"]), -1)
table = P.fit_calibration(draw_net(cal), truth_cal, rng)
np.savez(STEM + ".calib.npz", **table)
x_net = draw_net(te)
x_cal = spread.apply(table, x_net, clip=False)
# full PIT recalibration (IL-85) before the range map
xc_raw = draw_net(cal)
tab_p = PR.fit(xc_raw, truth_cal, P.groups(), rng)
table_p = P.fit_calibration(PR.apply(tab_p, xc_raw), truth_cal, rng)
x_pit = spread.apply(table_p, PR.apply(tab_p, x_net), clip=False)
hres = te["hres"].reshape(len(truth), -1)
res_tr = (tr["obs"] - tr["hres"]).reshape(len(tr["obs"]), -1)
pool = np.empty((len(truth), m, F.D), np.float32)
for i in range(len(truth)):
    ok = np.flatnonzero(tr["lead_bin"] == te["lead_bin"][i])
    pool[i] = hres[i] + res_tr[rng.choice(ok, m)]
x_pool = F.to_physical(hres, pool - hres[:, None])
# linear (ridge) per lead + error pool of its own residuals
lin = np.empty((len(truth), m, F.D), np.float32)
h_tr = tr["hres"].reshape(len(tr["obs"]), -1)
for L in LEADS:
    ktr, kte = tr["lead_bin"] == L, te["lead_bin"] == L
    mu, sd = h_tr[ktr].mean(0), h_tr[ktr].std(0) + 1e-6
    Z = np.concatenate([(h_tr[ktr] - mu) / sd, np.ones((ktr.sum(), 1))], 1)
    W = np.linalg.solve(Z.T @ Z + 200.0 * np.eye(Z.shape[1]), Z.T @ tr["obs"].reshape(len(tr["obs"]), -1)[ktr])
    fit_tr = Z @ W
    res_L = tr["obs"].reshape(len(tr["obs"]), -1)[ktr] - fit_tr
    Zt = np.concatenate([(hres[kte] - mu) / sd, np.ones((kte.sum(), 1))], 1)
    pred = Zt @ W
    idxs = np.flatnonzero(kte)
    for j, i in enumerate(idxs):
        lin[i] = pred[j] + res_L[rng.choice(len(res_L), m)]
lin = F.to_physical(np.zeros((len(truth), F.D), np.float32), lin)
x_pit_shuf = None
# Schaake shuffle (IL-82): keep the network's marginals per column, take the dependence (ranks across the draws, by height and variable) from real forecast-error profiles
res_draw = x_pool - hres[:, None]                                    # real error profiles of the same lead (clip effects of RH are negligible here)
ranks = np.argsort(np.argsort(res_draw, axis=1), axis=1)
x_shuf = np.take_along_axis(np.sort(x_cal, axis=1), ranks, axis=1)
x_pit_shuf = np.take_along_axis(np.sort(x_pit, axis=1), ranks, axis=1)
if a.save_members:                                                             # UR1 / UR2: members of the final method for the tail table; nothing else changes
    _med = np.empty((x_pit_shuf.shape[0], x_pit_shuf.shape[2]), np.float32)
    _dev = np.empty(x_pit_shuf.shape, np.float16)
    for _i in range(0, len(_med), 500):                                        # in chunks: no full-size temporary on top of the evaluation's peak
        _med[_i:_i + 500] = np.median(x_pit_shuf[_i:_i + 500], 1)
        _dev[_i:_i + 500] = x_pit_shuf[_i:_i + 500] - _med[_i:_i + 500, None]
    np.savez(a.save_members, med=_med, dev=_dev, truth=truth.astype(np.float32), lead=te["lead_bin"], lead_days=te["lead_days"],
             day=te["valid"].astype("datetime64[D]").astype(np.int64), method="network + PIT recal + range map + Schaake shuffle", stem=STEM)
    print(f"members saved: {a.save_members} ({x_pit_shuf.shape[0]:,} rows x {x_pit_shuf.shape[1]} members x {x_pit_shuf.shape[2]} columns)", flush=True)
clim = np.empty_like(x_pool)
tro = tr["obs"].reshape(len(tr["obs"]), -1)
for i in range(len(truth)):
    dd = np.abs(((tr["doy"] - te["doy"][i] + 183) % 366) - 183)
    ok = np.flatnonzero((dd <= 20) & (np.abs(tr["z_sfc"] - te["z_sfc"][i]) < 250))
    clim[i] = tro[rng.choice(ok if len(ok) > 30 else np.arange(len(tro)), m)]
blend = np.where(rng.random((len(truth), m, 1)) < 0.5, x_shuf, lin).astype(np.float32)           # IL-80: 50/50 mixture of the network (shuffled) and the ridge predictive samples
def _mix(wn, wr, _wp=None):                                                                    # loop 2 H2: network / ridge / HRES+error-pool mixture weights (same for all leads)
    u = rng.random((len(truth), m, 1))
    return np.where(u < wn, x_shuf, np.where(u < wn + wr, lin, x_pool)).astype(np.float32)
H2 = {f"H2 mix net {wn:.2f} ridge {wr:.2f} pool {1 - wn - wr:.2f}": _mix(wn, wr, 1 - wn - wr) for wn, wr in ((0.75, 0.25), (0.25, 0.75), (0.34, 0.33), (0.4, 0.4), (0.5, 0.25))}
methods = {**H2, "blend: network + shuffle / ridge 50:50": blend, "climatology (2016-20 pool)": clim, "raw HRES profile": np.repeat(hres[:, None], 2, 1), "HRES + error pool": x_pool, "ridge + error pool": lin, "network + range map + Schaake shuffle": x_shuf, "network + PIT recal + range map": x_pit, "network + PIT recal + range map + Schaake shuffle": x_pit_shuf, "network (raw)": x_net, "network + range map": x_cal}
bands = P.names()
masks = np.stack([s for _, _, s in bands], 1).astype(float)
masks /= masks.sum(0)
rows = []
for name, x in methods.items():
    crps = crps_ensemble(x, truth) @ masks
    if a.save_rows and name == "network + PIT recal + range map + Schaake shuffle":
        _x = dict(lead_days=te["lead_days"], crps_clim=(crps_ensemble(clim, truth) @ masks).mean(1)) if a.all_leads else {}   # N5: extra fields only with --all-leads
        _x.update({"crps16": crps.astype(np.float32)} if a.save_cell_rows else {})            # UR15: per-cell scores, opt-in
        np.savez(STEM + "_rows.npz", lead=te["lead_bin"], day=te["valid"].astype("datetime64[D]").astype(np.int64), crps=crps.mean(1), **_x)
    mae = np.abs(np.median(x, 1) - truth) @ masks
    cov = (coverage90(x, truth, 0.99).astype(float) @ masks) if x.shape[1] > 2 else np.full((len(truth), len(bands)), np.nan)
    tv = M.pit_tv(M.pit_values(x, truth, rng)) if x.shape[1] > 2 else np.full(truth.shape[1], np.nan)
    for L in LEADS:
        k = te["lead_bin"] == L
        for b, (v, band, sel) in enumerate(bands):
            rows.append(dict(method=name, lead=L, var=v, band=band, crps=crps[k, b].mean(), mae=mae[k, b].mean(), cov99=cov[k, b].mean(), pit_tv=np.nan))
t = pd.DataFrame(rows)
t.to_csv(STEM + "_eval.csv", index=False)
pv = t.groupby(["method", "lead"])[["crps", "mae"]].mean().unstack("lead")
base = pv.loc["climatology (2016-20 pool)", "crps"]
print("mean CRPS over 16 variable x band cells, by lead (days)")
print(pv["crps"].round(3).to_string())
print("CRPS skill vs the short-record climatology")
print((1 - pv["crps"] / base).round(3).to_string())
print("MAE of the median")
print(pv["mae"].round(3).to_string())
cv = t[t.method.isin([*H2, "HRES + error pool", "ridge + error pool", "network (raw)", "network + range map", "blend: network + shuffle / ridge 50:50"])].groupby(["method", "lead"]).cov99.apply(lambda c: (c - 0.99).abs().mean()).unstack("lead")
print("mean |cov99 - 0.99|")
print(cv.round(4).to_string())
print("skill vs climatology by variable (network + range map), lead 1 / 3 / 5 / 7")
sk = t[t.method == "network + range map"].groupby(["var", "lead"]).crps.mean().unstack("lead") / t[t.method.str.startswith("climatology")].groupby(["var", "lead"]).crps.mean().unstack("lead")
print((1 - sk).round(3).to_string())

# ---- shape metrics (MAIN TARGET) per lead for the probabilistic methods
try:
    from tempest.profiles.to_heights import PROFILE as _PROF
    levels = np.array([0.1, 0.25, 0.5, 0.75, 0.8, 0.9, 0.95, 0.99])
    srows = []
    for name in (*H2, "blend: network + shuffle / ridge 50:50", "network + range map", "network + range map + Schaake shuffle", "network + PIT recal + range map + Schaake shuffle", "ridge + error pool", "HRES + error pool"):
        x = methods[name]
        for L in LEADS:
            k = te["lead_bin"] == L
            xs, ys = x[k], truth[k]
            pit = M.pit_values(xs, ys, rng)
            tv = M.pit_tv(pit).mean()
            tv_lo = tv_hi = np.nan
            if a.bootstrap:                                                  # IL-87: whole forecast start dates resampled (errors on the same date are clustered: a member-as-truth floor alone is too optimistic)
                day = (te["year"][k].astype(np.int64) * 1000 + te["init_day"][k].astype(np.int64))
                ud = np.unique(day)
                idx_by = {d_: np.flatnonzero(day == d_) for d_ in ud}
                brng = np.random.default_rng(87)
                bs = [M.pit_tv(pit[np.concatenate([idx_by[d_] for d_ in brng.choice(ud, len(ud))])]).mean() for _ in range(a.bootstrap)]
                tv_lo, tv_hi = np.quantile(bs, [0.05, 0.95])
            floor = M.pit_tv(M.pit_values(xs[:, 1:], xs[:, 0], rng)).mean()      # same statistic for a perfectly calibrated forecast (a member as pseudo-truth): the noise floor of this test set
            cov = np.abs(M.coverage_levels(pit) - levels[:, None]).mean()
            vc = [M.vertical_corr_error(xs, ys, np.arange(i * F.NH, (i + 1) * F.NH), rng=rng) for i in range(len(_PROF))]
            mom = M.standardized_moments(xs, ys)
            srows.append(dict(method=name, lead=L, pit_tv=tv, pit_tv_lo90=tv_lo, pit_tv_hi90=tv_hi, pit_floor=floor, cov_level_err=cov, vcorr_u=vc[0], vcorr_v=vc[1], vcorr_T=vc[2], vcorr_RH=vc[3],
                              skew_diff=np.abs(mom[:, 0] - mom[:, 1]).mean(), kurt_diff=np.abs(mom[:, 2] - mom[:, 3]).mean()))
    st = pd.DataFrame(srows)
    st.to_csv(STEM + "_shape.csv", index=False)
    with pd.option_context("display.width", 200, "display.float_format", "{:.3f}".format):
        print("shape metrics on the test rows (goals: PIT distance <= 0.02, level error <= 0.008, vertical corr error <= 0.05, skew <= 0.15, kurt <= 0.4)")
        print(st.to_string(index=False))
except Exception as e:  # noqa: BLE001
    print("shape block failed:", repr(e))
