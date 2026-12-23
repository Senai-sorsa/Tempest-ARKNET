"""V3 s1.53: QBO / F10.7 parsers keep only years up to 2023 and map missing values to NaN."""
import importlib.util
import pathlib

p = pathlib.Path(__file__).resolve().parents[1] / "scripts/global/build_qbo_f107.py"
spec = importlib.util.spec_from_file_location("build_qbo_f107", p)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


def test_selftest():
    m.selftest()


def test_gap_selftest():
    q = pathlib.Path(__file__).resolve().parents[1] / "scripts/global/f1a_gap_s1_53.py"
    s = importlib.util.spec_from_file_location("f1a_gap_s1_53", q)
    g = importlib.util.module_from_spec(s)
    s.loader.exec_module(g)
    g.selftest()
