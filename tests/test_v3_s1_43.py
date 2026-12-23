import importlib.util
import os
import sys


def test_trop_warp_selftest():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    sys.path[:0] = [root, os.path.join(root, "scripts", "global")]
    spec = importlib.util.spec_from_file_location("v3_trop_warp", os.path.join(root, "scripts", "global", "v3_trop_warp.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    m.selftest()
