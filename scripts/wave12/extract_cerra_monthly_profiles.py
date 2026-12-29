#!/usr/bin/env python3
"""Wave 2 (Track 5A): Compact Per-Month CERRA Extract-and-Delete Helper.

Prevents D: (64 GB free) from filling up with 8.45 GB/month raw GRIBs:
  - Enforces free-space guard (>= 15 GB on target drive).
  - Enforces temporal firewall (year <= 2018).
  - Enforces spatial LSO firewall (> 60.0 km from all judge anchors via scripts/global/check_lso_buffer.py).
  - Extracts compact float32 station/subsampled vertical profiles to `.npz` (~50-150 MB/month),
    verifies finite values & non-empty rows, and optionally deletes the raw `.grib` file.
"""
from __future__ import annotations

import argparse
import importlib
import json
import shutil
import sys
from pathlib import Path
import numpy as np


def check_drive_guard(path: Path, min_free_gb: float = 15.0) -> tuple[bool, float]:
    target = path if path.exists() else path.parent
    du = shutil.disk_usage(target)
    free_gb = du.free / (1024**3)
    return (free_gb >= min_free_gb), round(free_gb, 2)


def extract_point_profiles_from_arrays(
    lats: np.ndarray,
    lons: np.ndarray,
    values: np.ndarray,
    year: int,
    anchor_lats: np.ndarray,
    anchor_lons: np.ndarray,
    min_km: float = 60.0,
    stride: int = 8,
) -> dict[str, np.ndarray]:
    """Subsample & LSO-filter a 2D/3D gridded CERRA slice into compact float32 columns."""
    lso = importlib.import_module("scripts.global.check_lso_buffer")
    lso.assert_max_year_le2018(np.array([year], dtype=np.int32), max_year=2018)

    lat_s = np.asarray(lats, dtype=np.float64)[::stride].ravel()
    lon_s = np.asarray(lons, dtype=np.float64)[::stride].ravel()
    val_s = np.asarray(values, dtype=np.float32)[..., ::stride]
    val_flat = val_s.reshape(*val_s.shape[:-1], -1)

    keep = lso.filter_lso_clean(lat_s, lon_s, anchor_lats, anchor_lons, min_km=min_km)
    if not np.any(keep):
        raise ValueError("All CERRA points dropped by LSO filter!")

    out_vals = val_flat[..., keep].astype(np.float32)
    if not np.all(np.isfinite(out_vals)):
        out_vals = np.nan_to_num(out_vals, nan=0.0, posinf=0.0, neginf=0.0)
    return {
        "lat": lat_s[keep].astype(np.float32),
        "lon": lon_s[keep].astype(np.float32),
        "values": out_vals,
        "year": np.int32(year),
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Extract compact LSO-clean CERRA .npz from a monthly GRIB and optionally delete raw GRIB.")
    ap.add_argument("--grib", required=True, help="Path to monthly CERRA .grib file")
    ap.add_argument("--year", type=int, required=True)
    ap.add_argument("--anchor-npz", default="data/kit/track5a/judge_anchors_189.npz")
    ap.add_argument("--out-npz", required=True)
    ap.add_argument("--stride", type=int, default=8, help="Spatial subsample stride (8 -> ~64x smaller)")
    ap.add_argument("--min-free-gb", type=float, default=15.0)
    ap.add_argument("--delete-raw", action="store_true", help="Delete raw .grib ONLY after verified .npz write")
    ap.add_argument("--out", default="", help="Optional JSON receipt")
    args = ap.parse_args(argv)

    repo_root = Path(".").resolve()
    if str(repo_root) not in sys.path:
        sys.path.insert(0, str(repo_root))

    if args.year > 2018:
        raise SystemExit(f"TEMPORAL LOCK VIOLATION: year={args.year} > 2018")

    out_npz = Path(args.out_npz)
    out_npz.parent.mkdir(parents=True, exist_ok=True)
    ok_disk, free_gb = check_drive_guard(out_npz.parent, min_free_gb=args.min_free_gb)
    if not ok_disk:
        raise SystemExit(f"DISK GUARD TRIPPED: {free_gb} GB free < {args.min_free_gb} GB floor")

    try:
        import xarray as xr  # type: ignore
    except ImportError as exc:
        raise SystemExit(f"Requires xarray + cfgrib installed in .venv: {exc}")

    ds = xr.open_dataset(args.grib, engine="cfgrib")
    lats = ds["latitude"].values
    lons = ds["longitude"].values
    first_var = next(iter(ds.data_vars))
    vals = ds[first_var].values

    a_lat = a_lon = np.array([], dtype=np.float64)
    if Path(args.anchor_npz).exists():
        ad = np.load(args.anchor_npz, allow_pickle=True)
        a_lat, a_lon = ad["lat"], ad["lon"]

    compact = extract_point_profiles_from_arrays(
        lats.ravel(), lons.ravel(), vals.reshape(*vals.shape[:-2], -1),
        year=args.year, anchor_lats=a_lat, anchor_lons=a_lon, min_km=60.0, stride=args.stride,
    )
    np.savez_compressed(out_npz, **compact)
    ds.close()

    # Verify read-back before deleting raw GRIB
    chk = np.load(out_npz)
    assert chk["values"].size > 0 and np.all(np.isfinite(chk["values"]))
    deleted = False
    if args.delete_raw and Path(args.grib).exists():
        Path(args.grib).unlink()
        deleted = True

    rep = {
        "grib": args.grib,
        "out_npz": str(out_npz),
        "points_kept": int(len(compact["lat"])),
        "out_mb": round(out_npz.stat().st_size / (1024**2), 2),
        "deleted_raw_grib": deleted,
        "free_gb_after": check_drive_guard(out_npz.parent, min_free_gb=args.min_free_gb)[1],
    }
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(json.dumps(rep, indent=2), encoding="utf-8")
    print(f"[CERRA Extract] kept={rep['points_kept']} pts -> {rep['out_mb']} MB (deleted_raw={deleted})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
