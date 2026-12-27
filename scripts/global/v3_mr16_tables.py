"""mr.16 tables: everything the 2019-21 screens train on is fitted on years <= 2018.

    python scripts/global/v3_mr16_tables.py --step swap --ztrop Z18.npz --pairs-of OLD.npz=NEW.npz [..] --out OUT.json
    python scripts/global/v3_mr16_tables.py --step lso --stations STA.json --points PTS.txt --banks A.npz=B.npz [..] --data D18.npz --out OUT.json

swap: copies an input table and replaces its ztrop_clim column (tropopause climatology through 2023) by the table fitted through 2018.
lso: picks 15 of the 44 balloon stations of the 2019-21 cases (by latitude belt, fixed seed, no score read), lists every training point within
200 km, and copies the departure banks without those points' soundings.
Not covered (named in the json): the clim_* inputs still come from the 1991-2023 climatology until mr.14 serves an older one.
Outputs are never overwritten. --smoke: few rows, all files next to --out; may use tables fitted through later years, so its files are no result."""
import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import numpy as np

LAST, N_STATIONS, RADIUS_KM, SEED = 2018, 15, 200.0, 16
BELTS = ((-91, -55), (-55, -25), (-25, 25), (25, 55), (55, 91))
CASES = os.path.join(ROOT, "data", "kit", "rebuild", "b5_cases.csv")
PAIRS = os.path.join(ROOT, "data", "train", "balloon_pairs.npz")
TRACE = "clim_* inputs come from the 1991-2023 climatology (small trace of 2019-21, the same in every arm)"


def fresh(p):
    if os.path.exists(p):
        raise SystemExit(f"{p} exists: never overwritten")
    os.makedirs(os.path.dirname(os.path.abspath(p)), exist_ok=True)
    return p


def pairs_of(items):
    r = [tuple(x.split("=")) for x in items]
    if any(len(x) != 2 or not all(x) or x[0] == x[1] for x in r):
        raise SystemExit("give OLD=NEW with two different paths")
    return r


def swap_column(d, tab):
    """d: the arrays of an input table -> (copy with ztrop_clim from tab, old column)"""
    from tempest.geo.tropo_clim import lookup, month_of
    names = [str(x) for x in d["cond_names"]]
    if names.count("ztrop_clim") != 1:
        raise ValueError(f"the table has {names.count('ztrop_clim')} ztrop_clim columns, expected 1")
    j = names.index("ztrop_clim"); cond = np.array(d["cond"]); old = cond[:, j].copy()
    new = np.empty(len(cond), np.float32)
    for i in range(0, len(cond), 200_000):
        s = cond[i:i + 200_000]
        new[i:i + 200_000] = lookup(tab, s[:, names.index("lat")], s[:, names.index("lon")], month_of(s, names))
    if not (np.isfinite(new).all() and 4000 < new.min() and new.max() < 22000):
        raise ValueError(f"tropopause heights out of range: {new.min()} .. {new.max()} m")
    cond[:, j] = new
    return {**d, "cond": cond}, old


def step_swap(a):
    tab = dict(np.load(a.ztrop)); last = int(tab["last"])
    if last > LAST and not a.smoke:
        raise SystemExit(f"{a.ztrop} is fitted through {last}: the screens need <= {LAST}")
    rows, todo = {}, pairs_of(a.pairs_of)
    if a.smoke:
        todo = [(o, f"{a.out[:-5]}_{i}.npz") for i, (o, _) in enumerate(todo)]
    for old, new in todo:
        fresh(new)
        with np.load(old) as z:
            d = {k: z[k] for k in z.files}
        if a.smoke:
            d["cond"] = d["cond"][:20_000]
        out, was = swap_column(d, tab); j = [str(x) for x in d["cond_names"]].index("ztrop_clim"); diff = out["cond"][:, j] - was
        others = np.delete(np.arange(d["cond"].shape[1]), j)
        assert all(np.array_equal(out["cond"][:, k], d["cond"][:, k], equal_nan=True) for k in others) and set(out) == set(d)
        np.savez(new, **out)
        rows[os.path.basename(new)] = dict(rows=len(was), changed=float((diff != 0).mean()), median_change_m=float(np.median(np.abs(diff))), max_change_m=float(np.abs(diff).max()))
        print(f"wrote {new}: {len(was)} rows, median change {np.median(np.abs(diff)):.0f} m, largest {np.abs(diff).max():.0f} m", flush=True)
    return dict(tables=rows, ztrop_years=[int(tab["first"]), last], trace=TRACE), last <= LAST or a.smoke


def pick(st, n=N_STATIONS, seed=SEED):
    """st: frame station, lat, lon -> n station names, shared out over the latitude belts by size, at least one per filled belt"""
    r = np.random.default_rng(seed); st = st.sort_values("station").reset_index(drop=True)
    g = [np.flatnonzero((st.lat >= lo) & (st.lat < hi)) for lo, hi in BELTS]; g = [x for x in g if len(x)]
    want = np.array([len(x) * n / len(st) for x in g]); k = np.maximum(np.floor(want).astype(int), 1)
    while k.sum() < n:
        k[np.argmax(np.where(k < [len(x) for x in g], want - k, -np.inf))] += 1
    while k.sum() > n:
        k[np.argmax(np.where(k > 1, k - want, -np.inf))] -= 1
    return sorted(st.station.iloc[i] for x, m in zip(g, k) for i in r.choice(x, m, replace=False))


def km(lat, lon, la, lo):
    p, q = np.radians(lat), np.radians(la)
    h = np.sin((p - q) / 2) ** 2 + np.cos(p) * np.cos(q) * np.sin(np.radians(lon - lo) / 2) ** 2
    return 12742.0 * np.arcsin(np.sqrt(np.clip(h, 0, 1)))


def bank_rows(pr, last_year, n_bank, min_valid=36, cap=200_000, seed=0):
    """the pair index of every bank row: the selection of balloon_cov.bank, redone"""
    t = np.asarray(pr["time"], "datetime64[h]"); year = t.astype("datetime64[Y]").astype(int) + 1970
    d = pr["obs"][:, :3] - pr["era"][:, :3]
    idx = np.flatnonzero((year <= last_year) & (np.isfinite(d).sum(2) >= min_valid).all(1))
    if len(idx) > cap:
        idx = np.sort(np.random.default_rng(seed).choice(idx, cap, replace=False))
    if len(idx) != n_bank:
        raise SystemExit(f"the bank has {n_bank} rows, its selection gives {len(idx)}: other options were used, cannot find its points")
    return idx, t, d


def step_lso(a):
    import pandas as pd
    from tempest.geo.global_store import STORE, points
    c = pd.read_csv(CASES); st = c.groupby("station")[["lat", "lon"]].first().reset_index()
    sta = pick(st); s = st[st.station.isin(sta)]
    pts = points(STORE); near = np.zeros(len(pts["lat"]), bool)
    for r in s.itertuples():
        near |= km(pts["lat"], pts["lon"], r.lat, r.lon) <= RADIUS_KM
    ids = np.flatnonzero(near)
    alone = [r.station for r in s.itertuples() if not (km(pts["lat"], pts["lon"], r.lat, r.lon) <= RADIUS_KM).any()]
    fs, fp = (a.stations, a.points) if not a.smoke else (a.out[:-5] + "_stations.json", a.out[:-5] + "_points.txt")
    banks = pairs_of(a.banks) if not a.smoke else [(o, f"{a.out[:-5]}_bank{i}.npz") for i, (o, _) in enumerate(pairs_of(a.banks))]
    for p in [fs, fp] + [n for _, n in banks]:
        fresh(p)
    with np.load(a.pairs) as z:
        pr = {k: z[k] for k in ("time", "point", "obs", "era")}
    info, sel = {}, None
    for old, new in banks:
        with np.load(old) as z:
            b = {k: z[k] for k in z.files}
        if sel is None or len(sel[0]) != len(b["lat"]):
            sel = bank_rows(pr, a.last_year if a.smoke else LAST, len(b["lat"]))
        idx, t, d = sel; p = pr["point"][idx]
        same = np.array_equal(b["lat"], pts["lat"][p].astype(np.float32)) and np.array_equal(b["month"], t[idx].astype("datetime64[M]").astype(int) % 12 + 1)
        q = np.random.default_rng(1).choice(len(idx), min(2000, len(idx)), replace=False); dq = d[idx[q]]; lev = np.isfinite(dq)
        same = same and np.allclose(b["depart"][q][:, :3][lev], dq[lev], atol=1e-3)
        if not same:
            raise SystemExit(f"{old}: its rows do not match the pairs table, cannot find its points")
        keep = ~near[p]
        for k in b:
            assert len(b[k]) == len(keep), f"{old}: {k} is not one value per sounding"
        np.savez(new, **{k: v[keep] for k, v in b.items()})
        info[os.path.basename(new)] = dict(rows=int(keep.sum()), dropped=int((~keep).sum()), newest_year=int(t[idx].max().astype("datetime64[Y]").astype(int) + 1970))
        print(f"wrote {new}: {keep.sum()} soundings, {(~keep).sum()} dropped", flush=True)
    with np.load(a.data) as z:
        base = str(z["base_npz"]) if "base_npz" in z.files else a.data
    with np.load(base) as z:
        rp, ry = z["row_point"], z["year"]
    hit = int((near[rp] & (ry <= LAST)).sum())
    with open(fp, "x") as f:
        f.write("\n".join(str(i) for i in ids) + "\n")
    with open(fs, "x", encoding="utf-8") as f:
        json.dump(dict(stations=sta, radius_km=RADIUS_KM, seed=SEED, belts=BELTS, rule="by latitude belt, no score read"), f, indent=1)
    ok = hit > 0 and all(v["dropped"] > 0 for v in info.values()) and not alone
    print(f"{len(sta)} stations left out, {len(ids)} points within {RADIUS_KM:.0f} km, {hit} balloon rows <= {LAST} leave the fit", flush=True)
    return dict(stations=sta, points=len(ids), rows_out=hit, rows_all=int((ry <= LAST).sum()), banks=info, stations_without_a_point=alone, trace=TRACE), ok


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--step", choices=("swap", "lso"), required=True); p.add_argument("--out", required=True); p.add_argument("--smoke", action="store_true")
    p.add_argument("--ztrop"); p.add_argument("--pairs-of", nargs="+"); p.add_argument("--stations"); p.add_argument("--points"); p.add_argument("--banks", nargs="+")
    p.add_argument("--data"); p.add_argument("--pairs", default=PAIRS); p.add_argument("--last-year", type=int, default=LAST, help="--smoke only: the last year of the bank given")
    a = p.parse_args()
    need = ("ztrop", "pairs_of") if a.step == "swap" else ("stations", "points", "banks", "data")
    if not a.out.endswith(".json") or any(getattr(a, k) is None for k in need):
        p.error(f"--step {a.step} needs {', '.join(need)} and --out X.json")
    fresh(a.out)
    d, ok = (step_swap if a.step == "swap" else step_lso)(a)
    with open(a.out, "x", encoding="utf-8") as f:
        json.dump(dict(row="mr.16", step=a.step, smoke=a.smoke, verdict="PASS" if ok else "FAIL (see json)", **d), f, indent=1)
    print(f"DONE mr16_{a.step} {'PASS' if ok else 'FAIL'}", flush=True)


if __name__ == "__main__":
    main()
