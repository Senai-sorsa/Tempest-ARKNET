"""V3 0wi: tempest.runinfo run records (start/end pair, status, output hash, off switch)."""
import json
import os

import pytest

from tempest import runinfo


@pytest.fixture
def central(tmp_path, monkeypatch):
    p = tmp_path / "central.jsonl"
    monkeypatch.setattr(runinfo, "CENTRAL", str(p))
    monkeypatch.delenv("TEMPEST_RUNINFO", raising=False)
    return p


def _rows(p):
    return [json.loads(l) for l in open(p, encoding="utf-8")]


def test_ok_record(central, tmp_path):
    out = str(tmp_path / "m.npz")
    with runinfo.record("t", out, inputs=(__file__,), config={"lr": 1e-3}, seed=7) as res:
        open(out, "wb").write(b"abc")
        res["verdict"] = "PASS"
    s, e = _rows(central)
    assert s["run"] == e["run"] and (s["event"], e["event"]) == ("start", "end")
    assert s["seed"] == 7 and s["config_sha256"] and s["inputs"][0]["sha256"]
    assert e["status"] == "ok" and e["verdict"] == "PASS"
    assert e["output"]["sha256"] == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
    assert _rows(out + ".run.jsonl") == [s, e]


def test_error_status_reraises(central):
    with pytest.raises(ValueError):
        with runinfo.record("t"):
            raise ValueError("boom")
    assert _rows(central)[-1]["status"] == "ValueError: boom"


def test_off_switch(central, monkeypatch):
    monkeypatch.setenv("TEMPEST_RUNINFO", "0")
    with runinfo.record("t") as res:
        res["x"] = 1
    assert not os.path.exists(central)
