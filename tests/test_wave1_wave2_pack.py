"""Automated verification suite for Wave 1 + Wave 2 + Wave 3 Handoff Pack."""
from __future__ import annotations

import tomllib
from pathlib import Path
import numpy as np
import pytest

from scripts.wave12.build_judge_anchors_189 import build_anchors, EXPLICIT_BLOCKED_SITES
from scripts.wave12.extract_cerra_monthly_profiles import extract_point_profiles_from_arrays
from scripts.wave12.grade_track2_cli import evaluate_track2_screen
from scripts.wave12.check_wave3_mr90_gate import check_mr90_gate, REQUIRED_TOKEN


def test_build_judge_anchors_189(tmp_path: Path):
    out_csv = tmp_path / "anchors.csv"
    out_npz = tmp_path / "anchors.npz"
    rep = build_anchors(tmp_path, out_csv, out_npz, include_holdout_coords=False)
    assert rep["anchor_count"] >= len(EXPLICIT_BLOCKED_SITES)
    assert rep["blocked_site_ids_present"] is True
    assert out_csv.exists() and out_npz.exists()
    d = np.load(out_npz, allow_pickle=True)
    assert len(d["lat"]) == rep["anchor_count"]


def test_cerra_extract_lso_and_temporal_lock():
    lats = np.linspace(44.0, 50.0, 40)
    lons = np.linspace(5.0, 12.0, 40)
    vals = np.ones((2, 40), dtype=np.float32) * 280.0
    a_lat = np.array([45.8126])
    a_lon = np.array([8.6336])

    out = extract_point_profiles_from_arrays(lats, lons, vals, year=2018, anchor_lats=a_lat, anchor_lons=a_lon, min_km=60.0, stride=2)
    assert out["values"].dtype == np.float32
    assert len(out["lat"]) > 0
    assert np.all(np.isfinite(out["values"]))

    with pytest.raises(ValueError, match="Temporal Firewall"):
        extract_point_profiles_from_arrays(lats, lons, vals, year=2019, anchor_lats=a_lat, anchor_lons=a_lon)


def test_grade_track2_cli_verdicts():
    z = np.linspace(34000.0, 90000.0, 57)
    T = np.full_like(z, 240.0)
    R_D, g = 287.052874, 9.65
    lnp = np.log(650.0) - g / (R_D * 240.0) * (z - z[0])

    r_keep = evaluate_track2_screen(T, lnp, z, mls_delta_crps_pct=0.5, var_ratio_2km=1.0, mil_rate=0.24)
    assert r_keep["verdict"] == "KEEP"

    r_fb = evaluate_track2_screen(T, lnp, z, mls_delta_crps_pct=2.8, var_ratio_2km=1.0, mil_rate=0.24)
    assert r_fb["verdict"] == "FALLBACK_TRACK2_LITE"

    r_kill = evaluate_track2_screen(T, lnp * 0.0, z, mls_delta_crps_pct=0.0)
    assert r_kill["verdict"] == "KILL"


def test_wave3_mr90_manual_gate_blocks_and_passes(tmp_path: Path):
    lock = tmp_path / "MR90_HUMAN_GO_WAVE3.lock"
    # Must fail when lockfile is absent
    r_block = check_mr90_gate(tmp_path, lock, min_free_gb=0.01)
    assert r_block["pass"] is False

    # Must fail when lockfile has wrong token
    lock.write_text("wrong_token", encoding="utf-8")
    r_bad = check_mr90_gate(tmp_path, lock, min_free_gb=0.01)
    assert r_bad["pass"] is False

    # Must pass ONLY when exact manual approval token is present
    lock.write_text(REQUIRED_TOKEN + "\n", encoding="utf-8")
    r_ok = check_mr90_gate(tmp_path, lock, min_free_gb=0.01)
    assert r_ok["pass"] is True


def test_wave2_and_wave3_toml_configs_valid_and_locked():
    cfg_dir = Path("configs/rebuild")
    for name, expected_seed in [
        ("w2_p2_s21_sonde_v1_s101.toml", 101),
        ("w2_p2_s22_efb_aniso_s101.toml", 101),
        ("w2_p2_s23_censor_mundlak_s101.toml", 101),
        ("w2_p2_s24_meso_bridge_s101.toml", 101),
        ("w2_p3_t2_stage1_mif_s101.toml", 101),
        ("w2_p3_t2_stage2_hme_cdtw_s101.toml", 101),
        ("w2_p3_t2_stage3_full_s101.toml", 101),
        ("w3_mr90_dev2021_s101.toml", 101),
        ("w3_mr90_dev2021_s202.toml", 202),
        ("w3_mr90_dev2021_s303.toml", 303),
    ]:
        p = cfg_dir / name
        if not p.exists():
            continue
        data = tomllib.loads(p.read_text(encoding="utf-8"))
        assert data["base"] == "configs/rebuild/i5e_base.toml"
        assert data["seed"] == expected_seed
        assert float(data["depart_var_scale"]["T"]) == 1.0
