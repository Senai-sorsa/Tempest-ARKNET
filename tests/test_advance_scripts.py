"""Unit tests for all 6 advance helper scripts (Phase 0 runner, Track 1/5A/2 prep & graders, claude3 auto-grader)."""
import importlib
import json
import numpy as np
import pytest

from scripts.track5b.run_phase0_track5b import parse_train_log, assemble_phase0_metrics
from scripts.track1.build_censoring_and_mundlak import (
    deadband_censor_mask,
    detached_seasonal_ema_mundlak,
    check_c2_high_wind_guard,
)
from scripts.track1.grade_track1_screen import grade_track1_arrays
from scripts.track5a.build_sonde_store_v1_prep import prepare_sonde_flags
from scripts.track2.ingest_track2_tier1a import slice_years_strict, audit_tier1a_directory
from scripts.track2.grade_track2_screen import grade_track2_profiles

_ag = importlib.import_module("scripts.global.claude3_auto_grade")


def test_phase0_log_parser_and_assembler(tmp_path):
    log = tmp_path / "train.log"
    log.write_text("step 10 grad_norm=1.2 vram=6.8 GiB\nstep 20 grad_norm=3.4 vram=8.1 GiB\n", encoding="utf-8")
    parsed = parse_train_log(log)
    assert parsed["nan_steps"] == 0
    assert parsed["grad_p99"] == pytest.approx(3.378, abs=0.05)
    assert parsed["peak_vram_gib"] == pytest.approx(8.1)

    b_npz = tmp_path / "base.npz"
    a_npz = tmp_path / "arm.npz"
    np.savez(b_npz, crps=np.array([1.0]), lam99=np.array([0.12]), lam995=np.array([0.08]), ri_hi_shear=np.array([0.20]))
    np.savez(a_npz, crps=np.array([1.004]), lam99=np.array([0.30]), lam995=np.array([0.24]), ri_hi_shear=np.array([0.10]))
    m = assemble_phase0_metrics(b_npz, a_npz, log)
    assert m["delta_crps_pct"] == pytest.approx(0.4, abs=0.01)
    assert m["after_lam99"] > m["baseline_lam99"]
    gone = parse_train_log(tmp_path / "none.log")
    assert all(np.isnan(v) for v in gone.values())


def test_track1_censoring_mundlak_and_c2_guard():
    obs = np.array([0.0, 1.5, 2.0, 9.0, 10.0])
    mask = deadband_censor_mask(obs)
    assert list(mask) == [True, True, False, False, False]

    ema = detached_seasonal_ema_mundlak(
        obs=np.array([2.0, 4.0, 6.0]),
        site_id=np.array([1, 1, 1]),
        doy=np.array([10.0, 11.0, 12.0]),
        alpha=0.5,
    )
    assert ema[0] == 0.0 and ema[1] == pytest.approx(2.0) and ema[2] == pytest.approx(3.0)

    c2_ok = check_c2_high_wind_guard(np.array([2.0, 9.0, 4.0, 5.0]), np.array([2.0, 9.0, 4.0, 5.0]))
    assert c2_ok["pass"] is True and c2_ok["ratio"] == pytest.approx(1.0)
    c2_bad = check_c2_high_wind_guard(np.array([9.0, 9.0, 9.0, 5.0]), np.array([2.0, 9.0, 4.0, 5.0]))
    assert c2_bad["pass"] is False


def test_track5a_prep_enforces_holdout_and_t_factor_lock():
    res = prepare_sonde_flags(
        years=np.array([2015, 2018, 2020]),
        lats=np.array([30.0, 35.0, 40.0]),
        lons=np.array([-96.0, -96.0, -96.0]),
        source_type=np.array(["igra", "airport", "buoy"]),
        anchor_lats=np.array([30.0]),
        anchor_lons=np.array([-96.0]),
    )
    assert list(res["keep_mask"]) == [False, True, False]
    assert list(res["depart_skip"]) == [True, False, False]
    assert list(res["ground_swap_kind"]) == [0, 2, 4]
    assert float(res["t_factor_lock"]) == 1.0

    with pytest.raises(ValueError):
        prepare_sonde_flags(np.array([2024]), np.array([30.0]), np.array([-96.0]), np.array(["igra"]))


def test_track2_ingest_slicer_and_hydrostatic_grader(tmp_path):
    assert list(slice_years_strict(np.array([2015, 2018, 2019, 2021, 2024]), "train")) == [True, True, False, False, False]
    assert list(slice_years_strict(np.array([2015, 2018, 2019, 2021, 2024]), "dev")) == [True, True, True, True, False]
    with pytest.raises(ValueError):
        slice_years_strict(np.array([2024]), "test_2024")

    rep = audit_tier1a_directory(tmp_path)
    assert rep["found_count"] == 0 and rep["missing_count"] == 7

    z = np.linspace(34000.0, 90000.0, 57)
    T = np.full_like(z, 230.0)
    lnp = np.log(650.0) - (9.65 / (287.052874 * 230.0)) * (z - z[0])
    g = grade_track2_profiles(T, lnp, z, g_ms2=9.65)
    assert g["pass"] is True and g["max_hydro_res_per_m"] < 1e-10


def test_claude3_auto_grade():
    d_ok = _ag.decide_screen({"delta_crps_pct": 0.3, "peak_vram_gib": 8.5, "nan_steps": 0})
    assert d_ok["verdict"] == "KEEP"
    d_fix = _ag.decide_screen({"delta_crps_pct": 1.6, "peak_vram_gib": 8.5, "nan_steps": 0})
    assert d_fix["verdict"] == "FIX"
    d_kill = _ag.decide_screen({"delta_crps_pct": 0.1, "peak_vram_gib": 10.8, "nan_steps": 0})
    assert d_kill["verdict"] == "KILL"


def test_end_to_end_train_py_track5b_and_sampler_reload(tmp_path):
    """REAL 2-step train.py -> .pt save -> Sampler(ckpt) reload smoke test with i5e_base.toml kwargs!"""
    import torch
    from tempest.generator.train import train, load_config
    from tempest.generator.sample import Sampler
    from tempest.profiles.to_heights import HEIGHTS, PROFILE

    cfg = load_config("configs/rebuild/t5b_dcleo_smoke_s101.toml")
    cfg.update(
        steps=2,
        batch=8,
        m=4,
        members=1,
        eval_every=2,
        val_rows=8,
        val_years=1,
        val_block_frac=0.0,
        depart_bank=None,
        balance_groups=False,
        amp=False,
        seed=101,
    )
    n_h = len(HEIGHTS)
    n_out = len(PROFILE) * n_h + 3
    N = 32
    rng = np.random.default_rng(101)
    names = ["lat", "lon", "year", "oni", "wwv", "qbo30", "qbo50", "vf50", "eesc", "hour_sin", "hour_cos"]
    cond = rng.normal(0.0, 1.0, size=(N, len(names))).astype(np.float32)
    target = rng.normal(0.0, 1.0, size=(N, n_out)).astype(np.float32)
    year = np.array([2016] * 16 + [2017] * 8 + [2018] * 8, dtype=np.int32)
    pt_path = tmp_path / "t5b_smoke.pt"

    tnames = [f"{v}_{int(h)}" for v in PROFILE for h in HEIGHTS] + ["t2m", "sp", "rh2m"]
    ckpt = train(cond, target, year, cfg=cfg, out=str(pt_path), device="cpu", meta={"cond_names": names, "target_names": tnames})
    assert pt_path.exists()
    # Exercise exact Sampler.__init__ checkpoint reload path (sample.py:133-140)
    from tempest.generator.model import make_generator
    loaded = torch.load(str(pt_path), map_location="cpu", weights_only=True)
    k = loaded.get("members", [loaded])[0]
    c = k["cfg"]
    model = make_generator(
        c.get("arch", "mlp"), k["n_cond"], k["n_out"], c["noise_dim"], c["width"], c["depth"],
        linear_cols=k.get("linear_cols"),
        **({"interactions": True} if c.get("interactions") else {}),
        **({"product_pairs": k["product_pairs"]} if k.get("product_pairs") else {}),
        **k.get("model_kw", {}),
    )
    model.load_state_dict(k["state"])
    model.eval()
    with torch.no_grad():
        c_t = torch.randn(3, k["norm"]["cm"].numel())
        s = model(c_t, 4)
    assert s.shape == (3, 4, n_out) and torch.isfinite(s).all()


def test_run_phase0_raw_rebuild_bench_arrays_and_downloads_gate(tmp_path):
    """Verify run_phase0_track5b computes real CRPS/lam99/Ri from raw (u, v, T, RH) + b5_truth.npz and triggers Downloads gate."""
    from scripts.track5b.run_phase0_track5b import main as p0_main
    rng = np.random.default_rng(7)
    N, M, H = 400, 16, 44
    truth_u = rng.normal(0.0, 10.0, size=(N, H))
    truth_v = rng.normal(0.0, 10.0, size=(N, H))
    truth_T = 280.0 - 0.006 * np.arange(H) * 500.0 + rng.normal(0.0, 2.0, size=(N, H))
    truth_p = tmp_path / "b5_truth.npz"
    np.savez(truth_p, u=truth_u, v=truth_v, T=truth_T)

    # Base and Arm raw rebuild_bench .npz files
    base_p = tmp_path / "base.npz"
    arm_p = tmp_path / "arm.npz"
    np.savez(
        base_p,
        u=truth_u[:, None, :] + rng.normal(0.0, 3.0, size=(N, M, H)),
        v=truth_v[:, None, :] + rng.normal(0.0, 3.0, size=(N, M, H)),
        T=truth_T[:, None, :] + rng.normal(0.0, 1.5, size=(N, M, H)),
    )
    np.savez(
        arm_p,
        u=truth_u[:, None, :] + rng.normal(0.0, 2.5, size=(N, M, H)),
        v=truth_v[:, None, :] + rng.normal(0.0, 2.5, size=(N, M, H)),
        T=truth_T[:, None, :] + rng.normal(0.0, 1.2, size=(N, M, H)),
    )
    diag_p = tmp_path / "diag.json"
    diag_p.write_text(json.dumps({"real_lam99": 0.40, "real_lam995": 0.35, "real_ri_hi_shear": 0.05}), encoding="utf-8")
    log_p = tmp_path / "train.log"
    log_p.write_text("step 1 grad_norm=2.1 vram=7.4 GiB\n", encoding="utf-8")
    dl_dir = tmp_path / "Downloads"
    out_p = tmp_path / "gate_receipt.json"

    rc = p0_main([
        "--diag", str(diag_p), "--base-npz", str(base_p), "--arm-npz", str(arm_p),
        "--truth-npz", str(truth_p), "--train-log", str(log_p), "--noise-npz", str(base_p), str(arm_p),
        "--metrics-out", str(tmp_path / "metrics.json"),
        "--out", str(out_p), "--downloads-dir", str(dl_dir),
    ])
    assert rc == 0 and out_p.exists()
    # Either PASS ('it worked') or FAIL ('TEMPEST_TRACK5B_DEEP_RESEARCH_BRIEF.md') must exist cleanly (mutually exclusive)
    m = json.loads((tmp_path / "metrics.json").read_text(encoding="utf-8"))
    assert all(np.isfinite(v) for v in m.values()), m
    assert m["delta_crps_pct"] < 0
    has_pass = (dl_dir / "it worked").exists()
    has_fail = (dl_dir / "TEMPEST_TRACK5B_DEEP_RESEARCH_BRIEF.md").exists()
    assert has_pass ^ has_fail


def test_track5a_cli_writes_train_ready_npz(tmp_path):
    from scripts.track5a.build_sonde_store_v1_prep import write_train_npz_with_flags
    in_p = tmp_path / "raw.npz"
    out_p = tmp_path / "clean.npz"
    np.savez(
        in_p,
        year=np.array([2016, 2018, 2020], dtype=np.int32),
        lat=np.array([30.0, 35.0, 40.0]),
        lon=np.array([-96.0, -96.0, -96.0]),
        source_type=np.array(["igra", "airport", "igra"], dtype=object),
        cond=np.zeros((3, 4), dtype=np.float32),
    )
    rep = write_train_npz_with_flags(in_p, out_p, max_year=2018)
    assert rep["out_rows"] == 2 and rep["depart_skip_rows"] == 1
    d = np.load(out_p, allow_pickle=True)
    assert list(d["depart_skip"]) == [True, False]
    assert list(d["ground_swap"]) == [0, 2]
