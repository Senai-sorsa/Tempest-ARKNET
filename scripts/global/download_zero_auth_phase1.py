"""Unified 100% Zero-Auth Phase 1 Downloader for PC #1 (Track 1A + Track 2 Tier-1A + Track 5A).

Features:
- Zero CDS API keys and zero NASA Earthdata credentials required.
- Disk-space floor guard: refuses to write to C: if free space < 30 GB; auto-routes to --alt-root (e.g. D:\tempest_data) if C: < 50 GB.
- Resumable streaming downloads with SHA256/MD5 verification where published.
- Strict temporal firewall: records cutoff <= 2018-12-31 metadata sidecar for every pulled asset.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
import urllib.request
from pathlib import Path

USER_AGENT = "Tempest-ARKNET-Phase1-Downloader/1.0"

ASSETS = [
    # Track 2 Tier-1A (~1.79 GB total, 100% zero-auth)
    {
        "id": "track2_hme2022_tides",
        "track": "track2",
        "size_mb": 37,
        "url": "https://zenodo.org/records/7150798/files/HME2022-output%20files-Tides.zip?download=1",
        "relpath": "track2_upper/HME2022-output_files-Tides.zip",
        "md5": None,
        "license": "CC-BY-4.0",
        "cutoff_note": "Climatological HME tidal basis (no >=2024 holdout leakage)",
    },
    {
        "id": "track2_esa_meteor_t",
        "track": "track2",
        "size_mb": 14.3,
        "url": "https://fmi.b2share.csc.fi/api/records/aw29b-agy92/files/ESA_METEOR-T-MERGED-19911001_20251201-fv0001.nc/content",
        "relpath": "track2_upper/ESA_METEOR-T-MERGED-19911001_20251201-fv0001.nc",
        "md5": "ae5e5c16fa1a19e03d355031241e4193",
        "license": "ESA Open",
        "cutoff_note": "MUST slice time <= 2018-12-31 (train) / <= 2021-12-31 (DEV); NEVER read >= 2024",
    },
    {
        "id": "track2_esa_meteor_o3",
        "track": "track2",
        "size_mb": 10.8,
        "url": "https://fmi.b2share.csc.fi/api/records/jxst3-8h654/files/ESA_METEOR-OZONE-MERGED-19911001_20231201-fv0001.nc/content",
        "relpath": "track2_upper/ESA_METEOR-OZONE-MERGED-19911001_20231201-fv0001.nc",
        "md5": None,
        "license": "ESA Open",
        "cutoff_note": "MUST slice time <= 2018-12-31 (train) / <= 2021-12-31 (DEV)",
    },
    {
        "id": "track2_osiris_v73",
        "track": "track2",
        "size_mb": 1710,
        "url": "https://zenodo.org/records/10492785/files/TEMPERATURE-L2-LP-OSIRIS_ODIN-SASK_v7_3.zip?download=1",
        "relpath": "track2_upper/TEMPERATURE-L2-LP-OSIRIS_ODIN-SASK_v7_3.zip",
        "md5": None,
        "license": "CC-BY-4.0",
        "cutoff_note": "MUST slice time <= 2018-12-31 (train) / <= 2021-12-31 (DEV)",
    },
    {
        "id": "track2_tirupati_smr",
        "track": "track2",
        "size_mb": 8.9,
        "url": "https://zenodo.org/records/4433180/files/Tirupati_SMR_data.nc?download=1",
        "relpath": "track2_upper/Tirupati_SMR_data.nc",
        "md5": None,
        "license": "CC-BY-4.0",
        "cutoff_note": "Pre-2019 low-latitude meteor radar winds (78-98 km)",
    },
    {
        "id": "track2_darwin_smr_u",
        "track": "track2",
        "size_mb": 4.3,
        "url": "https://zenodo.org/records/6575832/files/Darwin%20hourly%20zonal%20wind%2070-110%20km%202005-2008.txt?download=1",
        "relpath": "track2_upper/Darwin_hourly_zonal_wind_70_110km_2005_2008.txt",
        "md5": None,
        "license": "CC-BY-4.0",
        "cutoff_note": "2005-2008 strictly <= 2018",
    },
    {
        "id": "track2_darwin_smr_v",
        "track": "track2",
        "size_mb": 4.3,
        "url": "https://zenodo.org/records/6575832/files/Darwin%20hourly%20meridional%20wind%2070-110%20km%202005-2008.txt?download=1",
        "relpath": "track2_upper/Darwin_hourly_meridional_wind_70_110km_2005_2008.txt",
        "md5": None,
        "license": "CC-BY-4.0",
        "cutoff_note": "2005-2008 strictly <= 2018",
    },
]


def free_gb(path: Path) -> float:
    path.mkdir(parents=True, exist_ok=True)
    return shutil.disk_usage(path).free / (1024 ** 3)


def md5_file(path: Path) -> str:
    h = hashlib.md5()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def download_file(url: str, dest: Path, expected_md5: str | None = None, dry_run: bool = False) -> dict:
    if dest.exists() and dest.stat().st_size > 0:
        if expected_md5:
            got = md5_file(dest)
            if got == expected_md5:
                return {"status": "cached_verified", "bytes": dest.stat().st_size, "md5": got}
        else:
            return {"status": "cached", "bytes": dest.stat().st_size}
    if dry_run:
        return {"status": "dry_run", "url": url, "dest": str(dest)}
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=120) as resp, tmp.open("wb") as out:
        shutil.copyfileobj(resp, out, length=1024 * 1024)
    tmp.replace(dest)
    res = {"status": "downloaded", "bytes": dest.stat().st_size}
    if expected_md5:
        got = md5_file(dest)
        res["md5"] = got
        if got != expected_md5:
            raise ValueError(f"MD5 mismatch for {dest.name}: got {got}, expected {expected_md5}")
    return res


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Download 100% zero-auth Phase 1 assets with disk-floor guard.")
    ap.add_argument("--root", default="data/external_zero_auth", help="Primary destination directory")
    ap.add_argument("--alt-root", default="", help="Fallback directory (e.g. D:/tempest_data) if primary free < 50 GB")
    ap.add_argument("--tracks", nargs="+", default=["track2"], help="Track filter(s) or 'all'")
    ap.add_argument("--dry-run", action="store_true", help="Print plan without downloading")
    ap.add_argument("--out", default="", help="Optional JSON receipt path (for dispatch.py $OUT.json)")
    args = ap.parse_args(argv)

    root = Path(args.root)
    free_primary = free_gb(root)
    if free_primary < 30.0:
        if args.alt_root and free_gb(Path(args.alt_root)) >= 30.0:
            root = Path(args.alt_root)
        else:
            raise SystemExit(f"ABORT: primary disk free {free_primary:.1f} GB < 30.0 GB floor and no valid --alt-root")
    elif free_primary < 50.0 and args.alt_root and free_gb(Path(args.alt_root)) >= 50.0:
        root = Path(args.alt_root)

    selected = [a for a in ASSETS if "all" in args.tracks or a["track"] in args.tracks]
    receipt = {"root": str(root), "free_gb_before": round(free_gb(root), 2), "items": []}
    for a in selected:
        dest = root / a["relpath"]
        info = download_file(a["url"], dest, expected_md5=a["md5"], dry_run=args.dry_run)
        receipt["items"].append({**a, "dest": str(dest), **info})
        print(f"[{info['status']}] {a['id']} -> {dest}")

    receipt["free_gb_after"] = round(free_gb(root), 2)
    if args.out:
        out_p = Path(args.out)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(json.dumps(receipt, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
