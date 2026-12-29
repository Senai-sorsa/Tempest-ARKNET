#!/usr/bin/env python3
"""Master 189-Anchor Spatial LSO & <= 2018 Temporal Firewall (Track 1 + Track 5A + Track 2).

Enforces:
  - min_haversine_km > 50.0 km for in-situ stations (> 60.0 km for gridded columns)
  - Explicit judge site-ID blocklist (US-PFa, FI-Sod, IT-Isp, SE-Nor, SE-Svb, SE-Htm)
  - max_timestamp <= 2018-12-31T23:59:59Z for all <= 2018 screen ingests
  - pretrained_max_year <= 2018 (blocks TESSERA v1.1 etc.)
"""
import numpy as np

EARTH_R_KM = 6371.0088
BLOCKED_SITE_IDS = frozenset({"US-PFa", "FI-Sod", "IT-Isp", "SE-Nor", "SE-Svb", "SE-Htm"})


def haversine_km(lat1, lon1, lat2, lon2):
    """Vectorized great-circle distance in km. lat1/lon1: (N,), lat2/lon2: (M,) -> (N, M)."""
    p1 = np.radians(np.asarray(lat1, dtype=np.float64))[:, None]
    l1 = np.radians(np.asarray(lon1, dtype=np.float64))[:, None]
    p2 = np.radians(np.asarray(lat2, dtype=np.float64))[None, :]
    l2 = np.radians(np.asarray(lon2, dtype=np.float64))[None, :]
    dp = p2 - p1
    dl = l2 - l1
    a = np.sin(dp / 2.0) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(dl / 2.0) ** 2
    return 2.0 * EARTH_R_KM * np.arcsin(np.sqrt(np.clip(a, 0.0, 1.0)))


def filter_lso_clean(lats, lons, anchor_lats, anchor_lons, min_km: float = 50.0, site_ids=None):
    """Return boolean mask of candidate points strictly outside `min_km` of all judge anchors
    and not in BLOCKED_SITE_IDS."""
    lats = np.asarray(lats, dtype=np.float64)
    lons = np.asarray(lons, dtype=np.float64)
    if len(anchor_lats) == 0:
        keep = np.ones(len(lats), dtype=bool)
    else:
        d = haversine_km(lats, lons, anchor_lats, anchor_lons)
        keep = d.min(axis=1) > float(min_km)
    if site_ids is not None:
        id_ok = np.array([str(s) not in BLOCKED_SITE_IDS for s in site_ids], dtype=bool)
        keep &= id_ok
    return keep


def assert_lso_clean(lats, lons, anchor_lats, anchor_lons, min_km: float = 50.0, site_ids=None):
    keep = filter_lso_clean(lats, lons, anchor_lats, anchor_lons, min_km=min_km, site_ids=site_ids)
    n_bad = int((~keep).sum())
    if n_bad > 0:
        raise ValueError(f"LSO Firewall violation: {n_bad} candidate rows within <= {min_km} km or blocked site ID")
    return True


def assert_max_year_le2018(timestamps, max_year: int = 2018):
    """Assert every ISO timestamp / numpy datetime64 / integer year is <= max_year."""
    arr = np.asarray(timestamps)
    if arr.size == 0:
        return True
    if np.issubdtype(arr.dtype, np.integer):
        yr = arr
    else:
        dt = arr.astype("datetime64[Y]")
        yr = dt.astype(int) + 1970
    mx = int(np.max(yr))
    if mx > max_year:
        raise ValueError(f"Temporal Firewall violation: max year {mx} > {max_year}")
    return True


def assert_pretrained_cutoff(pretrained_max_year: int, max_year: int = 2018):
    if int(pretrained_max_year) > int(max_year):
        raise ValueError(f"Pretrained temporal leak: {pretrained_max_year} > {max_year}")
    return True
