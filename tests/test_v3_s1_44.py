"""V3 s1.44: KHI relaxation screen keeps momentum, removes stable Ri < 0.25 layers, leaves calm profiles alone."""
import importlib.util
import pathlib

p = pathlib.Path(__file__).resolve().parents[1] / "scripts/global/v3_khi_screen.py"
spec = importlib.util.spec_from_file_location("v3_khi_screen", p)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


def test_selftest():
    m.selftest()


def test_stab_score_selftest():
    import sys
    sys.path.insert(0, str(p.parent))
    q = p.parent / "v3_stab_score.py"
    s = importlib.util.spec_from_file_location("v3_stab_score", q)
    mod = importlib.util.module_from_spec(s)
    s.loader.exec_module(mod)
    mod.selftest()
