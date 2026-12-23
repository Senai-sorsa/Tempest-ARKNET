"""V3 recipe post-processing at runtime (opt-in, 2026-12-21; nothing imports it by default, so default products are unchanged).
The bench recipe (V3_SPRINT_PLAN GX23 + GX25b) was only in bench scripts; this applies the same steps to member arrays from a runtime:
  1. mean-swap: the K-seed ensemble mean + the first seed's member deviations (v3_pool_recal.meanswap);
  2. lapse map: member T(200 m) - T(10 m) quantile-mapped to sondes per class, w 0.7, split 0.5 (v3_lapse_map.apply, fitted table);
  3. SimSchaake high on u / v only: members reordered at 10-18 km by M analog b5 sonde profiles (v3_simschaake.shuffle).
The fitted pieces come from <= 2021 data only (b5 = 2019-21): the lapse table data/kit/v3/e0/lqm_<base>.npz written by
v3_lapse_map.py, and the analog bank written by fit_bank(). The lapse map and SimSchaake numerics are imported from scripts/global;
mean-swap is re-written on arrays (v3_pool_recal.meanswap works on files), and _test() pins all three to the bench file. shortcut: imports from scripts/global, as stack_atmosphere does; move into tempest/ at freeze.

    from tempest.output import v3_post as VP
    out = VP.apply([seed1, seed2, seed3], cases, VP.lapse_table(path), VP.load_bank(path))   # each seed {u|v|T: (n, M, 44)}
    python -m tempest.output.v3_post --test      # rebuilds the adopted bench file lr4nf4k_msw3a_lqm70s50_sshigh_uv.npz and compares"""
import os, sys
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [p for p in (os.path.join(ROOT, "scripts", "global"),) if p not in sys.path]
import v3_lapse_map as LM, v3_simschaake as SS   # noqa: E402

VARS = ("u", "v", "T")
KIT = os.path.join(ROOT, "data", "kit", "rebuild")


def heights():
    from tempest.output.stack_atmosphere import HEIGHTS
    return np.asarray(HEIGHTS, float)


def meanswap(seeds):
    """[{v: (n, M, L)}] K seeds -> K-seed member mean + seeds[0]'s deviations (dtype of seeds[0])."""
    r = {}
    for v in VARS:
        mu = np.mean([s[v].astype(float).mean(1) for s in seeds], 0)
        a = seeds[0][v].astype(float)
        r[v] = (mu[:, None] + a - a.mean(1, keepdims=True)).astype(seeds[0][v].dtype)
    return r


def lapse_table(path):
    """data/kit/v3/e0/lqm_<base>.npz -> {class: (qm, qs)}."""
    z = np.load(path)
    assert np.allclose(z["P"], LM.P), "lapse table quantile grid differs"
    cls = z["cls"] if "cls" in z.files else np.arange(len(z["qm"]))   # tables written before s1.94a hold classes 0..3 in order
    return {int(j): (z["qm"][i], z["qs"][i]) for i, j in enumerate(cls)}


def fit_bank(featbase, out):
    """Write the SimSchaake analog bank from the b5 set (2019-21): sonde templates (NaN levels filled along height; every
    profile with >= 2 finite levels per variable, so burst-truncated sondes get a constant top, as in v3_simschaake), their standardised features = member mean of b5_<featbase>. Never overwrites."""
    import pandas as pd
    assert not os.path.exists(out), f"{out} exists (new name needed)"
    H = heights()
    cb = pd.read_csv(os.path.join(KIT, "b5_cases.csv")); assert cb.year.max() <= 2021
    yb = np.load(os.path.join(KIT, "b5_truth.npz")); zb = np.load(os.path.join(KIT, f"b5_{featbase}.npz"))
    assert list(yb["case"]) == list(zb["case"]) == cb.case.tolist()
    T = {v: SS.fill_h(yb[v].astype(float), H) for v in VARS}
    ok = np.all([np.isfinite(T[v]).all(1) for v in VARS], 0)
    mb = np.concatenate([np.nanmean(zb[v], 1) for v in VARS], 1)
    mu, sd = mb.mean(0), mb.std(0) + 1e-6
    np.savez_compressed(out, feat=mb[ok], mu=mu, sd=sd, **{f"t_{v}": T[v][ok] for v in VARS})


def load_bank(path):
    with np.load(path) as z:   # closed, so a TemporaryDirectory bank can be removed on Windows
        return {k: z[k] for k in z.files}


def simschaake(X, bank, vars=("u", "v"), zone="high"):
    """members {v: (n, M, L)} -> copy with vars reordered in the zone by the M nearest bank templates (by the members' own mean)."""
    H = heights(); lo, hi, za = SS.ZONES[zone]
    lev = np.flatnonzero((H >= lo) & (H <= hi)); anchor = None if za is None else int(np.flatnonzero(H == za)[0])
    M = X["u"].shape[1]
    mq = np.concatenate([np.nanmean(X[v], 1) for v in VARS], 1)
    nb = SS.neighbours((mq - bank["mu"]) / bank["sd"], (bank["feat"] - bank["mu"]) / bank["sd"], M)
    res = {v: X[v].astype(float).copy() for v in VARS}
    for i in range(len(mq)):
        for v in vars:
            x = res[v][i]
            if np.isfinite(x[:, lev]).all() and np.isfinite(mq[i]).all():   # a NaN feature gives arbitrary neighbours: leave the case
                res[v][i] = SS.shuffle(x, bank[f"t_{v}"][nb[i]], lev, anchor)
    return {v: res[v].astype(X[v].dtype) for v in VARS}


def apply(seeds, cases, table, bank, w=0.7, split=0.5, ss_vars=("u", "v")):
    """The V3 recipe: mean-swap -> lapse map (T) -> SimSchaake high on ss_vars. cases: DataFrame lat, lon, time_utc (one row per case)."""
    X = meanswap(seeds)
    k = LM.classes(cases, by_lat=max(table) > 3)   # a --lat table (classes 0..11) needs the latitude classes, else 0..3 get the tropics map
    assert set(np.unique(k)) <= set(table), f"classes {sorted(set(np.unique(k)) - set(table))} not in the lapse table"
    T2 = LM.apply(X["T"].astype(float), heights(), k, table, w, None, split)
    X = {"u": X["u"], "v": X["v"], "T": T2.astype(X["T"].dtype)}
    return simschaake(X, bank, ss_vars) if ss_vars else X


def _test():
    """Rebuild the adopted bench file from the three 4k seed benches and compare (bench-file equality = runtime == bench)."""
    import tempfile, pandas as pd, rebuild_bench as RB
    c = pd.read_csv(RB.CASES)
    seeds = [dict(np.load(os.path.join(KIT, f"gxs_lr4nf4k_s{s}.npz"))) for s in (100, 200, 300)]
    for s in seeds:
        assert list(s["case"]) == c.case.tolist()
    with tempfile.TemporaryDirectory() as d:
        fit_bank("gxs_lr4nf4k_s100", os.path.join(d, "bank.npz"))
        bank = load_bank(os.path.join(d, "bank.npz"))
    out = apply(seeds, c, lapse_table(os.path.join(ROOT, "data", "kit", "v3", "e0", "lqm_lr4nf4k_msw3a.npz")), bank)
    ref = np.load(os.path.join(KIT, "lr4nf4k_msw3a_lqm70s50_sshigh_uv.npz"))
    for v in VARS:
        same = np.array_equal(out[v], ref[v], equal_nan=True)
        print(f"{v}: equal {same}, max |diff| {np.nanmax(np.abs(out[v].astype(float) - ref[v])):.3g}")
        assert same, v
    print("v3_post test ok: runtime == bench file")


if __name__ == "__main__":
    if "--test" in sys.argv:
        _test()
