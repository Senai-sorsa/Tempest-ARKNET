"""D-30: opt-in causal ONI (indices.load, the one-call tool, the bench) and the check that a base and an arm hold the same form."""
import argparse
import os
import sys

import numpy as np
import pandas as pd
import pytest

sys.path[:0] = [os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts", "global"), os.path.dirname(os.path.abspath(__file__))]
import oni_causal_overlay as OV
import rebuild_bench as RB
import test_v3_pc2_bench as PB
from tempest.ingest import indices


def tree(p):
    """index files whose ONI is the month's running number, so a lag can be read off the value"""
    m = pd.date_range("1990-01-01", periods=48, freq="MS")
    (p / "oni.txt").write_text("SEAS YR TOTAL ANOM\n" + "".join(f"{indices.ONI_SEASONS[t.month - 1]} {t.year} 0 {i}\n" for i, t in enumerate(m)))
    for n in ("qbo_u30.txt", "qbo_u50.txt"):
        (p / n).write_text("a\nb\nc\nd\n" + "".join(f"{y}" + "".join(f"{1.5:7.2f}" for _ in range(12)) + "\n" for y in range(1990, 1994)))
    (p / "wwv.txt").write_text("".join(f"{t:%Y%m} 0 {i}\n" for i, t in enumerate(m)))
    return str(p)


def test_causal_table_and_lag(tmp_path):
    r = tree(tmp_path); a, b = indices.load(r), indices.load(r, "causal"); t = pd.DatetimeIndex(["1991-06-15", "1992-01-01"])
    assert list(a) == indices.COLS and a.equals(indices.load(r, "centred"))          # the default table is the old one
    assert indices.at(b, t)[:, 0].tolist() == (indices.at(a, t)[:, 0] - 2).tolist()
    assert np.array_equal(indices.at(b, t)[:, 1:], indices.at(a, t)[:, 1:])
    assert indices.oni_lag(b, t).tolist() == indices.oni_lag(a, t).tolist()          # oni_lag3 never gets a second lag
    with pytest.raises(ValueError):
        indices.oni_complete(b)
    with pytest.raises(ValueError):
        indices.load(r, "late")


def test_bench_names_and_form(tmp_path, monkeypatch):
    z, _ = PB.bench(tmp_path, monkeypatch)
    assert "oni_form" not in z.files                                                 # the default file keeps its keys
    for kw in (dict(oni="causal", model_out="y"), dict(model_out="y_onic_s1")):
        with pytest.raises(SystemExit):
            PB.bench(tmp_path, monkeypatch, **kw)

    class Causal(PB.FakeGA):
        def __init__(self, bundle, oni="centred"):
            assert oni == "causal"
    import tempest.output.global_atmosphere as G
    monkeypatch.setattr(G, "GlobalAtmosphere", Causal)
    RB.cmd_model(argparse.Namespace(tag="b5", model_out="y_onic_s1", bundle="", ztrop=None, pt=None, raw=False, obs=None, qmc=False, ix_fill0=False, site_elev_input=False, oni="causal"))
    assert RB.oni_form(["x"]) == "centred" and RB.oni_form(["y_onic_s1"]) == "causal"
    with pytest.raises(SystemExit, match="mixed"):
        RB.oni_form(["x", "y_onic_s1"])
    os.replace(tmp_path / "y_onic_s1.npz", tmp_path / "y_s1.npz")
    with pytest.raises(SystemExit, match="different"):
        RB.oni_form(["y_s1"])
    assert RB.ONI_MARK.sub("", "a_onic_s101") == "a_s101" and not RB.ONI_MARK.search("a_onice_s1")


def test_overlay(tmp_path):
    r = tree(tmp_path); t = pd.date_range("1991-01-05", periods=20, freq="40D").to_numpy(); full, thin = tmp_path / "f.npz", tmp_path / "t.npz"
    c = np.stack([np.arange(20.0), indices.at(indices.load(r), t)[:, 0]], 1).astype(np.float32)
    np.savez(full, cond=c, cond_names=np.array(["lat", "oni"]), year=np.zeros(20), row_time=t, target=np.ones((20, 3)))
    np.savez(thin, base_npz=np.array(str(full)), cond=c, cond_names=np.array(["lat", "oni"]), ple_edges=np.arange(3))
    from tempest.generator.train import _load
    for src in (full, thin):
        dst = tmp_path / f"{src.stem}_onic.npz"; OV.main(str(src), str(dst), r); z = _load(str(dst))
        assert np.array_equal(z["cond"][:, 1], c[:, 1] - 2) and np.array_equal(z["cond"][:, 0], c[:, 0]) and np.array_equal(z["target"], np.ones((20, 3)))
        with pytest.raises(SystemExit):
            OV.main(str(src), str(dst), r)                                           # never overwritten
        with pytest.raises(SystemExit, match="causal already"):
            OV.main(str(dst), str(tmp_path / "again.npz"), r)
    assert np.array_equal(_load(str(tmp_path / "t_onic.npz"))["ple_edges"], np.arange(3))
    c[3, 1] += 1; np.savez(thin, base_npz=np.array(str(full)), cond=c, cond_names=np.array(["lat", "oni"]))
    with pytest.raises(SystemExit, match="1 of 20"):
        OV.main(str(thin), str(tmp_path / "bad.npz"), r)
