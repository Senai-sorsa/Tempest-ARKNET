"""V3 s2.14: DoL-Surface judge self-check (blend / taper layout, FIT bias and sd calibration, missing reading leaves a case alone)."""
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_s214_script_selfcheck():
    r = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "global", "v3_s214_dol_surface.py"), "--selfcheck"],
                       cwd=ROOT, capture_output=True, text=True, timeout=300, env=dict(os.environ, PYTHONPATH=ROOT))
    assert r.returncode == 0 and "selfcheck ok" in r.stdout, r.stderr[-2000:]
