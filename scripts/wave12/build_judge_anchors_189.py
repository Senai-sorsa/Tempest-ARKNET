#!/usr/bin/env python3
"""Wave 1 (Phase 1): Build Master 189-Anchor LSO Exclusion Table (Read-Only Coordinate Lookup).

Extracts ONLY (site_id, lat, lon, source) exclusion coordinates from public judge metadata
(tall_towers, b5, and read-only lat/lon from configs/global_holdout.toml if present) into:
  - data/kit/track5a/judge_anchors_189.csv
  - data/kit/track5a/judge_anchors_189.npz

Strict rules:
  - NEVER modifies configs/global_holdout.toml.
  - NEVER reads or writes target observations, timestamps >= 2024, or holdout values.
  - Always includes the 6 explicit blocked flux-tower site IDs (US-PFa, FI-Sod, IT-Isp, SE-Nor, SE-Svb, SE-Htm).
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

EXPLICIT_BLOCKED_SITES = [
    ("US-PFa", 45.9459, -90.2723, "explicit_blocklist"),
    ("FI-Sod", 67.3624, 26.6386, "explicit_blocklist"),
    ("IT-Isp", 45.8126, 8.6336, "explicit_blocklist"),
    ("SE-Nor", 60.0865, 17.4795, "explicit_blocklist"),
    ("SE-Svb", 64.2561, 19.7745, "explicit_blocklist"),
    ("SE-Htm", 56.0976, 13.4189, "explicit_blocklist"),
]


def _holdout_places(repo_root: Path) -> list[tuple[str, float, float, str]]:
    """Coordinates of the locked places (named sites + held IGRA stations), read-only, by the repo's own reader."""
    toml, igra = repo_root / "configs" / "global_holdout.toml", repo_root / "data/raw/igra_list/igra2-station-list.txt"
    if not (toml.exists() and igra.exists()):
        return []
    from tempest.geo.holdout import places
    lat, lon, _ = places(str(toml), str(igra))
    return [(f"holdout_{i}", float(la), float(lo), "global_holdout") for i, (la, lo) in enumerate(zip(lat, lon))]


def _from_csv(path: Path, tag: str, sid: str, lat: str, lon: str, only: tuple[str, str] | None = None) -> list[tuple[str, float, float, str]]:
    """One row per site of a metadata table: id and position only."""
    if not path.exists():
        return []
    with path.open(encoding="utf-8-sig", newline="") as f:
        rows = {r[sid]: (r[sid], float(r[lat]), float(r[lon]), tag) for r in csv.DictReader(f) if only is None or r[only[0]] == only[1]}
    return list(rows.values())


def build_anchors(
    repo_root: Path,
    out_csv: Path,
    out_npz: Path,
    include_holdout_coords: bool = True,
) -> dict:
    rows: list[tuple[str, float, float, str]] = list(EXPLICIT_BLOCKED_SITES)
    sources_used = ["explicit_blocklist"]

    if include_holdout_coords:
        gh_rows = _holdout_places(repo_root)
        if gh_rows:
            rows.extend(gh_rows)
            sources_used.append("configs/global_holdout.toml(coords_only)")

    # judge = 125 GHCNh stations + the tall towers (all 207 in the index, a superset of the ones scored) + the b5 balloon stations
    counts = {}
    for rel, spec in {
        "data/kit/rebuild/b5_cases.csv": ("b5", "station", "lat", "lon"),
        "data/raw/ghcnh/stations.csv": ("ghcnh_judge", "id", "lat", "lon", ("role", "judge")),
        "data/raw/tall_towers/0-INDEX_public.csv": ("tall_towers", "Name", "Latitude", "Longitude"),
    }.items():
        ext = _from_csv(repo_root / rel, *spec)
        counts[spec[0]] = len(ext)
        if ext:
            rows.extend(ext)
            sources_used.append(rel)

    # Deduplicate by (site_id, rounded lat, rounded lon)
    dedup: dict[tuple[str, float, float], str] = {}
    for sid, la, lo, src in rows:
        key = (str(sid), round(float(la), 4), round(float(lo), 4))
        if key not in dedup:
            dedup[key] = src

    final_rows = [(k[0], k[1], k[2], v) for k, v in sorted(dedup.items())]
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    with out_csv.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["site_id", "lat", "lon", "source"])
        w.writerows(final_rows)

    out_npz.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(
        out_npz,
        site_id=np.array([r[0] for r in final_rows], dtype=object),
        lat=np.array([r[1] for r in final_rows], dtype=np.float64),
        lon=np.array([r[2] for r in final_rows], dtype=np.float64),
        source=np.array([r[3] for r in final_rows], dtype=object),
    )

    return {
        "anchor_count": len(final_rows),
        "sources_used": sources_used,
        "sites_per_source": counts,
        "missing_sources": [k for k, v in counts.items() if not v],
        "out_csv": str(out_csv),
        "out_npz": str(out_npz),
        "blocked_site_ids_present": all(
            any(r[0] == b[0] for r in final_rows) for b in EXPLICIT_BLOCKED_SITES
        ),
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Build Master LSO Judge Anchor exclusion table (coords only).")
    ap.add_argument("--repo-root", default=".")
    ap.add_argument("--out-csv", default="data/kit/track5a/judge_anchors_189.csv")
    ap.add_argument("--out-npz", default="data/kit/track5a/judge_anchors_189.npz")
    ap.add_argument("--no-holdout-toml", action="store_true", help="Skip reading coords from global_holdout.toml")
    ap.add_argument("--out", default="", help="Optional JSON receipt ($OUT.json)")
    args = ap.parse_args(argv)

    rep = build_anchors(
        Path(args.repo_root),
        Path(args.out_csv),
        Path(args.out_npz),
        include_holdout_coords=not args.no_holdout_toml,
    )
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(json.dumps(rep, indent=2), encoding="utf-8")
    print(f"[LSO Anchors] Built {rep['anchor_count']} exclusion anchors from {rep['sources_used']}")
    if rep["missing_sources"]:        # a filter without its judges would pass everything
        print(f"[LSO Anchors] MISSING judge sources: {rep['missing_sources']}")
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
