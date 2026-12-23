"""V3 sprint rows s1.04-s1.06: year locks fail closed (docs/plans/V3_SPRINT_PLAN.md)."""
import numpy as np
import pytest


def test_s1_04_train_year_mask(monkeypatch):
    from tempest.generator.train import year_mask
    monkeypatch.delenv("TEMPEST_FINAL_GLOBAL", raising=False)
    yr = np.array([2020, 2021, 2022, 2023, 2024])
    with pytest.raises(SystemExit):
        year_mask(yr)                          # no flag: a 2024 row refuses
    with pytest.raises(SystemExit):
        year_mask(yr, max_year=2024)           # an explicit 2024 is refused too
    assert year_mask(yr, max_year=2023).tolist() == [True, True, True, True, False]
    assert year_mask(yr[:4]).all()             # files that stop at 2023 run as before
    assert year_mask(yr, 2022, 2021).tolist() == [False, True, True, False, False]
    monkeypatch.setenv("TEMPEST_FINAL_GLOBAL", "1")
    assert year_mask(yr).all()
    with pytest.raises(SystemExit):
        year_mask(np.array([2026]))            # 2026 never


def test_s1_06_holdout_max_year(monkeypatch):
    from tempest.geo import holdout
    monkeypatch.delenv("TEMPEST_FINAL_GLOBAL", raising=False)
    t = np.array(["2022-03-01T00", "2023-12-31T23"], "datetime64[h]")
    holdout.check(times=t, max_year=2023)
    holdout.check(times=np.array(["2025-01-01"], "datetime64[D]"))   # no cap given: as before
    with pytest.raises(holdout.HoldoutError):
        holdout.check(times=np.array(["2024-01-01T00"], "datetime64[h]"), max_year=2023)
    holdout.check(times=np.array([], "datetime64[h]"), max_year=2023)


def test_s1_06_balloon_cov_locks(monkeypatch):
    from tempest.calibrate import balloon_cov
    monkeypatch.delenv("TEMPEST_FINAL_GLOBAL", raising=False)
    with pytest.raises(ValueError, match="locked"):
        balloon_cov.pairs(last=2024)
    pr = {"point": np.array([0, 1]), "time": np.array(["2022-01-01", "2024-06-01"], "datetime64[h]")}
    pts = {"lat": np.array([0.0, 10.0]), "lon": np.array([0.0, 10.0])}
    with pytest.raises(ValueError, match="locked"):
        balloon_cov.cv(pr, pts, k=2)           # default check years start at 2024


def test_s1_05_score_refuses_locked_years(monkeypatch):
    from tempest.scoring import sonde   # noqa: F401  (sonde imports the same guard)
    from tempest.scoring.score import refuse_locked
    monkeypatch.delenv("TEMPEST_FINAL_GLOBAL", raising=False)
    refuse_locked(2023, "t")
    for y in (2024, 2025, 2026):
        with pytest.raises(SystemExit):
            refuse_locked(y, "t")
    monkeypatch.setenv("TEMPEST_FINAL_GLOBAL", "1")
    refuse_locked(2025, "t")
    with pytest.raises(SystemExit):
        refuse_locked(2026, "t")
