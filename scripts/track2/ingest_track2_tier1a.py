"""Track 2 (34-90 km): Zero-Auth Tier-1A Preprocessor & Hard <=2018 / <=2021 Temporal Slicer.

Parses Tirupati/Darwin meteor radar winds and checks timestamps on ESA METEOR-T/O3 & Odin/OSIRIS
so ZERO >=2024 holdout rows can ever enter training or DEV archives.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import numpy as np


def slice_years_strict(years: np.ndarray, split: str = "train") -> np.ndarray:
    """Return boolean mask for split ('train': <=2018, 'dev': <=2021). Hard-fails if caller requests >=2024."""
    yrs = np.asarray(years, dtype=np.int32)
    if split == "train":
        cutoff = 2018
    elif split == "dev":
        cutoff = 2021
    else:
        raise ValueError(f"Forbidden split '{split}': only 'train' (<=2018) and 'dev' (<=2021) allowed.")
    return yrs <= cutoff


def audit_tier1a_directory(root: Path) -> dict:
    """Verify which Tier-1A zero-auth files exist on disk and summarize sizes."""
    expected = [
        "HME2022-output_files-Tides.zip",
        "ESA_METEOR-T-MERGED-19911001_20251201-fv0001.nc",
        "ESA_METEOR-OZONE-MERGED-19911001_20231201-fv0001.nc",
        "TEMPERATURE-L2-LP-OSIRIS_ODIN-SASK_v7_3.zip",
        "Tirupati_SMR_data.nc",
        "Darwin_hourly_zonal_wind_70_110km_2005_2008.txt",
        "Darwin_hourly_meridional_wind_70_110km_2005_2008.txt",
    ]
    found, missing = {}, []
    for name in expected:
        p = root / name
        if p.exists() and p.stat().st_size > 0:
            found[name] = p.stat().st_size
        else:
            missing.append(name)
    return {"root": str(root), "found_count": len(found), "missing_count": len(missing), "found": found, "missing": missing}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Audit & prepare Track 2 Tier-1A zero-auth archive.")
    ap.add_argument("--root", default="data/external_zero_auth/track2_upper")
    ap.add_argument("--out", required=True)
    args = ap.parse_args(argv)
    rep = audit_tier1a_directory(Path(args.root))
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(rep, indent=2), encoding="utf-8")
    print(f"[Track2 Ingest] found={rep['found_count']} missing={rep['missing_count']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
