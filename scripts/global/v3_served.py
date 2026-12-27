"""Shared helpers of the Tier 0 checks (mr.06, .07, .08, .11, .14, s1.226): draw the served tool on balloon cases of 2019-21, score two
draws of the same cases against each other, and write the result file the queue's digest reads. Reads years up to 2021 only."""
import glob, json, os, sys, time

import numpy as np
import pandas as pd

sys.path[:0] = [".", "scripts/global"]
VARS = ("u", "v", "T"); M = 100          # the 2019-21 truth file holds no humidity
BANDS = {"0-1 km": (0, 1000), "1-5 km": (1000.01, 5000), "5-12 km": (5000.01, 12000), "12-18 km": (12000.01, 18000)}


def years_ok(y0, y1, last=2021):
    if not 1950 <= y0 <= y1 <= last:
        raise SystemExit(f"--years {y0} {y1}: this check reads data up to {last} only")


def crps(x, y):
    """x (n, m, k) members, y (n, k) -> (n, k), NaN where the truth is missing"""
    import earthgram_global as EG
    return EG.crps(x, y)


def b5(frac=1.0, years=(2019, 2021)):
    """2019-21 balloon cases and truth -> (cases, {var: (n, 44)}, heights); frac < 1: a fixed random part, for the smoke"""
    import earthgram_global as EG
    import rebuild_bench as RB
    fc, ft = RB.case_files("b5"); c = pd.read_csv(fc); z = np.load(ft)
    if list(z["case"]) != c.case.tolist() or not c.year.between(2019, 2021).all():
        raise SystemExit("b5 cases: truth order or years are not 2019-21")
    k = c.year.between(*years).to_numpy() & (np.random.default_rng(1).random(len(c)) < frac)
    return c[k].reset_index(drop=True), {v: z[v].astype(float)[k] for v in VARS}, np.asarray(EG.heights(), float)


def nets(arms, frac=1.0, years=(2019, 2021)):
    """bare nets on the 2019-21 balloon cases -> (cases, truth {var: (n, 44)}, heights, [{var: (n, m, 44)} per arm]); post-steps in a bench refused"""
    import rebuild_bench as RB
    from v3_screen_score import POST_TAG
    if [q for q in arms if POST_TAG.search(q)] or [q for q in arms if not q.startswith("b5_")]:
        raise SystemExit(f"{arms}: only bare nets on the 2019-21 cases (b5_*) are read here")
    c, y, H = b5(1., years); X = []; k = np.random.default_rng(1).random(len(c)) < frac
    for n in arms:
        x = RB.load_model(n, pd.read_csv(RB.case_files("b5")[0])); q = x["u"].shape[0]; full = b5_rows(years)
        if q != len(full):
            raise SystemExit(f"{n}: {q} cases, not the 2019-21 set")
        X.append({v: x[v][full][k].astype(float) for v in VARS})
    return c[k].reset_index(drop=True), {v: y[v][k] for v in VARS}, H, X


def b5_rows(years):
    import rebuild_bench as RB
    return pd.read_csv(RB.case_files("b5")[0]).year.between(*years).to_numpy()


def far(lat, lon, la, lo, km=200.):
    """True where a point (lat, lon arrays) is more than km from the place (la, lo)"""
    p, q = np.radians(np.asarray(lat, float)), np.radians(la); d = np.sin((p - q) / 2) ** 2 + np.cos(p) * np.cos(q) * np.sin(np.radians(np.asarray(lon, float) - lo) / 2) ** 2
    return 6371. * 2 * np.arcsin(np.sqrt(np.clip(d, 0, 1))) > km


def ri_excess(x, y, H):
    """summed |log(member share / balloon share)| of layers with Ri < .25 and < 1 in five height bands, 1-18 km (rule 1 of s1.207; 0 = perfect)"""
    from v3_s1207_pair_judge import ri_shares
    a, b = (ri_shares(np.stack([d[v] for v in VARS], -2), H) for d in (x, y))
    return float(sum(abs(np.log(max(a[k], 1e-2) / max(b[k], 1e-2))) for k in b))


def mean_cells(ds):
    """[{cell: (n,)} per seed] -> their mean per case"""
    return {k: np.mean([d[k] for d in ds], 0) for k in ds[0]}


def draw(ga, c, seed=0, change=None, keyed=False):
    """the served climate set on every case -> {var: (n, 100, 44)}. seed: case i takes seed + i, so two draws with one seed are paired;
    keyed: the seed goes through api._run_seed as in the package. change(x, info): applied to the raw rows."""
    import tempest_arknet.api as A
    from tempest.scoring.score import physical_names
    names = physical_names(); import earthgram_global as EG
    col = {v: [names.index(f"{v}_{int(h)}") for h in EG.heights()] for v in VARS}; out = {v: np.empty((len(c), M, len(col[v])), np.float32) for v in VARS}
    was = A.KEYED_RANDOM; A.KEYED_RANDOM = bool(keyed)
    try:
        for i, r in enumerate(c.itertuples()):
            s = A._run_seed(seed if keyed else seed + i, r.lat, r.lon, pd.Timestamp(r.time_utc))
            x, info = ga.sample(r.lat, r.lon, r.time_utc, 199, seed=s, elevation=float(r.elev), **({"keyed": True} if keyed else {}))
            x = x if change is None else change(x, info)
            for v in VARS:
                out[v][i] = x[:M, col[v]]
    finally:
        A.KEYED_RANDOM = was
    return out


def cells(x, y, H, bands=BANDS):
    """per-case CRPS {'u 0-1 km': (n,)} for each variable, and for wind speed when u and v are there"""
    x, y = dict(x), dict(y)
    if "u" in x and "v" in x:
        x["speed"], y["speed"] = np.hypot(x["u"], x["v"]), np.hypot(y["u"], y["v"])
    out = {}
    for v in x:
        c = crps(x[v], y[v])
        for b, (lo, hi) in bands.items():
            q = c[:, (H >= lo) & (H <= hi)]; n = np.isfinite(q).sum(1)
            out[f"{v} {b}"] = np.where(n > 0, np.nansum(q, 1) / np.maximum(n, 1), np.nan)
    return out


def change(a, b, groups):
    """per-case score arrays of the default (a) and the option (b) -> [change %, low, high], % of a's mean, station bootstrap"""
    import earthgram_global as EG
    a, b = np.asarray(a, float), np.asarray(b, float); k = np.isfinite(a + b)
    if not k.any():
        return [float("nan")] * 3
    return [float(v) for v in EG.boot(100 * (b[k] - a[k]) / a[k].mean(), np.asarray(groups)[k], np.random.default_rng(3))]


def balloon_files(seed=0):
    """balloon station files in a fixed random order, locked places left out -> yields (station, lat, lon, elev, open npz)"""
    from tempest.geo.holdout import locked_mask
    fs = sorted(glob.glob("data/igra_heights/*.npz")); np.random.default_rng(seed).shuffle(fs)
    for f in fs:
        with np.load(f) as z:
            if not z.files or not len(z["lat"]):
                continue
            la, lo, el = (float(z[n][-1]) for n in ("lat", "lon", "elev"))
            if not np.isfinite(la + lo + el) or bool(np.ravel(locked_mask(np.array([la]), np.array([lo])))[0]):
                continue
            yield os.path.basename(f)[:-4], la, lo, el, z


def finish(out, row, ok, why, cells_, smoke, t0, **more):
    """one result file; a smoke never gives a verdict on the row"""
    word = "PASS" if ok else "FAIL"
    d = dict(row=row, verdict=("SMOKE" if smoke else word), would_be=word, why=why, smoke=bool(smoke), cells=cells_, seconds=round(time.time() - t0, 1), **more)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    if os.path.exists(out):
        raise SystemExit(f"{out} exists: never overwritten")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(d, f, indent=1, default=float)
    print(f"{'SMOKE, rule would give ' if smoke else 'VERDICT '}{word}: {why}\n-> {out} ({d['seconds']:.0f} s)", flush=True)
    return d
