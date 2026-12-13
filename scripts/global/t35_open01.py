"""T35 / OPEN-01: global mode F vs an emulated Earth-GRAM 2026 `UseForecast` (forecast mean + GRAM's climatological perturbations).

    python scripts/global/t35_open01.py [--per-lead 150] [--jobs 2]

GRAM 2026 with a forecast swaps its mean for the forecast's and keeps its climatological SDs (MASTER_PLAN OPEN-01). Emulated here as
  GRAM-UF = HRES profile + (GRAM 2016 member - GRAM ensemble mean), 100 members, GRAM run at the same place / time,
which favours GRAM a little (HRES is a better mean than the GFS that GRAM 2026 reads).
Rows: 2021 (mode F's validation year; 2022 is its once-only test year and is not touched) from data/train/mfg_rows_p300.npz,
`--per-lead` seeded rows at each of the leads 24 / 72 / 120 / 240 h. Truth: the ERA5 store profile (heights above grid ground);
GRAM runs at grid orography + H, so both sides use the same heights.
Arms: F = mode F (100 Gaussian draws per column, like the ensembles), UF = GRAM-UF, G = GRAM 2016 alone (climate), B1 = raw HRES
point (|error|). CRPS per u / v / T column, mean over a height band, 15-deg cell-block bootstrap of F - UF.
GRAM output is cached in data/kit/rebuild/t35_gram.npz (never overwritten; reused when its rows match).
"""
import argparse
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import earthgram_global as EG  # noqa: E402  (adds new_plan_kit to sys.path)
from tempest.forecast import modeF_global as mf  # noqa: E402
from tempest.forecast import modeF_global_eval as ev  # noqa: E402

ROWS = "data/train/mfg_rows_p300.npz"
MODEL = "results/MF_global/v4p300_do01.pt"
OUT = os.path.join(ROOT, "data", "kit", "rebuild")
LEADS = (24, 72, 120, 240)


def pick(z, per_lead, seed=0):
    y, lead = z["year"][:], z["lead_h"][:]
    rng = np.random.default_rng(seed)
    k = np.concatenate([np.sort(rng.choice(np.flatnonzero((y == 2021) & (lead == L)), per_lead, replace=False)) for L in LEADS])
    assert (y[k] == 2021).all()
    return {n: np.asarray(z[n][k]) for n in ("fc", "obs", "lead_h", "valid", "lat", "lon", "oro")}


def gram(r, jobs):
    from b9_earthgram_run import COLS, run_case
    f = os.path.join(OUT, "t35_gram.npz")
    key = np.stack([r["lat"], r["lon"], r["valid"].astype("datetime64[h]").astype(np.int64)], 1)
    if os.path.exists(f):
        z = np.load(f)
        assert np.array_equal(z["key"], key), f"{f} is for other rows: never overwritten, move it first"
        return {v: z[v] for v in EG.VARS}
    H = EG.heights(); j = {k: i for i, k in enumerate(COLS)}
    work = os.path.join(ROOT, "data", "earthgram", "runs", "t35_open01"); os.makedirs(work, exist_ok=True)
    rows = [SimpleNamespace(lat=float(r["lat"][i]), lon=float(r["lon"][i]), time_utc=str(pd.Timestamp(r["valid"][i])))
            for i in range(len(r["lat"]))]
    with ThreadPoolExecutor(jobs) as ex:
        res = list(ex.map(lambda i: run_case(i, rows[i], float(r["oro"][i]) + H, "ncep", EG.M, work), range(len(rows))))
    out = {v: np.stack([A[..., j[k]] for A in res]).astype(np.float32) for v, k in (("u", "EWpert"), ("v", "NSpert"), ("T", "Tpert"))}
    np.savez_compressed(f, key=key, **out)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--per-lead", type=int, default=150)
    ap.add_argument("--jobs", type=int, default=2)
    a = ap.parse_args()
    import torch
    r = pick(np.load(os.path.join(ROOT, ROWS), mmap_mode="r"), a.per_lead)
    ck = torch.load(os.path.join(ROOT, MODEL), weights_only=False)
    assert not ck["clim"]
    mu, sd = mf.predict(ck, mf.inputs(r))
    G = gram(r, a.jobs)
    rng = np.random.default_rng(1)
    H = EG.heights(); cells = ev.meta(r)["cell"]
    lines = [f"### T35 / OPEN-01: mode F vs GRAM-UseForecast emulation (HRES mean + GRAM 2016 perturbations) - ERA5 2021, "
             f"{a.per_lead} rows per lead, M = {EG.M}",
             "CRPS (m/s, K); F-UF = mode F vs GRAM-UF, % with a 15-deg cell-block 95 % interval; * = interval excludes 0", ""]
    lines.append(f"{'lead':>5} {'var':>3} {'band':>8} {'F':>7} {'UF':>7} {'G':>7} {'B1':>7}  {'F vs UF':>24}  {'cov90 F':>7} {'cov90 UF':>8}")
    for L in LEADS:
        m = r["lead_h"] == L
        for v in EG.VARS:
            c = ev.var_cols(v)
            y, fc = r["obs"][m][:, c], r["fc"][m][:, c]
            F = fc[:, None] + mu[m][:, c][:, None] + sd[m][:, c][:, None] * rng.standard_normal((m.sum(), EG.M, len(H)))
            g = G[v][m]
            assert np.isfinite(g).all(), "GRAM gave NaN"
            UF = fc[:, None] + (g - g.mean(1, keepdims=True))
            s = {k: ev.crps_ens(x, y) for k, x in (("F", F), ("UF", UF), ("G", g))}
            s["B1"] = np.abs(y - fc)
            hit = {k: (np.percentile(x, 5, 1) <= y) & (y <= np.percentile(x, 95, 1)) for k, x in (("F", F), ("UF", UF))}
            for name, lo, hi in EG.BANDS:
                b = (H >= lo) & (H < hi)
                cov = {k: hit[k][:, b].mean() for k in hit}   # audit AUD-031: per band, not all heights
                d = {k: s[k][:, b].mean(1) for k in s}
                mean, l95, h95 = ev.boot_diff(d["F"] - d["UF"], cells[m], rng)
                rel = 100 / d["UF"].mean()
                star = "*" if (h95 < 0 or l95 > 0) else " "
                lines.append(f"{L:>5} {v:>3} {name:>8} {d['F'].mean():7.3f} {d['UF'].mean():7.3f} {d['G'].mean():7.3f} {d['B1'].mean():7.3f}  "
                             f"{mean * rel:+6.1f}% [{l95 * rel:+6.1f},{h95 * rel:+6.1f}]{star}  {cov['F']:7.3f} {cov['UF']:8.3f}")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
