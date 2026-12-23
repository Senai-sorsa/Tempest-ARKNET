"""V3 s1.40: member low-level lapse quantile map is the identity when member and sonde quantiles agree, moves only 10-200 m."""
import importlib.util
import pathlib
import sys

p = pathlib.Path(__file__).resolve().parents[1] / "scripts/global/v3_lapse_map.py"
sys.path.insert(0, str(p.parent))
spec = importlib.util.spec_from_file_location("v3_lapse_map", p)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


def test_selftest():
    m.selftest()
