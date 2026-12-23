"""Diagnostic (DEV 2022-23, nothing adopted): per score cell the fair CRPS of model / station climatology / H3a analog, the spread and mean parts
of the misfit, seed (epistemic) variance, and fixed-weight or b5-fitted (2019-21) shrinkage to station climatology.
Run from the repo root: PYTHONPATH=. python docs/ideas/deep_research_2026-12-21/scripts_ceiling_analysis/bench_decomp.py"""
import os, sys
import numpy as np, pandas as pd
sys.path[:0] = [os.getcwd(), os.path.join(os.getcwd(), "scripts", "global")]
import earthgram_global as EG
R = "data/kit/rebuild/"; H = EG.heights(); V = EG.VARS
BAND = {b: (H >= lo) & (H < hi) for b, lo, hi in EG.BANDS}


def fair(x, y):
    """fair CRPS (n, D); unbiased in the member count for iid members."""
    e = np.sort(x, 1); k = np.isfinite(e).sum(1); i = np.arange(1, e.shape[1] + 1)[None, :, None]
    w = np.where(i <= k[:, None], 2 * i - k[:, None] - 1, 0); kk = np.maximum(k, 2)
    out = np.nansum(np.abs(e - y[:, None]), 1) / kk - (w * np.nan_to_num(e)).sum(1) / (kk * (kk - 1.0))
    return np.where(np.isfinite(y) & (k >= 10), out, np.nan)


def get(f, sel, v):
    with np.load(R + f + ".npz") as z:
        return z[v][sel].astype(np.float32)


if __name__ == "__main__":
    rng = np.random.default_rng(0)
    g = rng.normal(size=(20000, 20, 1)); t = rng.normal(size=(20000, 1))
    assert abs(fair(g, t).mean() * np.sqrt(np.pi) - 1) < 0.02                                    # sigma / sqrt(pi)
    assert abs(fair(1.25 * g, t).mean() / fair(g, t).mean() - (np.sqrt(2 + 2 * 1.25 ** 2) - 1.25)) < 0.01   # wrong-spread law

    c = pd.read_csv(R + "dev_cases.csv"); dev = c.year.isin([2022, 2023]).to_numpy(); st = c.station.to_numpy()[dev]
    b = pd.read_csv(R + "b5_cases.csv"); b5 = (b.year <= 2021).to_numpy()
    FIN = "lr4nf4k_msw3a_lqm70s50_sshigh_uv"
    rows = []
    for v in V:
        y = get("dev_truth", dev, v).astype(float); yb = get("b5_truth", b5, v).astype(float)
        X = {k: get(f, dev, v) for k, f in dict(model=FIN, clim="dev_clim", analog="h3a_analog_k100").items()}
        mu = {k: np.nanmean(x, 1) for k, x in X.items()}
        ok = np.all([np.isfinite(y)] + [np.isfinite(m) for m in mu.values()], 0); y[~ok] = np.nan
        seeds = np.stack([np.nanmean(get(f"gxs_lr4nf4k_s{s}", dev, v), 1) for s in (100, 200, 300)])
        C = {k: fair(x, y) for k, x in X.items()}
        for w in (15, 30, 50):
            C[f"pool{w}"] = fair(np.concatenate([X["model"][:, :100 - w], X["clim"][:, :w]], 1), y)
        C["ana50"] = fair(np.concatenate([X["model"][:, :50], X["analog"][:, :50]], 1), y)
        dm = X["model"] - mu["model"][:, None]
        sc = {s: fair(mu["model"][:, None] + s * dm, y) for s in (.8, .9, 1.1, 1.2, 1.3, 1.4)}
        mb, cb = np.nanmean(get("b5_lr4nf4k_msw3a", b5, v), 1), np.nanmean(get("b5_clim", b5, v), 1)
        s2 = np.nanvar(X["model"], 1, ddof=1)
        flat = fair(mu["model"][:, None] + np.sqrt(np.nanmean(s2, 0)[None] / s2)[:, None] * dm, y)   # same spread for every case
        for bn, j in BAND.items():
            m = lambda a: float(np.nanmean(np.nanmean(a[:, j], 1)))
            pb, qb = (yb - cb)[:, j].ravel(), (mb - cb)[:, j].ravel(); f = np.isfinite(pb + qb)
            slope = float(pb[f] @ qb[f] / (qb[f] @ qb[f]))                       # fitted on 2019-21 only
            a_, q_ = (y - mu["clim"])[:, j], (mu["model"] - mu["clim"])[:, j]; o = np.isfinite(a_ + q_)
            sd_dev = float((a_[o] @ q_[o]) / (q_[o] @ q_[o]))
            shr = X["model"] + ((np.clip(slope, 0, 1) - 1) * (mu["model"] - mu["clim"]))[:, None]
            base = m(C["model"]); d = lambda a: 100 * (m(a) / base - 1)
            nn = lambda a: m(np.where(ok, a, np.nan))
            sp2 = nn(s2); vs = nn(seeds.var(0, ddof=1)) - sp2 / 100              # minus the 100-member sampling noise
            per = np.nanmean((C["analog"] - C["model"])[:, j], 1); bo = EG.boot(per, st, np.random.default_rng(0))
            best = min(sc, key=lambda s: m(sc[s]))
            rows.append(dict(cell=f"{v} {bn}", crps=base, clim=d(C["clim"]), analog=d(C["analog"]), an_lo=100 * bo[1] / base, an_hi=100 * bo[2] / base,
                pool15=d(C["pool15"]), pool30=d(C["pool30"]), pool50=d(C["pool50"]), ana50=d(C["ana50"]), slope_b5=slope, slope_dev=sd_dev,
                shrink=d(fair(shr, y)), R2_clim=1 - m((y - mu["model"]) ** 2) / m((y - mu["clim"]) ** 2),
                ratio=np.sqrt(m((y - mu["model"]) ** 2) / (sp2 * 1.01)), best_s=best if m(sc[best]) < base else 1.0, spread_gain=min(0, d(sc[best])),
                seedvar_half=50 * vs / sp2, flat_spread=d(flat), bias2_half=50 * nn(np.nanmean(y - mu["model"], 0)[None] ** 2) / sp2))
    pd.set_option("display.width", 280); pd.set_option("display.max_columns", 50)
    print(pd.DataFrame(rows).round(2).to_string(index=False))
