"""s1.110: strat_ext.py --fit-end keeps every train / val row <= the fit year; default split unchanged."""
import os
import sys

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
se = pytest.importorskip("strat_ext")


def _rows(monkeypatch):
    years = np.repeat(np.arange(2015, 2026), 4)
    n = len(years)
    d = {"time": np.array([f"{y}-06-01T12" for y in years], "datetime64[h]"), "st": np.arange(n) % 4}
    for v in se.VARS:
        d[v + "_c"] = np.zeros((n, 3), np.float32)
    monkeypatch.setattr(se, "test_station_mask", lambda d: np.array([False, False, False, True]))
    return d, years


def test_fit_end_2021(monkeypatch):
    d, years = _rows(monkeypatch)
    tr, va, te, _ = se.splits(d, fit_end=2021)
    assert years[tr].max() == 2020 and set(years[va]) == {2021} and len(te) == 0
    assert not np.isin(d["st"][np.concatenate([tr, va])], [3]).any()


def test_default_split_unchanged(monkeypatch):
    d, years = _rows(monkeypatch)
    tr, va, te, _ = se.splits(d)
    assert years[tr].max() == 2022 and set(years[va]) == {2023} and set(years[te]) == {2024, 2025}


def test_fit_end_lock(monkeypatch):
    d, _ = _rows(monkeypatch)
    with pytest.raises(AssertionError):
        se.splits(d, fit_end=2022)
