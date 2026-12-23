"""V3 s1.51: seed-mixture member interleave and cov90."""
import importlib.util
import pathlib

p = pathlib.Path(__file__).resolve().parents[1] / "scripts/global/v3_seed_mix.py"
spec = importlib.util.spec_from_file_location("v3_seed_mix", p)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


def test_selftest():
    m.selftest()
