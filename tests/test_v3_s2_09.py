"""V3 s2.09: DoL v2 judge self-check (eigh path == inv path without QC, Huber rho, RTPS spread arithmetic)."""
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_s209_script_selfcheck():
    r = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "global", "v3_s209_dol_v2.py"), "--selfcheck"],
                       cwd=ROOT, capture_output=True, text=True, timeout=300, env=dict(os.environ, PYTHONPATH=ROOT))
    assert r.returncode == 0 and "selfcheck ok" in r.stdout, r.stderr[-2000:]
