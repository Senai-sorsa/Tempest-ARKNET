"""RK2 opt-in UseForecast lines in scripts/global/earthgram2024.py: None keeps the namelist unchanged, a path inserts 3 lines."""
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for sub in ("scripts/global", "new_plan_kit"):
    sys.path.insert(0, os.path.join(ROOT, sub))
E = pytest.importorskip("earthgram2024")

KW = dict(gram="G", base="B", mn=1, day=2, yr=2023, hr=0, seed=1, mc=2, ncep=0)


def test_default_namelist_unchanged():
    nl = E.NAMELIST.format(**KW)
    assert E._fc_lines(None) == ""
    assert nl.replace("  NCEPYear = ", E._fc_lines(None) + "  NCEPYear = ", 1) == nl
    assert "UseForecast" not in nl


def test_forecast_lines_inserted(tmp_path):
    f = tmp_path / "fc.bin"
    f.write_bytes(b"x")
    nl = E.NAMELIST.format(**KW)
    assert nl.count("  NCEPYear = ") == 1
    out = nl.replace("  NCEPYear = ", E._fc_lines(str(f)) + "  NCEPYear = ", 1)
    assert "  UseForecast = 1\n" in out and "  ForecastFileName = 'fc.bin'\n  NCEPYear = " in out
    assert "\\" not in out.split("ForecastPath = '")[1].split("'")[0]
    with pytest.raises(FileNotFoundError):
        E._fc_lines(str(tmp_path / "missing.bin"))
