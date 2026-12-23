"""V3 s2.04: block-padding measurement script self-check (noise_rows padding, gate arithmetic, 2024 rows dropped)."""
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_s204_script_selfcheck():
    r = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "global", "v3_s204_block_padding.py"), "--selfcheck"],
                       cwd=ROOT, capture_output=True, text=True, timeout=300, env=dict(os.environ, PYTHONPATH=ROOT))
    assert r.returncode == 0 and "selfcheck ok" in r.stdout, r.stderr[-2000:]
