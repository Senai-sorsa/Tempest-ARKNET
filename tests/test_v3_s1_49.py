"""V3 s1.49: gap-table metrics (inversion share, lapse, layer Ri share) and the headroom rule."""
import importlib.util
import pathlib

p = pathlib.Path(__file__).resolve().parents[1] / "scripts/global/v3_gap_table.py"
spec = importlib.util.spec_from_file_location("v3_gap_table", p)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


def test_selftest():
    m.selftest()
