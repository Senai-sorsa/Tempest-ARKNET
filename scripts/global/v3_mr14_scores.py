"""mr.14: the served tool with the refitted, packed climatology table against the table it ships today, 2019-21 balloons, same random numbers.
Rule (V3_SPRINT_PLAN.md 2.12.10): scores within .3 % in every cell. The change itself decides; its 95 % range is printed beside it.
The table feeds three things and all three are swapped: the blend, the network's clim_* inputs and the ground pressure and height grids.
usage: python scripts/global/v3_mr14_scores.py --clim <clim_2deg_p1.npz> --years 2019 2021 --out <new.json> [--smoke]"""
import argparse, time

import numpy as np

import v3_served as S

LIMIT = .3


def swap_table(ga, path):
    from tempest.geo import clim_global
    from tempest.scoring import clim_blend as cb
    tab = clim_global.load(path)
    if [str(x) for x in tab["names"]] != [str(x) for x in ga.ctab["names"]]:
        raise SystemExit(f"{path}: other columns than the served table")
    ga.ctab = tab; ga.sp0, ga.oro_g = cb.grids(tab)
    return tab


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--clim", required=True); ap.add_argument("--years", type=int, nargs=2, default=(2019, 2021))
    ap.add_argument("--out", required=True); ap.add_argument("--smoke", action="store_true"); a = ap.parse_args(); t0 = time.time(); S.years_ok(*a.years)
    from tempest.output.global_atmosphere import GlobalAtmosphere
    c, y, H = S.b5(.1 if a.smoke else 1, a.years); ga = GlobalAtmosphere(); x0 = S.draw(ga, c); old = S.cells(x0, y, H)
    tab = swap_table(ga, a.clim); x1 = S.draw(ga, c); new = S.cells(x1, y, H)
    if all(np.array_equal(x0[v], x1[v]) for v in x0):
        raise SystemExit("the two tables give the very same members: the new table was not used")
    st = c.station.to_numpy(str); r = {m: S.change(old[m], new[m], st) for m in old}; bad = [m for m, q in r.items() if not abs(q[0]) <= LIMIT]
    for m, q in r.items():
        print(f"  {m:16s} {q[0]:+.3f} % ({q[1]:+.3f} .. {q[2]:+.3f})")
    worst = max(r, key=lambda m: abs(r[m][0]))
    S.finish(a.out, "mr.14", not bad, f"{len(r) - len(bad)} of {len(r)} cells within {LIMIT} %, largest {worst} {r[worst][0]:+.3f} %", {f"crps {m}": q for m, q in r.items()}, a.smoke, t0,
             cases=len(c), clim=a.clim, table_years=[int(tab[k]) for k in ("first", "last") if k in tab])


if __name__ == "__main__":
    main()
