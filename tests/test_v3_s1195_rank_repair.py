"""s1.195: opt-in t40 bench tag (40 new tropical stations, fixed seed) and the served low_rc6t rank repair."""
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from tempest.output import rank_repair as RR

R = Path("data/kit/rebuild")


def test_rank_repair_synthetic():
    RR._test()


def test_rank_repair_seeded_repeatable():
    import inspect
    assert "rng" in inspect.signature(RR.low_rc6t).parameters


def test_t40_constants():
    import importlib.util
    spec = importlib.util.spec_from_file_location("rb", "scripts/global/rebuild_bench.py")
    rb = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rb)
    assert (rb.T40_SEED, rb.T40_N) == (1195, 40)


@pytest.mark.skipif(not (R / "t40_cases.csv").exists(), reason="t40 cases not built")
def test_t40_cases_rule():
    c = pd.read_csv(R / "t40_cases.csv")
    assert set(c.year) <= {2022, 2023}
    assert c.station.nunique() <= 40
    assert (c.lat.abs() < 23).all()
    used = set()
    for f in ("dev_cases.csv", "b5_cases.csv"):
        if (R / f).exists():
            used |= set(pd.read_csv(R / f).station)
    assert not (set(c.station) & used)
    assert (c.groupby(["station", "year"]).size() <= 8).all()
