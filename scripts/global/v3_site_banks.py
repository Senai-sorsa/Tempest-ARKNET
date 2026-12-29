"""mr.31 repair: departure banks cleaned by the true site.

    python scripts/global/v3_site_banks.py [--banks IN.npz=OUT.npz ..] [--banks-t IN.npz=OUT.npz ..] [--drop-points PTS.txt] [--tropics-first-year 2010] --out OUT.json

depart_station_demean (train.clean_departures) knows no station id and takes one unique latitude for one station. In the bank through 2018,
762 sites share 360 latitudes, so most rows lose the mean of a group of stations and keep a good part of their own fixed offset. This script finds
each row's site in the pairs table and writes a bank where the site's own mean profile is replaced by the mean of its 30-degree zone.
The demean at training time then changes nothing more (all sites of a latitude have the same mean), so the configs keep their keys.

IN is a full bank (balloon_cov bank through 2018); --banks cleans u, v and T, --banks-t T only. --drop-points: leave these points' soundings out before any mean is taken (the
leave-station-out arms); the rows left are those of `v3_mr16_tables.py --step lso`. Sites with under 20 soundings are dropped: their mean is mostly noise.
--tropics-first-year Y (mr.33): equatorward of 30 degrees keep only soundings of year Y and later, whole rows (u, v and T stay one draw), before any mean is taken;
1991 = off, all years. Outputs are never overwritten. --smoke: all files next to --out."""
import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import numpy as np

import v3_mr16_tables as M

VARS, MIN_ROWS, ALL_YEARS = ("u", "v", "T"), 20, 1991


def site_clean(x, site, lat):
    """x (n, 44), a site number and a latitude per row -> each site's own mean profile replaced by the mean of its 30-degree zone"""
    from tempest.generator.train import cell_mean, depart_key
    zone = depart_key(lat, np.zeros(len(lat))) // 12
    return x - cell_mean(x, site, int(site.max()) + 1) + cell_mean(x, zone, 6)


def modern_tropics(lat, time, first):
    """rows to keep: every row poleward of 30 degrees, in the tropics those of year `first` and later"""
    return (np.abs(lat) >= 30) | (time.astype("datetime64[Y]").astype(int) + 1970 >= first)


def offset_sd(x, site):
    """sd over the rows of the site-mean profile about the overall mean, all heights together"""
    from tempest.generator.train import cell_mean
    m = cell_mean(x, site, int(site.max()) + 1)
    return float(np.sqrt(((m - m.mean(0)) ** 2).mean()))


def check_rows(b, name, idx, t, d, plat):
    q = np.random.default_rng(1).choice(len(idx), min(2000, len(idx)), replace=False); dq = d[idx[q]]; lev = np.isfinite(dq)
    if not (np.array_equal(b["lat"], plat.astype(np.float32)) and np.array_equal(b["month"], t[idx].astype("datetime64[M]").astype(int) % 12 + 1)
            and np.allclose(b["depart"][q][:, :3][lev], dq[lev], atol=1e-3)):
        raise SystemExit(f"{name}: its rows do not match the pairs table, cannot find its sites")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--banks", nargs="+", default=[]); p.add_argument("--banks-t", nargs="+", default=[]); p.add_argument("--drop-points"); p.add_argument("--out", required=True)
    p.add_argument("--pairs", default=M.PAIRS); p.add_argument("--tropics-first-year", type=int, default=ALL_YEARS); p.add_argument("--smoke", action="store_true")
    p.add_argument("--first-year", type=int, default=ALL_YEARS, help="0x101: donors of this year and later only, every zone, taken out before any mean")
    a = p.parse_args()
    todo = [(o, n, VARS) for o, n in M.pairs_of(a.banks)] + [(o, n, ("T",)) for o, n in M.pairs_of(a.banks_t)]
    if not todo or not a.out.endswith(".json"):
        p.error("needs --banks or --banks-t, and --out X.json")
    if not ALL_YEARS <= a.tropics_first_year <= M.LAST:
        p.error(f"--tropics-first-year must lie in {ALL_YEARS}-{M.LAST}")
    if not ALL_YEARS <= a.first_year <= M.LAST:
        p.error(f"--first-year must lie in {ALL_YEARS}-{M.LAST}")
    if a.smoke:
        todo = [(o, f"{a.out[:-5]}_{i}.npz", v) for i, (o, _, v) in enumerate(todo)]
    for f in [a.out] + [n for _, n, _ in todo]:
        M.fresh(f)
    from tempest.generator.train import clean_departures
    from tempest.geo.global_store import STORE, points
    lats = points(STORE)["lat"]
    out_pts = np.loadtxt(a.drop_points, dtype=int, ndmin=1) if a.drop_points else np.zeros(0, int)
    with np.load(a.pairs) as z:
        pr = {k: z[k] for k in ("time", "point", "obs", "era")}
    info, sel, ok = {}, None, True
    for old, new, vs in todo:
        with np.load(old) as z:
            b = {k: z[k] for k in z.files}
        if sel is None or len(sel[0]) != len(b["lat"]):
            sel = M.bank_rows(pr, M.LAST, len(b["lat"]))
        idx, t, d = sel; site = pr["point"][idx]
        check_rows(b, old, idx, t, d, lats[site])
        if not np.isfinite(b["depart"]).all() or any(len(v) != len(site) for v in b.values()):
            raise SystemExit(f"{old}: missing values, or an array that is not one value per sounding")
        keep = ~np.isin(site, out_pts); old_rows = 0
        if a.tropics_first_year > ALL_YEARS:
            new_era = modern_tropics(lats[site], t[idx], a.tropics_first_year); old_rows = int((keep & ~new_era).sum()); keep &= new_era
        year = t[idx].astype("datetime64[Y]").astype(int) + 1970; early = 0
        if a.first_year > ALL_YEARS:
            early = int((keep & (year < a.first_year)).sum()); keep &= year >= a.first_year
        few = np.bincount(site[keep], minlength=site.max() + 1)[site] < MIN_ROWS; small = int((keep & few).sum()); keep &= ~few
        b = {k: v[keep] for k, v in b.items()}; s = np.unique(site[keep], return_inverse=True)[1]
        r = dict(rows=int(keep.sum()), dropped_points=int(np.isin(site, out_pts).sum()), dropped_small_sites=small, dropped_old_tropics=old_rows, sites=int(s.max() + 1), latitudes=int(len(np.unique(b["lat"]))), vars={})
        if a.first_year > ALL_YEARS:
            r.update(dropped_early_years=early, donor_years=[int(year[keep].min()), int(year[keep].max())])
        dep = b["depart"]
        for v in vs:
            j = VARS.index(v); x = dep[:, j].astype(np.float64); by_lat = clean_departures(x, b["lat"], b["month"]); y = site_clean(x, s, b["lat"])
            again = float(np.abs(clean_departures(y, b["lat"], b["month"]) - y).max()); dep[:, j] = y.astype(np.float32)
            r["vars"][v] = dict(site_offset_sd=dict(raw=offset_sd(x, s), by_latitude=offset_sd(by_lat, s), by_site=offset_sd(y, s)), second_pass_max=again, spread_kept=float(y.std() / x.std()))
            ok &= again < 1e-6 and np.isfinite(y).all()
        np.savez(new, **b); info[os.path.basename(new)] = r
        print(f"wrote {new}: {json.dumps(r)}", flush=True)
    ok = bool(ok and (not len(out_pts) or all(r["dropped_points"] > 0 for r in info.values())))
    with open(a.out, "x", encoding="utf-8") as f:
        json.dump(dict(row="mr.31", step="site_banks", smoke=a.smoke, verdict="PASS" if ok else "FAIL (see json)", rule="the training demean changes nothing more (1e-6); rows match the pairs table",
                       years_to=M.LAST, tropics_first_year=a.tropics_first_year, banks=info, **({"first_year": a.first_year} if a.first_year > ALL_YEARS else {})), f, indent=1)
    print(f"DONE site_banks {'PASS' if ok else 'FAIL'}", flush=True)


if __name__ == "__main__":
    main()
