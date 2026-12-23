"""V3 s2.05: shipping CI gate (bundle < 75,000,000 bytes, 4-thread M=100 P95 latency < 250 ms, M=1 == member 0 of M=100)."""
import os
import subprocess
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, "scripts", "global", "v3_s205_ship_gate.py")
ENV = dict(os.environ, PYTHONPATH=ROOT, CUDA_VISIBLE_DEVICES="-1")


def test_s205_selfcheck():
    r = subprocess.run([sys.executable, SCRIPT, "--selfcheck"], cwd=ROOT, capture_output=True, text=True, timeout=120, env=ENV)
    assert r.returncode == 0 and "selfcheck ok" in r.stdout, r.stderr[-2000:]


@pytest.mark.skipif(not os.path.isdir(os.path.join(ROOT, "models", "global", "bundle_v3")), reason="no served bundle")
def test_s205_ship_gate_passes():
    r = subprocess.run([sys.executable, SCRIPT, "--nolog", "--runs", "20"], cwd=ROOT, capture_output=True, text=True, timeout=900, env=ENV)
    assert r.returncode == 0 and "RESULT s2.05 shipping gate: PASS" in r.stdout, r.stdout[-3000:] + r.stderr[-2000:]
