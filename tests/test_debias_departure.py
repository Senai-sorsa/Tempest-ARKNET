"""debias_departure --max-year: the group means use the early rows only; the default is unchanged."""
import os
import sys

import numpy as np
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts", "global"))
import debias_departure as D  # noqa: E402


def files(tmp_path, late=5.0):
    rng = np.random.default_rng(1); n = 240
    year = np.where(np.arange(n) % 4 == 3, 2020, 2015); point = np.arange(n) // 120
    time = np.array([f"{y}-01-05" for y in year], "datetime64[h]"); era = rng.normal(size=(n, 3)).astype("f4")
    bal = era.copy(); bal[:, 1:] += (rng.normal(size=(n, 2)) + 1 + late * (year == 2020)[:, None]).astype("f4")
    k = dict(row_point=point, row_time=time, year=year, cond=np.zeros((n, 1), "f4"), target_names=np.array(["u_0", "T_0", "T_1"]), correction=np.array("x"))
    for f, t in (("e", era), ("b", bal)):
        np.savez(tmp_path / f"{f}.npz", target=t, **k)
    return year, point, era, bal, [str(tmp_path / f"{f}.npz") for f in ("e", "b", "o")]


def test_means_from_early_rows_only(tmp_path):
    year, point, era, bal, f = files(tmp_path)
    D.main([*f, "--max-year", "2018"]); z = np.load(f[2]); d = z["target"] - era; early = year <= 2018
    for p in (0, 1):
        assert np.abs(d[early & (point == p)][:, 1:].mean(0)).max() < 1e-5
        assert (d[~early & (point == p)][:, 1:].mean(0) > 4).all()          # the later rows keep their own offset
    assert np.array_equal(z["target"][:, 0], bal[:, 0]) and "<= 2018" in str(z["correction"])


def test_later_rows_cannot_change_early_targets(tmp_path):
    out = []
    for i, late in enumerate((0.0, 9.0)):
        (tmp_path / str(i)).mkdir(); year, _, _, _, f = files(tmp_path / str(i), late)
        D.main([*f, "--max-year", "2018"]); out.append(np.load(f[2])["target"][year <= 2018])
    assert np.array_equal(*out)


def test_default_unchanged_and_no_rows(tmp_path):
    year, point, era, _, f = files(tmp_path)
    D.main(f); d = np.load(f[2])["target"] - era
    assert max(np.abs(d[point == p][:, 1:].mean(0)).max() for p in (0, 1)) < 1e-5
    with pytest.raises(SystemExit):
        D.main([f[0], f[1], str(tmp_path / "o2.npz"), "--max-year", "2000"])
