"""mr.14: refit the bundle's 2 deg climatology on 1991-2021 and pack it (tempest/geo/clim_pack.py).
Rule (docs/plans/V3_SPRINT_PLAN.md mr.14): last year 2021; packing error under 1 % of the spread; 19-21 MB or less.
The refit keeps the served table's EOF coordinates (clim_global.on_coords): the trained networks read scores on them.
usage: python scripts/global/v3_mr14_clim.py --out data/kit/v3/mr14 [--ref models/global/bundle_v3/clim_2deg.npz] [--every 1] [--last 2021] [--own-eof] [--smoke]
--last 2018: the screen-years table for rebuild_bench.py --clim (V4 screens, 0x87); the file name carries the year.
--own-eof: the table gets its own 1991-2021 EOFs, so no trace of 2022-23 is left. Only for networks trained on inputs from this same table:
under the present networks every clim_* input would change its meaning, so never score it with v3_mr14_scores.py.
--smoke: refit on one day in ten of 2021 only (checks the path, not the numbers) and pack the served table (the real size).
Writes <out>/clim_2deg_le2021.npz (raw), <out>/clim_2deg_p1.npz (packed) and <out>/mr14.json; never over an old file. CPU, no scoring years read."""
import argparse, json, os, sys, time

import numpy as np

sys.path.insert(0, ".")
from tempest.geo import clim_global as cg, clim_pack as cp


def points(n=1500, seed=0):
    rng = np.random.default_rng(seed)
    return (np.degrees(np.arcsin(rng.uniform(-1, 1, n))), rng.uniform(-180, 180, n),
            np.datetime64("2001-01-01T00", "h") + rng.integers(0, 365 * 24, n))


def gap(a, b):
    """Table b against a: rms error of the mean and of the spread, in shares of a's spread, all columns and the worst one."""
    p = points(); (m0, s0), (m1, s1) = cg.predict(a, *p), cg.predict(b, *p)
    em, es = np.sqrt((((m1 - m0) / s0) ** 2).mean(0)), np.sqrt(((s1 / s0 - 1) ** 2).mean(0))
    i = int(em.argmax())
    return dict(mean_rms=float(np.sqrt((em ** 2).mean())), mean_worst_col=float(em[i]), worst_col=str(a["names"][i]),
                sd_rms=float(np.sqrt((es ** 2).mean())), sd_worst_col=float(es.max()))


def save(path, tab, zipped):
    if os.path.exists(path):
        raise SystemExit(f"{path} exists: use a new --out")
    with open(path, "wb") as fh:
        (np.savez_compressed if zipped else np.savez)(fh, **tab)
    return os.path.getsize(path) / 1e6


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True); ap.add_argument("--ref", default="models/global/bundle_v3/clim_2deg.npz")
    ap.add_argument("--every", type=int, default=1); ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--last", type=int, default=2021, choices=(2018, 2021), help="last fit year")
    ap.add_argument("--own-eof", action="store_true", help="own EOFs, not the served table's (needs networks trained on this table)")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    dst = os.path.join(a.out, "mr14.json")
    if os.path.exists(dst):
        raise SystemExit(f"{dst} exists: use a new --out")
    ref, t = cg.load(a.ref), time.time()
    first, every = (a.last, 10) if a.smoke else (1991, a.every)
    tab = cg.fit(first, a.last, every=every, res=2.0, coords=None if a.own_eof else ref)
    out = dict(smoke=a.smoke, own_eof=a.own_eof, first=int(tab["first"]), last=int(tab["last"]), every=every, fit_s=round(time.time() - t),
               explained=[float(tab["mu_explained"]), float(tab["logvar_explained"])], refit_vs_served=gap(ref, tab))
    out["raw_mb"] = save(os.path.join(a.out, f"clim_2deg_le{a.last}.npz"), tab, True)
    src = ref if a.smoke else tab
    f = os.path.join(a.out, "clim_2deg_p1.npz")
    out["packed_mb"] = save(f, cp.pack(src), True)
    t = time.time(); back = cg.load(f); out["load_s"] = round(time.time() - t, 2)
    out["pack_error"] = gap(src, back)
    e = out["pack_error"]
    out["pass"] = bool(out["last"] == a.last and out["packed_mb"] <= 21 and max(e["mean_rms"], e["sd_rms"]) < .01)
    out["pass_worst_column"] = bool(max(e["mean_worst_col"], e["sd_worst_col"]) < .01)
    with open(dst, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1)
    print("mr.14 verdict:" if not a.smoke else "mr.14 smoke:", json.dumps(out))
