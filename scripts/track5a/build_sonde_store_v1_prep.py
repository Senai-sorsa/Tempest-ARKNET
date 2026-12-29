"""Track 5A: Uncapped Sonde Target & Departure-Skip Prep + train.py .npz Overlay CLI.

Enforces:
- 094 lock: T_factor = 1.0 (never 1.17).
- depart_skip = True on real sounding rows so departure bank never corrupts true soundings.
- ground_swap kind tagging (0=full sonde, 1=10m swap, 2=airport >=100m swap, 3=surface-only, 4=tower/buoy).
- Strict <= 2018 temporal cutoff + 50 km LSO buffer via scripts/global/check_lso_buffer.py.
"""
from __future__ import annotations

import argparse
import importlib
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

_lso = importlib.import_module("scripts.global.check_lso_buffer")


def prepare_sonde_flags(
    years: np.ndarray,
    lats: np.ndarray,
    lons: np.ndarray,
    source_type: np.ndarray,
    anchor_lats: np.ndarray | None = None,
    anchor_lons: np.ndarray | None = None,
    max_year: int = 2018,
    min_km: float = 50.0,
) -> dict[str, np.ndarray]:
    """Build clean keep_mask, depart_skip, and ground_swap_kind arrays with hard temporal/LSO guards."""
    yrs = np.asarray(years, dtype=np.int32)
    if (yrs >= 2024).any():
        raise ValueError("HOLDOUT VIOLATION: >= 2024 rows detected in Track 5A prep!")
    keep = yrs <= int(max_year)
    if anchor_lats is not None and anchor_lons is not None and len(anchor_lats) > 0:
        lso_ok = _lso.filter_lso_clean(lats, lons, anchor_lats, anchor_lons, min_km=min_km)
        keep = keep & lso_ok

    src = np.asarray(source_type)
    depart_skip = np.isin(src, ["sonde", "igra", "uwyo", "dropsonde"])
    kind = np.zeros(len(yrs), dtype=np.int8)
    kind[np.isin(src, ["airport", "metar", "asos"])] = 2
    kind[np.isin(src, ["surface_only", "mesonet"])] = 3
    kind[np.isin(src, ["buoy", "tower"])] = 4
    return {
        "keep_mask": keep,
        "depart_skip": depart_skip,
        "ground_swap_kind": kind,
        "t_factor_lock": np.float64(1.0),
    }


def _sources(d: dict, n: int, surface_kind: int) -> np.ndarray:
    """Row source names: `source_type` if the file has it, else from the flags the repo's builders write (ground_swap 2 = airport row)."""
    if "source_type" in d:
        return np.asarray(d["source_type"])
    src = np.full(n, "era5", dtype="U12")
    if "ground_swap" in d:
        src[np.asarray(d["ground_swap"]) == 2] = "surface_only" if surface_kind == 3 else "airport"
    if "is_balloon" in d:
        src[np.asarray(d["is_balloon"], bool)] = "igra"
    return src


def _lat_lon(d: dict, n: int) -> tuple[np.ndarray, np.ndarray]:
    """Row positions from `lat`/`lon` arrays or the `cond` columns; refuses a file with neither (the LSO filter would pass everything)."""
    if "lat" in d and "lon" in d:
        return np.asarray(d["lat"], float), np.asarray(d["lon"], float)
    if "cond_names" not in d:
        raise ValueError("no lat/lon in the dataset: the LSO filter cannot run")
    names = [str(x) for x in d["cond_names"]]
    c = np.asarray(d["cond"][:, [names.index("lat"), names.index("lon")]], float)
    return c[:, 0], c[:, 1]


def _read(path: Path) -> dict:
    """Overlay-aware read (base_npz + replaced arrays), as the trainer reads it. Object arrays need plain np.load."""
    with np.load(path, allow_pickle=True) as z:
        if "base_npz" not in z.files and "cond_names" not in z.files:
            return {k: z[k] for k in z.files}
    from tempest.generator.train import _load
    return dict(_load(str(path)))


def write_train_npz_with_flags(in_npz: Path, out_npz: Path, max_year: int = 2018, anchor_npz: Path | None = None,
                               balloon_npz: Path | None = None, frac: float = 0.05, surface_kind: int = 2, ztrop: Path | None = None) -> dict:
    """Existing train.py .npz -> rows <= max_year with `depart_skip` & `ground_swap`; balloon_npz adds real soundings (`frac` of the
    output, inputs cut to the base's columns). The 50 km LSO filter acts on observation rows only: ERA5 rows are not a station."""
    if out_npz.exists():
        raise SystemExit(f"{out_npz} exists: never overwritten")
    d = _read(in_npz)
    n = len(d["year"])
    a_lat = a_lon = None
    if anchor_npz is not None:
        if not anchor_npz.exists():
            raise SystemExit(f"{anchor_npz} missing: run build_judge_anchors_189.py first")
        ad = np.load(anchor_npz, allow_pickle=True)
        a_lat, a_lon = ad["lat"], ad["lon"]

    def flags_of(d, src):
        lats, lons = _lat_lon(d, len(src))
        f = prepare_sonde_flags(d["year"], lats, lons, src, max_year=max_year)
        obs = np.flatnonzero(f["keep_mask"] & (src != "era5"))
        if a_lat is not None and len(obs):     # unique places only: rows x anchors would not fit in RAM
            pos, inv = np.unique(np.c_[lats[obs], lons[obs]], axis=0, return_inverse=True)
            f["keep_mask"][obs] = _lso.filter_lso_clean(pos[:, 0], pos[:, 1], a_lat, a_lon, min_km=50.0)[inv.ravel()]
        return f, len(obs) - int(f["keep_mask"][obs].sum())

    src = _sources(d, n, surface_kind)
    flags, lso_dropped = flags_of(d, src)
    keep = flags["keep_mask"]
    kind = flags["ground_swap_kind"]
    if "ground_swap" in d:                     # keep what the builder set on its ERA5 rows (kind 1)
        kind = np.where(src == "era5", np.asarray(d["ground_swap"]), kind).astype(np.int8)
    skip = flags["depart_skip"] | (np.asarray(d["depart_skip"], bool) if "depart_skip" in d else False)
    out = {k: (np.asarray(v)[keep] if isinstance(v, np.ndarray) and v.ndim >= 1 and len(v) == n else v) for k, v in d.items()}
    out["depart_skip"], out["ground_swap"] = skip[keep], kind[keep]
    rep = {"in_rows": int(n), "lso_dropped_rows": lso_dropped}

    if balloon_npz is not None:
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "global"))
        from build_obsop_mix import ROWS, held
        from v3_mix_base import n_balloon, project
        f = _read(balloon_npz)
        for k in ("target_names", "rh_target"):
            if not np.array_equal(np.asarray(f[k]), np.asarray(d[k])):
                raise ValueError(f"{k} differs between the two datasets")
        fsrc = np.full(len(f["year"]), "igra", dtype="U12")
        ff, f_drop = flags_of(f, fsrc)
        pool = np.flatnonzero(ff["keep_mask"] & ~held(f))
        nb = len(out["year"])
        pick = np.sort(np.random.default_rng(0).choice(pool, n_balloon(nb, frac), replace=False))
        bn, fn = ([str(x) for x in t["cond_names"]] for t in (d, f))
        fill = {"depart_skip": True, "ground_swap": 0, "airport_station": -1}
        for k, v in list(out.items()):
            if not (isinstance(v, np.ndarray) and v.ndim >= 1 and len(v) == nb):
                continue
            if k == "cond":
                add = project(f["cond"][pick], fn, bn)
            elif k in ROWS:
                add = np.asarray(f[k][pick])
            elif k in fill:
                add = np.full(len(pick), fill[k])
            else:
                raise ValueError(f"row array {k}: no value known for the added balloon rows")
            out[k] = np.concatenate([v, add.astype(v.dtype)])
        out["is_balloon"] = np.arange(len(out["year"])) >= nb
        rep.update(balloon_rows=len(pick), balloon_lso_dropped_rows=f_drop, balloon_pool_rows=len(pool))

    if ztrop is not None:                      # AUD-105: tropopause input from a table fitted on the training years only
        tab = dict(np.load(ztrop))
        if int(tab["last"]) > max_year:
            raise ValueError(f"{ztrop} is fitted through {int(tab['last'])}, later than {max_year}")
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "global"))
        from v3_mr16_tables import swap_column
        out, _ = swap_column(out, tab)
        rep["ztrop_last_year"] = int(tab["last"])

    if {"target", "target_names"} <= set(out):   # Track 1 dead band: real 10 m reports under 1.543 m/s; kind 5 needs the core patch
        from scripts.track1.build_censoring_and_mundlak import deadband_censor_mask
        tn = [str(x) for x in out["target_names"]]
        i, j = tn.index("u_sfc10"), tn.index("v_sfc10")
        g = out["ground_swap"]
        calm = np.isin(g, (2, 3)) & deadband_censor_mask(np.hypot(out["target"][:, i], out["target"][:, j]))
        out["deadband_censored"] = calm
        out["ground_swap_censored"] = np.where(calm, 5, g).astype(np.int8)
        rep["deadband_rows"] = int(calm.sum())
    if int(out["year"].max()) > max_year:
        raise ValueError(f"rows after {max_year} in the output")
    out_npz.parent.mkdir(parents=True, exist_ok=True)
    np.savez(out_npz, **out)                   # uncompressed: the trainer memory-maps it
    rep.update(out_rows=int(len(out["year"])), year_max=int(out["year"].max()), depart_skip_rows=int(out["depart_skip"].sum()),
               ground_swap_kinds=np.bincount(out["ground_swap"], minlength=6).tolist(), t_factor_lock=1.0)
    return rep


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Attach depart_skip & ground_swap arrays to a train.py .npz with <=2018/LSO firewall.")
    ap.add_argument("--in-npz", required=True)
    ap.add_argument("--out-npz", required=True)
    ap.add_argument("--max-year", type=int, default=2018)
    ap.add_argument("--anchor-npz", default="")
    ap.add_argument("--balloon-npz", default="", help="balloon fine-tune dataset whose rows are added as real soundings")
    ap.add_argument("--frac", type=float, default=0.05, help="share of the output that is balloon rows")
    ap.add_argument("--surface-kind", type=int, choices=(2, 3), default=2, help="ground_swap kind of the airport rows (3 = surface-only)")
    ap.add_argument("--ztrop", default="", help="tropopause table for the ztrop_clim input (last fitted year <= --max-year)")
    ap.add_argument("--out", default="", help="Optional JSON receipt ($OUT.json)")
    args = ap.parse_args(argv)
    rep = write_train_npz_with_flags(
        Path(args.in_npz), Path(args.out_npz), max_year=args.max_year,
        anchor_npz=Path(args.anchor_npz) if args.anchor_npz else None,
        balloon_npz=Path(args.balloon_npz) if args.balloon_npz else None, frac=args.frac, surface_kind=args.surface_kind,
        ztrop=Path(args.ztrop) if args.ztrop else None,
    )
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(json.dumps(rep, indent=2), encoding="utf-8")
    print(f"[Track5A Prep] {rep}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
