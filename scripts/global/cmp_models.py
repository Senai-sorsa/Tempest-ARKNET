"""CMP (2026-12-12, after the freeze): Earth-GRAM vs Tempest V1 vs Tempest V2 vs station climatology, docs/plans/COMPARISON_TEST_PLAN.md.
One case set (data/kit/cmp/cmp_cases.csv) = the DEV bench (2022-23 + 2024 rows, 44 stations) + the 2025 rows of data/kit/global_cases.csv.
  python scripts/global/cmp_models.py cases                      # cases + IGRA truth (never 2026, no holdout stations)
  python scripts/global/cmp_models.py v1                         # GlobalAtmosphere(bundle_v3), site elevation -> cmp_v1.npz
  python scripts/global/cmp_models.py v2                         # StackAtmosphere (gx22le) -> cmp_v2.npz, cmp_v2raw.npz, cmp_clim.npz
  python scripts/global/cmp_models.py gram --suite 2.1.1 --source merra2   # Earth-GRAM 2024b MERRA-2 -> cmp_gram24m.npz (ncep -> 24n)
  python scripts/global/cmp_models.py gram --suite 2016          # Earth-GRAM 2016 (NCEP only) -> cmp_gram16n.npz
Every output is a new file: an existing one is never overwritten. Earth-GRAM numbers stay in data/ (gitignored); repo docs give ratios."""
import argparse, os, sys
import numpy as np, pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global"), os.path.join(ROOT, "new_plan_kit")]
import earthgram_global as EG
import rebuild_bench as RB

OUT = os.path.join(ROOT, "data", "kit", "cmp")
CASES, TRUTH = os.path.join(OUT, "cmp_cases.csv"), os.path.join(OUT, "cmp_truth.npz")


def new(name):
    f = os.path.join(OUT, name)
    if os.path.exists(f):
        raise SystemExit(f"{f} exists: never overwritten")
    return f


def cmd_cases(a):
    os.makedirs(OUT, exist_ok=True)
    fc, ft = new("cmp_cases.csv"), new("cmp_truth.npz")
    d = pd.read_csv(RB.CASES)
    g = pd.read_csv(os.path.join(EG.KIT, "global_cases.csv"))
    g["year"] = pd.to_datetime(g.time_utc).dt.year
    g = g[g.year == 2025]
    c = pd.concat([d, g[d.columns]], ignore_index=True)
    assert c.year.max() <= 2025 and not c.case.duplicated().any()
    RB.check_not_holdout(c.drop_duplicates("station"))
    z = np.load(os.path.join(RB.OUT, "dev_truth.npz")); assert list(z["case"]) == d.case.tolist()
    H = EG.heights()
    y = {v: np.full((len(c), len(H)), np.nan) for v in EG.VARS}
    for v in EG.VARS:
        y[v][:len(d)] = z[v]
    k = np.flatnonzero(c.year.to_numpy() == 2025)
    for s, gg in c.iloc[k].groupby("station"):
        t, *_, p = EG.load_station(os.path.join(ROOT, "data", "igra_heights", s + ".npz"))
        pos = pd.Series(np.arange(len(t)), index=t.strftime("%Y-%m-%d %H:00"))
        pos = pos[~pos.index.duplicated()]
        for i, r in zip(gg.index, gg.itertuples()):
            for v in EG.VARS:
                y[v][i] = p[v][pos[r.time_utc]]
    c.to_csv(fc, index=False)
    np.savez_compressed(ft, case=c.case.to_numpy(str), **y)
    print(f"wrote {fc}: {len(c)} cases {c.year.value_counts().sort_index().to_dict()}, {c.station.nunique()} stations")


def load_cases():
    c = pd.read_csv(CASES)
    assert c.year.max() <= 2025
    return c


def save(name, c, X):
    np.savez_compressed(new(name), case=c.case.to_numpy(str), **{v: np.asarray(X[v], np.float32) for v in EG.VARS})
    print(f"wrote {name}", flush=True)


def cmd_v1(a):
    from tempest.output.global_atmosphere import GlobalAtmosphere
    from tempest.scoring.score import physical_names
    c = load_cases(); new("cmp_v1.npz")
    ga = GlobalAtmosphere(os.path.join(ROOT, "models", "global", "bundle_v3"))
    names, H = physical_names(), EG.heights()
    col = {v: [names.index(f"{v}_{int(h)}") for h in H] for v in EG.VARS}
    X = {v: np.empty((len(c), EG.M, len(H)), np.float32) for v in EG.VARS}
    for i, r in enumerate(c.itertuples()):   # as rebuild_bench cmd_model (the dev_model run)
        x, _ = ga.sample(r.lat, r.lon, r.time_utc, 199, seed=i, elevation=float(r.elev))
        for v in EG.VARS:
            X[v][i] = x[:EG.M, col[v]]
        if i % 200 == 0:
            print(f"v1 {i}/{len(c)}", flush=True)
    save("cmp_v1.npz", c, X)


def cmd_v2(a):
    from tempest.output.stack_atmosphere import StackAtmosphere
    c = load_cases()
    for f in ("cmp_v2.npz", "cmp_v2raw.npz", "cmp_clim.npz"):
        new(f)
    sa = StackAtmosphere()
    C = sa.clim(c)                                  # the same station banks feed V2's member mix and the climatology arm
    fin, raw = sa.profiles(c, clim=C)
    save("cmp_v2.npz", c, fin); save("cmp_v2raw.npz", c, raw); save("cmp_clim.npz", c, C)


def cmd_gram(a):
    from concurrent.futures import ThreadPoolExecutor
    c = load_cases(); H = EG.heights()
    if a.suite == "2016":
        from b9_earthgram_run import COLS, run_case
        f = new("cmp_gram16n.npz"); j = {k: i for i, k in enumerate(COLS)}
        work = os.path.join(ROOT, "data", "earthgram", "runs", "cmp_g16n")

        def one(i):
            A = run_case(int(i), c.iloc[i], c.elev.iloc[i] + H, "ncep", EG.M, work)
            return {v: A[..., j[k]] for v, k in (("u", "EWpert"), ("v", "NSpert"), ("T", "Tpert"))}
    else:
        os.environ["EARTHGRAM_SUITE"] = a.suite      # read by earthgram2024 at import
        from earthgram2024 import run_case24, SUITE
        assert SUITE == a.suite
        g = {"2.1.1": "24", "2.2.0": "26"}[a.suite]
        f = new(f"cmp_gram{g}{a.source[0]}.npz")
        work = os.path.join(ROOT, "data", "earthgram", "runs", f"cmp_g{g}{a.source[0]}")

        def one(i):
            return run_case24(int(i), c.iloc[i], c.elev.iloc[i] + H, a.source, EG.M, work)
    os.makedirs(work, exist_ok=True)
    run = np.arange(len(c))[:a.limit or None]

    def safe(i):
        try:
            return one(i)
        except Exception as e:   # one bad case leaves NaN rows, not a dead run
            print(f"case {i} failed: {str(e)[:300]}", flush=True)
            return None
    with ThreadPoolExecutor(a.jobs) as ex:
        res = list(ex.map(safe, run))
    out = {v: np.full((len(c), EG.M, len(H)), np.nan, np.float32) for v in EG.VARS}
    for i, r in zip(run, res):
        if r is not None:
            for v in EG.VARS:
                out[v][i] = r[v]
    print(f"{sum(r is None for r in res)} cases failed")
    if a.limit:
        f = f.replace(".npz", "_smoke.npz")
    np.savez_compressed(f, case=c.case.to_numpy(str), **out)
    print(f"wrote {f}: {len(run)} cases; median T {np.nanmedian(out['T']):.1f} K")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("cases", "v1", "v2", "gram"))
    ap.add_argument("--suite", default="2.1.1", choices=("2016", "2.1.1", "2.2.0"), help="gram: 2016 (NCEP), 2.1.1 = 2024b, 2.2.0 = 2026")
    ap.add_argument("--source", default="merra2", choices=("merra2", "ncep"))
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()
    assert not (a.suite == "2016" and a.source == "merra2" and a.cmd == "gram" and "--source" in sys.argv), "GRAM 2016 has no MERRA-2 mode"
    {"cases": cmd_cases, "v1": cmd_v1, "v2": cmd_v2, "gram": cmd_gram}[a.cmd](a)
