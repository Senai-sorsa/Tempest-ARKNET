"""V3 s1.66: TEMPEST_LOAD_RAM=1 reads the dataset into RAM (GPFS lesson from the 2026-11 cluster run) with the same
values as the default memory maps; the GPU Grace templates turn it on."""
import pathlib

import numpy as np

from tempest.generator import train

ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_load_ram_same_values(tmp_path, monkeypatch):
    p = tmp_path / "d.npz"
    a = {"cond": np.arange(24, dtype=np.float32).reshape(6, 4), "year": np.arange(1990, 1996), "f": np.asfortranarray(np.ones((3, 2)))}
    np.savez(p, **a)
    monkeypatch.delenv("TEMPEST_LOAD_RAM", raising=False)
    mm = train._load_one(str(p))
    assert all(isinstance(v, np.memmap) for v in mm.values())
    monkeypatch.setenv("TEMPEST_LOAD_RAM", "1")
    ram = train._load_one(str(p))
    for k, v in a.items():
        assert not isinstance(ram[k], np.memmap) and ram[k].dtype == v.dtype
        np.testing.assert_array_equal(ram[k], mm[k])
        np.testing.assert_array_equal(ram[k], v)


def test_gpu_templates_load_ram_and_echo_env():
    for name in ("v3_grace_gx22le.slurm", "v3_grace_smoke.slurm"):
        s = (ROOT / "scripts/global" / name).read_text()
        assert "TEMPEST_LOAD_RAM=1" in s and "DATA=$DATA" in s, name
    assert "FLAGS=[$FLAGS]" in (ROOT / "scripts/global/v3_grace_f1a.slurm").read_text()
