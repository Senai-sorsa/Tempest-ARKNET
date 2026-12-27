import csv
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts", "global"))
import fetch_lowlevel as F


def test_no_year_after_2021_and_disk_floor():
    assert min(F.YEARS) == 2006 and max(F.YEARS) == 2021 and F.FLOOR >= 16e9 and F.CAP < 4e9


def test_fetch_checks_size_and_md5_and_keeps_existing(tmp_path, monkeypatch):
    src = tmp_path / "a.bin"; src.write_bytes(b"x" * 1000); url = src.as_uri(); out = tmp_path / "d" / "b.bin"
    monkeypatch.setattr(F, "FLOOR", 0); monkeypatch.setattr(F, "ROOT", str(tmp_path))
    assert F.fetch(url, str(out), 5000, tries=1) is None and not out.exists()
    assert F.fetch(url, str(out), 1000, "0" * 32, tries=1) is None and not out.exists()
    assert F.fetch(url, str(out), 1000, tries=1) is True and out.read_bytes() == src.read_bytes()
    assert F.fetch(url, str(out), tries=1) is False


def test_fetch_stops_at_the_disk_floor(tmp_path, monkeypatch):
    monkeypatch.setattr(F, "FLOOR", 1e18); monkeypatch.setattr(F, "ROOT", str(tmp_path))
    with pytest.raises(SystemExit):
        F.fetch("file:///nothing", str(tmp_path / "c.bin"))


def test_chosen_stations_are_outside_the_holdout_zones():
    p = os.path.join(F.RAW, "ghcnh", "stations.csv")
    if not os.path.exists(p):
        pytest.skip("no station list on this machine")
    r = list(csv.DictReader(open(p, encoding="utf-8")))
    assert F._open_zone([x["lat"] for x in r], [x["lon"] for x in r]).all() and {x["role"] for x in r} == {"fit", "judge"}
