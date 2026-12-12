"""Climatology blend (GLOBAL_PLAN §7 idea 3): move each member toward the local climatology at its rank,
x' = (1 - w) x + w Q_clim(rank). Q_clim: Gaussian quantiles of the 2 deg climatology table (tempest.geo.clim_global,
training years only), i.e. what a query anywhere gets in G5. The weight is one rule per band (variable x height band) on
r = DI / thr (the query's dissimilarity index over the AOA threshold):  w = floor inside the AOA, rising linearly to 1 at
r = end. (A per-bin curve with w = 0 inside the AOA was tried first: 27 of 247 bands below 0; one rule per variable 23;
per band 19, and 22 vs 24 when fitted on 2024 and scored on 2025. The 2 deg table beats the raw model on winds almost
everywhere, so a floor inside the AOA is part of the fit.)

    python -m tempest.scoring.clim_blend aoa  --data D.npz --fold F --out A.npz      # AOA of the fold model's training rows
    python -m tempest.scoring.score ... --blend-dump OUT.npz --blend-aoa A.npz --clim-table T.npz   # per-row CRPS at w = 0..1
    python -m tempest.scoring.clim_blend fit  --dumps a.npz b.npz ... --out DIR       # held-out rule + skill (fold_skill.csv)
    python -m tempest.scoring.clim_blend diag --dumps a.npz b.npz ... --out DIR       # bias / spread / station offset (diag.csv)

The fit is honest: the rule used on a fold is fitted on the other folds' rows minus every station of that fold (Koppen
and continent folds share stations); curve.npz is fitted on all of them (the one G5 would ship). Dumps without station
coordinates (the first trial) fall back to the other folds of the same partition. CPU only, reuses the G4 fold models.
"""
import argparse
import os

import numpy as np
import pandas as pd

W_GRID = np.linspace(0.0, 1.0, 11)
FLOORS = np.round(W_GRID[:9], 1)                # w inside the AOA: 0 .. 0.8
ENDS = (1.5, 2.0, 3.0)               # r at which w reaches 1
LAPSE = -0.0065                      # K / m


def fold_aoa(path, fold, rows=20000, seed=0):
    """AOA of the rows the fold model was trained on (row_group != fold, 1991-2023), CV folds = the other groups."""
    from tempest.generator.train import load_npz
    from tempest.scoring.spatial import aoa_fit
    d = load_npz(path)
    rg, yr = np.asarray(d["row_group"]), np.asarray(d["year"])
    k = np.flatnonzero((rg != fold) & (yr >= 1991) & (yr <= 2023))
    k = np.sort(np.random.default_rng(seed).choice(k, min(rows, len(k)), replace=False))
    f = aoa_fit(np.asarray(d["cond"][k]), rg[k])
    f.pop("di_cv")
    return f, d["cond_names"]


def table_quantiles(tab, sp0, oro_g, lat, lon, elev, times, m):
    """(N,) rows -> (N, m, 179) sorted physical quantiles of N(mu, sd) from the table at levels (i + 0.5) / m.
    The table blends 4 neighbours at their own heights: sp is moved to the row's height through sp0 (as
    build_global.sfc_inputs) and t2m / T below 10 km by a standard lapse rate over (row elevation - table elevation).
    shortcut: one lapse rate for every place and season, upgrade to a fitted lapse if the blend is kept in G5."""
    from scipy.stats import norm
    from tempest.generator.sample import clip_ranges, standard_pressure
    from tempest.geo.clim_global import _bilinear, predict
    from tempest.profiles.to_heights import HEIGHTS, PROFILE
    mu, sd = (x.astype(np.float64) for x in predict(tab, lat, lon, times))
    n = len(HEIGHTS)
    mu[:, -2] += standard_pressure(elev) - _bilinear(tab, sp0, lat, lon)
    dz = (np.asarray(elev, float) - _bilinear(tab, oro_g, lat, lon))[:, None]
    tcols = np.r_[PROFILE.index("T") * n + np.flatnonzero(np.asarray(HEIGHTS) < 10000), n * len(PROFILE)]
    mu[:, tcols] += LAPSE * dz
    z = norm.ppf((np.arange(m) + 0.5) / m)
    return clip_ranges((mu[:, None] + z[None, :, None] * sd[:, None]).astype(np.float32))


def grids(tab, store=None):
    """sp0 (standard pressure) and orography of the store points through the table's gridding."""
    from tempest.generator.build_global import sp0_grid
    from tempest.geo import global_store as gs
    from tempest.geo.clim_global import to_grid
    from tempest.geo.statics import statics
    pts = gs.points(store or gs.STORE)
    oro = statics(pts["lat"], pts["lon"])["oro_m"]
    g = to_grid(pts["lat"], pts["lon"], oro, float(tab["lat"][1] - tab["lat"][0]))[2]
    return sp0_grid(tab, pts["lat"], pts["lon"], oro), g


def band_matrix(masks):
    """[(var, band, mask (D,))] -> (D, B) column weights: band mean = crps (n, D) @ M."""
    M = np.stack([s.astype(np.float64) for _, _, s in masks], 1)
    return M / M.sum(0)


def blend_crps(x, q, y, M, w_grid=W_GRID, chunk=256):
    """x (N, m, D) members, q (N, m, D) sorted clim quantiles, y (N, D) truth -> (W, N, B) band-mean fair CRPS of
    the rank blend (1 - w) x + w Q(rank) for each w. Sorting x per column first is the same blend (a convex mix of two
    sorted columns stays sorted), so the fair spread term is linear in w."""
    N, m, _ = x.shape
    i = (2 * np.arange(1, m + 1) - m - 1)[None, :, None] / max(m * (m - 1), 1)
    out = np.empty((len(w_grid), N, M.shape[1]))
    for a in range(0, N, chunk):
        xs, qs, yy = np.sort(x[a:a + chunk], 1).astype(np.float64), q[a:a + chunk].astype(np.float64), y[a:a + chunk, None].astype(np.float64)
        sx, sq = (i * xs).sum(1), (i * qs).sum(1)
        for k, w in enumerate(w_grid):
            out[k, a:a + chunk] = (np.abs((1 - w) * xs + w * qs - yy).mean(1) - ((1 - w) * sx + w * sq)) @ M
    return out


def blend(x, q, w):
    """x (N, m, D) members, q (N, m, D) sorted quantiles, w (N, D) -> rank-preserving blend (what G5 would apply)."""
    r = np.argsort(np.argsort(x, 1), 1)
    return (1 - w[:, None]) * x + w[:, None] * np.take_along_axis(q, r, 1)


def rule_w(r, floor, end):
    """(N,) DI / thr -> (N,) weight: floor at or inside the AOA (r <= 1), linear to 1 at r = end."""
    return np.clip(floor + (1 - floor) * (np.asarray(r, float) - 1) / (end - 1), floor, 1.0)


def _crps_at(d, w, j):
    """per-row CRPS of band j at weight w (N,), snapped to the dumped grid."""
    k = np.abs(np.asarray(w)[:, None] - W_GRID).argmin(-1)
    return d["crps"][k, np.arange(len(k)), j]


def fit_rule(parts, var):
    """parts [(dump, row mask)], var (B,) key per band column (fit: the band label) -> {key: (floor, end)} of least total CRPS over the parts."""
    grid = [(float(fl), float(e)) for fl in FLOORS for e in ENDS]                     # ties keep the smaller floor / earlier end
    cost = np.zeros((len(grid), len(var)))
    for d, rows in parts:
        r, c = d["r"][rows], d["crps"][:, rows]
        for g, (fl, e) in enumerate(grid):
            k = np.abs(rule_w(r, fl, e)[:, None] - W_GRID).argmin(-1)
            cost[g] += c[k, np.arange(len(k))].sum(0)
    var = np.asarray(var)
    return {v: grid[int(cost[:, var == v].sum(1).argmin())] for v in dict.fromkeys(var.tolist())}


def weights(rule, r, var):
    """rule {key: (floor, end)}, r (N,), var (B,) key per column -> (N, B) weights (G5: one row per query, columns by band)."""
    return np.stack([rule_w(r, *rule[v]) for v in var], 1)


def _station(d):
    # blueprint item 26: x 1000 let (lat, lon) and (lat + 0.001, lon - 1) collide (15 pairs among the 7,483 store points; none among IGRA stations);
    # x 1e6 keeps lon (< 360) below one lat step, so the key is exact. Keys are rebuilt from the dumps each run, nothing stored.
    return np.round(d["lat"].astype(np.float64), 3) * 1e6 + np.round(d["lon"].astype(np.float64) % 360, 3) % 360   # audit AUD-109: -0.0001 -> 360.0 would split the key


def _load(dumps):
    return [dict(np.load(p, allow_pickle=False)) for p in dumps]


def fit(dumps):
    """Held-out rule per fold -> (per fold x band DataFrame, rule fitted on all folds, band labels)."""
    D = _load(dumps)
    labels = [f"{v}|{b}" for v, b in zip(D[0]["var"], D[0]["band"])]
    kind = [str(d["fold"]).rstrip("0123456789") for d in D]
    coords = all("lat" in d for d in D)
    rows = []
    for f, d in enumerate(D):
        if coords:   # every other fold's rows except this fold's stations (Koppen and continent folds share stations)
            st = set(_station(d).tolist())
            parts = [(e, ~np.isin(_station(e), list(st))) for g, e in enumerate(D) if g != f]
        else:        # first-trial dumps have no coordinates: the other folds of the same partition (disjoint stations)
            parts = [(e, slice(None)) for g, e in enumerate(D) if g != f and kind[g] == kind[f]]
        if sum(len(e["r"][m_]) for e, m_ in parts) == 0:
            raise SystemExit(f"fit: no rows to fit {d['fold']}'s rule on")
        rule = fit_rule(parts, labels)   # per band: one floor per variable hurt T aloft and sp, where the table is weak (2024->2025 check: 22 vs 24 bands < 0)
        W = weights(rule, d["r"], labels)
        cc, ct = d["crps_clim"].mean(0), d["crps"][-1].mean(0)
        for j, lab in enumerate(labels):
            v, b = lab.split("|")
            cb_ = _crps_at(d, W[:, j], j).mean()
            rows.append(dict(fold=str(d["fold"]), var=v, band=b, skill_off=1 - d["crps"][0, :, j].mean() / cc[j],
                             skill_blend=1 - cb_ / cc[j], skill_table=1 - ct[j] / cc[j],
                             blend_vs_table=1 - cb_ / ct[j], off_vs_table=1 - d["crps"][0, :, j].mean() / ct[j],
                             floor=rule[lab][0], end=rule[lab][1], w_mean=float(W[:, j].mean()), outside=float((d["r"] > 1).mean())))
    rule = fit_rule([(e, slice(None)) for e in D], labels)
    return pd.DataFrame(rows), rule, labels


def diag(dumps):
    """Per fold x band: is a failing band an offset (bias, fixed per station, tied to the elevation mismatch) or spread?"""
    rows = []
    for d in _load(dumps):
        if "err_model" not in d:
            raise SystemExit(f"{d['fold']}: dump has no diagnostics (made before they were added): rerun score --blend-dump")
        st = _station(d)
        _, inv = np.unique(st, return_inverse=True)
        cnt = np.bincount(inv)
        cc = d["crps_clim"].mean(0)
        for j, (v, b) in enumerate(zip(d["var"], d["band"])):
            e = d["err_model"][:, j].astype(np.float64)
            sm = np.bincount(inv, e) / cnt                                         # station-mean error
            rmse = np.sqrt((e ** 2).mean())
            dz = d["dz"].astype(np.float64)
            rows.append(dict(fold=str(d["fold"]), var=str(v), band=str(b), skill_off=1 - d["crps"][0, :, j].mean() / cc[j],
                             bias_model=e.mean(), bias_clim=float(d["err_clim"][:, j].mean()), bias_table=float(d["err_table"][:, j].mean()),
                             rmse_model=rmse, sd_model=float(d["sd_model"][:, j].mean()),
                             spread_ratio=float(d["sd_model"][:, j].mean()) / max(rmse, 1e-12),   # ~1 calibrated, < 1 too narrow
                             station_share=float((cnt * (sm - e.mean()) ** 2).sum() / max(((e - e.mean()) ** 2).sum(), 1e-12)),  # share of error variance that is a fixed per-station offset
                             corr_dz=float(np.corrcoef(e, dz)[0, 1]) if e.std() > 0 and dz.std() > 0 else np.nan,
                             n_stations=len(cnt)))
    return pd.DataFrame(rows)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    a1 = sp.add_parser("aoa", help="AOA of one fold model's training rows")
    a1.add_argument("--data", required=True)
    a1.add_argument("--fold", type=int, required=True)
    a1.add_argument("--rows", type=int, default=20000)
    a1.add_argument("--out", required=True)
    for name, h in (("fit", "held-out blend rule + skill (fold_skill.csv, curve.npz)"), ("diag", "bias / spread / station offset (diag.csv)")):
        p = sp.add_parser(name, help=h)
        p.add_argument("--dumps", nargs="+", required=True)
        p.add_argument("--out", required=True, help="directory")
    a = ap.parse_args()
    fmt = pd.option_context("display.width", 250, "display.max_rows", 400, "display.float_format", "{:.3f}".format)
    if a.cmd == "aoa":
        f, names = fold_aoa(a.data, a.fold, a.rows)
        os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
        with open(a.out, "wb") as fh:
            np.savez(fh, **{q: np.asarray(x, np.float32) for q, x in f.items()}, cond_names=names)
        print(f"wrote {a.out}: fold {a.fold}, DI threshold {f['thr']:.3f}")
    elif a.cmd == "diag":
        os.makedirs(a.out, exist_ok=True)
        t = diag(a.dumps)
        t.to_csv(os.path.join(a.out, "diag.csv"), index=False)
        with fmt:
            print(t[t.skill_off < 0].to_string(index=False))
    else:
        if len(a.dumps) < 2:
            raise SystemExit("fit needs at least 2 dumps (the rule for a fold comes from the others)")
        os.makedirs(a.out, exist_ok=True)
        t, rule, labels = fit(a.dumps)
        t.to_csv(os.path.join(a.out, "fold_skill.csv"), index=False)
        np.savez(os.path.join(a.out, "curve.npz"), bands=np.array(labels), floor=np.array([rule[l][0] for l in labels]),
                 end=np.array([rule[l][1] for l in labels]))   # one (floor, end) per band label "var|band"
        with fmt:
            print(t.sort_values("skill_blend").groupby("fold").head(3).to_string(index=False))
            print("\nshipped rule (all folds):", rule)
        print(f"\nbands below 0 vs station climatology: blend {int((t.skill_blend < 0).sum())} (off {int((t.skill_off < 0).sum())}); "
              f"vs the table: blend {int((t.blend_vs_table < 0).sum())} (off {int((t.off_vs_table < 0).sum())}); "
              f"mean skill blend {t.skill_blend.mean():.4f} (off {t.skill_off.mean():.4f}) over {t.fold.nunique()} folds")


if __name__ == "__main__":
    main()
