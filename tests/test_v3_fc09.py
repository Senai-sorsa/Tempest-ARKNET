"""V3 fc.09: lead = valid time - the start of the run that is used (06/18 UTC runs stop at 144 h)."""
from datetime import datetime, timedelta

from tempest.output import global_forecast as gf


def _lead(start, valid, fix):
    return (valid - gf.run_start_used(start, valid, fix=fix)).total_seconds() / 3600.0


def test_default_off_is_identity():
    assert gf.RUN_START_FIX is False
    s = datetime(2022, 3, 1, 6)
    for h in (0, 6, 144, 150, 240):
        v = s + timedelta(hours=h)
        assert gf.run_start_used(s, v) is s
        assert _lead(s, v, False) == h


def test_short_runs_beyond_144h_use_the_run_before():
    for hr in (6, 18):
        s = datetime(2022, 3, 1, hr)
        assert _lead(s, s + timedelta(hours=144), True) == 144          # the short run still covers 144 h
        assert _lead(s, s + timedelta(hours=145), True) == 151          # beyond: the 00/12 run 6 h older
        assert _lead(s, s + timedelta(hours=234), True) == 240
        assert gf.run_start_used(s, s + timedelta(hours=150), fix=True).hour == (hr - 6)


def test_full_runs_unchanged():
    for hr in (0, 12):
        s = datetime(2022, 3, 1, hr)
        for h in (0, 145, 240):
            assert _lead(s, s + timedelta(hours=h), True) == h
