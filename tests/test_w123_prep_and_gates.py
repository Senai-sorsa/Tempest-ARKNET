"""Wave 1-3 prep and gate scripts: balloon rows, calm-wind flags, 50 km rule, and that a failed gate leaves no $OUT.json. CPU only."""
import json
from pathlib import Path

import numpy as np
import pytest

from scripts.track5a.build_sonde_store_v1_prep import write_train_npz_with_flags
from scripts.wave12 import check_step_ready, check_wave3_mr90_gate

NAMES = np.array(["lat", "lon", "x"])
TN = np.array(["u_sfc10", "v_sfc10"])


def _set(path, lat, year, wind, **extra):
    n = len(lat)
    np.savez(path, cond=np.c_[lat, np.zeros(n), np.arange(n)].astype(np.float32), target=np.c_[wind, np.zeros(n)].astype(np.float32),
             year=np.array(year, np.int32), cond_names=NAMES, target_names=TN, rh_target=np.array("rh"), **extra)
    return path


def test_airport_rows_kinds_calm_and_50km(tmp_path):
    a = tmp_path / "anchors.npz"; np.savez(a, lat=np.array([40.0]), lon=np.array([0.0]))
    p = _set(tmp_path / "in.npz", [10, 20, 40.1, 40.1, 30], [2010, 2010, 2010, 2010, 2020], [1.0, 1.0, 5.0, 5.0, 5.0], ground_swap=np.array([1, 2, 2, 0, 2], np.int8))
    out = tmp_path / "out.npz"
    rep = write_train_npz_with_flags(p, out, 2018, a, surface_kind=3)
    d = np.load(out)
    assert d["year"].max() <= 2018 and rep["lso_dropped_rows"] == 1            # the airport row at 40.1 N goes, the ERA5 row there stays
    assert d["ground_swap"].tolist() == [1, 3, 0] and d["ground_swap_censored"].tolist() == [1, 5, 0]
    with pytest.raises(SystemExit):
        write_train_npz_with_flags(p, out, 2018, a)                            # never overwritten


def test_missing_anchor_file_stops(tmp_path):
    p = _set(tmp_path / "in.npz", [10], [2010], [1.0])
    with pytest.raises(SystemExit):
        write_train_npz_with_flags(p, tmp_path / "o.npz", 2018, tmp_path / "none.npz")


def test_failed_gates_leave_no_receipt(tmp_path):
    o = tmp_path / "r.json"
    assert check_step_ready.main(["--needs-file", str(tmp_path / "none"), "--out", str(o)]) == 2 and not o.exists()
    assert check_step_ready.main(["--min-top-km", "34", "--out", str(o)]) == 2 and not o.exists()
    assert check_wave3_mr90_gate.main(["--repo-root", str(tmp_path), "--lock-file", str(tmp_path / "no.lock"), "--out", str(o)]) == 2 and not o.exists()
    assert check_step_ready.main(["--needs-file", str(tmp_path), "--out", str(o)]) == 0 and json.loads(o.read_text())["ready"]


def test_queue_gates_are_roots():
    q = Path("wave1_to_3_pack/queues")
    if not q.exists():
        pytest.skip("pack not unpacked here")
    jobs = {j["id"]: j for f in q.glob("*.jsonl") for j in map(json.loads, filter(str.strip, f.read_text(encoding="utf-8").splitlines()))}

    def up(i, s):
        for d in jobs[i]["depends_on"]:
            if d not in s:
                s.add(d); up(d, s)
        return s
    for i in jobs:
        if i.startswith("w3_") and i != "w3_mr90_human_gate_check":
            assert "w3_mr90_human_gate_check" in up(i, set())
    for i, g in (("w2_p2_s22_efb_aniso_s101_train", "w2_p2_s22_ready"), ("w2_p2_s23_censor_mundlak_s101_train", "w2_p2_s23_ready"),
                 ("w2_p2_s24_meso_bridge_s101_train", "w2_p2_s24_ready"), ("w2_p3_t2_stage1_mif_s101_train", "w2_p3_ready")):
        assert g in up(i, set())
