"""V3 dr.40 / iss.45: move the balloon departures of one variable from heights above the station to heights above the grid orography.
IGRA heights count from the station, the ERA5 rows, the inputs (elev_site = elev_grid) and the net's output from the grid orography, and
GlobalAtmosphere.sample(elevation=...) moves the samples to the station itself. A target in the station frame is so shifted twice:
about 5 K/km x (orography - station), +4.5 K at Tenerife. As build_balloon_ft --agl-frame, for one variable and without a rebuild:

    ERA (variable from ERA5) + BAL (same rows, variable with balloon departures) -> OUT = BAL with that variable in the grid frame

--overlay SRC DST (opt-in) also writes DST = the wider-input overlay SRC (its cond and names) on top of OUT. Never overwrites.

    python scripts/global/frame_departure.py ERA.npz BAL.npz OUT.npz [--var T] [--overlay SRC.npz DST.npz]
"""
import argparse
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.dirname(os.path.abspath(__file__))]
import build_balloon_ft as B  # noqa: E402
from tempest.generator.train import _load_one  # noqa: E402


def to_grid(era, bal, dz, max_dep):
    """(n, 44) ERA5 and balloon-blended profiles, (n,) dz = station - grid orography (m) -> the balloon profile in the grid frame.
    Levels without a departure (above the balloon's top) are not balloon data and are left out; dz = 0 rows come back unchanged."""
    obs = np.where(np.abs(bal - era) > 1e-3, bal, np.nan).astype(np.float64)
    o = B.to_grid_agl(obs, dz)
    o[np.abs(o - era) > max_dep] = np.nan
    return np.where((dz == 0)[:, None], bal, B.blend(era, o))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("era"); ap.add_argument("bal"); ap.add_argument("out")
    ap.add_argument("--var", default="T")
    ap.add_argument("--overlay", nargs=2, metavar=("SRC", "DST"))
    ap.add_argument("--chunk", type=int, default=50000)
    a = ap.parse_args(argv)
    for f in [a.out] + (a.overlay[1:] if a.overlay else []):
        if os.path.exists(f):
            raise SystemExit(f"{f} exists: never overwritten")
    e, b = _load_one(a.era), _load_one(a.bal)
    for k in ("row_point", "row_time", "year"):
        if not np.array_equal(e[k], b[k]):
            raise SystemExit(f"{k} differs: not the same rows; nothing written")
    if int(b["year"].max()) > 2021:
        raise SystemExit("rows after 2021: DEV years do not belong in a target")
    if a.overlay:
        src = _load_one(a.overlay[0])
        if os.path.basename(str(np.asarray(src["base_npz"])).replace("\\", "/")) != os.path.basename(a.bal) or len(src["cond"]) != len(b["year"]):
            raise SystemExit(f"{a.overlay[0]} is not an overlay on {a.bal}; nothing written")
    cols = np.array([i for i, n in enumerate(np.asarray(b["target_names"]).astype(str)) if n.startswith(a.var + "_")])
    assert len(cols) == len(B.HEIGHTS) and (np.diff(cols) == 1).all()
    names = [str(x) for x in np.asarray(b["cond_names"])]
    grid = np.asarray(b["cond"][:, names.index("elev_grid")], float)
    rp = np.asarray(b["row_point"])
    site = B.st_elev(B.gs.points(B.gs.STORE), np.unique(rp))
    dz = site[rp] - grid
    tgt = np.array(b["target"])
    s0, s1 = np.zeros(len(cols)), np.zeros(len(cols))
    for i in range(0, len(tgt), a.chunk):
        j = slice(i, i + a.chunk)
        era = np.cumsum(np.asarray(e["target"][j][:, cols], np.float64), 1)
        bal = np.cumsum(tgt[j][:, cols].astype(np.float64), 1)
        new = to_grid(era, bal, dz[j], B.MAX_DEP[a.var])
        s0 += (bal - era).sum(0); s1 += (new - era).sum(0)
        tgt[j, cols[0]:cols[-1] + 1] = np.diff(new, axis=1, prepend=0.0)
    assert np.isfinite(tgt).all()
    print(f"{len(tgt):,} rows, |dz| median {np.median(np.abs(dz)):.0f} m, max {np.abs(dz).max():.0f} m; mean {a.var} departure every 6th level before "
          + " ".join(f"{x:+.2f}" for x in (s0 / len(tgt))[::6]) + " | after " + " ".join(f"{x:+.2f}" for x in (s1 / len(tgt))[::6]), flush=True)
    out = {k: v for k, v in b.items() if k != "target"}
    out["correction"] = np.array(str(np.asarray(b["correction"])) + f"; {a.var} moved to heights above the grid orography (iss.45, frame_departure)")
    with open(a.out, "xb") as fh:
        np.savez(fh, target=tgt, **out)
    if a.overlay:
        src["base_npz"] = np.array(os.path.abspath(a.out))
        with open(a.overlay[1], "xb") as fh:
            np.savez(fh, **src)
    print("wrote " + ", ".join([a.out] + (a.overlay[1:] if a.overlay else [])), flush=True)


if __name__ == "__main__":
    main()
