"""DP0: leave-stations-out folds stay inside the fit years and never hold a DEV station."""
import numpy as np

from tempest.geo.points import station_folds


def test_station_folds():
    rng = np.random.default_rng(1)
    st = np.array([f"S{i}" for i in rng.integers(0, 40, 2000)])
    yr = rng.integers(2016, 2024, 2000)
    dev = ["S1", "S2", "S3"]
    f = station_folds(st, yr, exclude=dev, k=5, seed=0)
    assert (f[np.isin(st, dev)] == -1).all()                    # no DEV station in any fold
    assert (f[yr > 2021] == -1).all()                           # nothing after the fit years
    used = f >= 0
    assert set(np.unique(f[used])) == set(range(5))
    for s in np.unique(st[used]):                               # one station -> one fold (disjoint)
        assert len(np.unique(f[used & (st == s)])) == 1
    assert (f == station_folds(st, yr, exclude=dev, k=5, seed=0)).all()   # reproducible
    assert not (f == station_folds(st, yr, exclude=dev, k=5, seed=1)).all()
