"""V3 s2.02 (R-B1): the shipped global path runs with torch absent; a 0-80 km profile equals the torch-allowed run.

Torch is blocked by a meta_path finder (as test_site_shift_torch_free): sys.modules["torch"] = None, the plan's first
wording, trips scipy's array-api helper (it reads sys.modules["torch"].Tensor), which a machine without torch never sees.
"""
import json
import os
import subprocess
import sys

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUNDLE = os.path.join(ROOT, "models", "global", "bundle_v3", "generator_int8.onnx")

CODE = r'''
import sys, json
if sys.argv[1] == "block":
    class B:
        def find_spec(self, name, path=None, target=None):
            if name == "torch" or name.startswith("torch."):
                raise ModuleNotFoundError("blocked " + name)
    sys.meta_path.insert(0, B())
import pandas as pd
import tempest_arknet as ta
from tempest_arknet import api
site = ta.LaunchSite("probe", -25.0, 135.0, 300.0)
p = api.profile(site, pd.Timestamp("2023-07-01 12:00", tz="UTC"), top_m=80000, n=16, seed=3)
m = p.mean.select_dtypes("number")
out = {"cols": list(m.columns), "x": m.to_numpy().tolist(), "torch": "torch" in sys.modules, "q": p.info["quality"]}
if sys.argv[1] == "block":
    from tempest.generator import sample
    try:
        sample.Sampler({})
        out["sampler"] = "no-error"
    except ImportError as e:
        out["sampler"] = "ImportError"
print("JSON" + json.dumps(out))
'''


def _run(kind):
    env = dict(os.environ, PYTHONPATH=ROOT, CUDA_VISIBLE_DEVICES="-1")
    r = subprocess.run([sys.executable, "-c", CODE, kind], cwd=ROOT, env=env, capture_output=True, text=True, timeout=600)
    assert r.returncode == 0, r.stderr[-3000:]
    return json.loads(next(ln for ln in r.stdout.splitlines() if ln.startswith("JSON"))[4:])


@pytest.mark.skipif(not os.path.exists(BUNDLE), reason="global bundle_v3 not present")
def test_zero_torch_profile_0_80km_matches_torch_path():
    b, f = _run("block"), _run("free")
    assert not b["torch"]                                   # nothing on the path imported torch
    assert b["sampler"] == "ImportError"                    # the torch Sampler says so plainly instead of a NameError
    assert b["cols"] == f["cols"] and b["q"] == f["q"]
    xb, xf = np.asarray(b["x"]), np.asarray(f["x"])
    assert xb.shape == xf.shape and xb.shape[0] > 300       # 0-80 km at 250 m
    assert np.nanmax(xb[:, 0]) >= 79000
    ok = np.isfinite(xb).any(0)
    assert ok.sum() >= len(ok) - 2 and np.isfinite(xb[:, ok]).all()   # columns this path serves are finite at every height
    np.testing.assert_allclose(xb, xf, rtol=0, atol=1e-5, equal_nan=True)


def test_runtime_onnx_session_is_export_onnx_session():
    from tempest.runtime.onnx import session
    src = open(os.path.join(ROOT, "tempest", "export_onnx.py"), encoding="utf-8").read()
    assert "from tempest.runtime.onnx import session" in src  # old import path kept
    assert callable(session)
