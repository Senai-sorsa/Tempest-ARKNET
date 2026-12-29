"""0x101: case set b5e, donor years, filled winds, and the lines of the target check and the judge."""
import json
import subprocess
import sys
import tomllib

import numpy as np
import pytest

sys.path[:0] = [".", "scripts/global"]
import rebuild_bench as RB
import v3_every_row_pair as P
import v3_screen_score as SS


def test_years_of_the_case_sets():
    assert tuple(RB.B5E_YEARS) == tuple(range(1995, 2001)) and SS.CASE_YEARS == {"b5": (2019, 2021), "b5e": (1995, 2000)}
    assert SS.bare("b5e_x") == SS.bare("b5_x") == SS.bare("x") == "x"


def test_configs_differ_only_in_the_departure():
    r, a, t = (tomllib.load(open(f"configs/rebuild/er01_{n}_s101.toml", "rb")) for n in ("ref", "every", "everyT1"))
    assert r["seed"] == 101 and "2001_2018" in r["depart_bank"]
    for x, f in ((a, 1.17), (t, 1.0)):
        assert x.pop("depart_prob") == 1.0 and x.pop("depart_var_scale") == dict(u=1.09, v=1.09, T=f) and x == r


def test_filled_wind():
    r = np.random.default_rng(0); o = np.cumsum(r.normal(0, 2, (3, 3, 44)), -1)
    i = np.flatnonzero((P.H >= 12000) & (P.H <= 14000))
    o[1, :2, i[0]:i[-1] + 1] = np.linspace(o[1, :2, i[0]], o[1, :2, i[-1]], len(i)).T
    assert P.filled(o, 1e4, 18e3).tolist() == [False, True, False] and not P.filled(o, 3000, 9000).any()


def test_low_ri_line():
    ref = {b: (.1, .1) for b in P.BANDS}
    assert P.low_ok({b: (.1049, 0) for b in ref}, ref) and not P.low_ok({**ref, "1-3 km": (.106, 0)}, ref)


@pytest.mark.parametrize("cmd", [
    ["v3_every_row_pair.py", "judge", "--base", "b5_a", "--arm", "b5_b", "--peak", "x", "--score", "x"],
    ["v3_screen_score.py", "--row", "x", "--cases", "b5e", "--base", "b5_a", "--arm", "b5e_b", "--target", "crps all"]])
def test_mixed_case_sets_are_refused(cmd, tmp_path):
    out = tmp_path / "o.json"
    p = subprocess.run([sys.executable, "scripts/global/" + cmd[0], *cmd[1:], "--out", str(out)], capture_output=True, text=True)
    assert p.returncode and not out.exists() and "Traceback" not in p.stderr, p.stderr[-500:]


def test_judge_reads_the_lines(tmp_path, monkeypatch, capsys):
    """rough reference, balloon-like arm: PASS; the two swapped: FAIL on lines 1 and 2"""
    n, m = 60, 6; r = np.random.default_rng(1); H = P.H
    def prof(k, sd):
        w = np.exp(r.normal(0, sd, (*k, 1, 1))) * r.normal(0, 2, (*k, 2, 44)); T = 288 - 6e-3 * np.minimum(H, 12e3) + r.normal(0, .1, (*k, 44))
        return np.concatenate([np.cumsum(w, -1), T[..., None, :]], -2)
    truth = prof((n,), .3); nets = {"b5e_R": prof((n, m), .9), "b5e_A": prof((n, m), .3)}
    case = [f"S{i % 6}|{i}" for i in range(n)]
    (tmp_path / "c.csv").write_text("case,station,year\n" + "".join(f"{c},{c[:2]},{1995 + i % 6}\n" for i, c in enumerate(case)))
    np.savez(tmp_path / "t.npz", case=np.array(case), **{v: truth[:, i] for i, v in enumerate("uvT")})
    monkeypatch.setattr(RB, "case_files", lambda tag: (str(tmp_path / "c.csv"), str(tmp_path / "t.npz")))
    monkeypatch.setattr(RB, "oni_form", lambda names: "centred", raising=False)
    monkeypatch.setattr(SS, "load", lambda names, c, k: ({v: nets[q][:, :, i] for i, v in enumerate("uvT")} for q in names))
    monkeypatch.setattr(P, "LOW_MAX", 9.)
    def run(base, arm, ratio):
        pk, sc, out = (tmp_path / f"{arm}{q}.json" for q in ("p", "s", "o"))
        pk.write_text(json.dumps(dict(cases="b5e", arm=arm, ratio={base: ratio})))
        sc.write_text(json.dumps(dict(case_set="b5e", base=[base], arm=[arm], smoke=False, cells={"tw T>q90 0-1 km": [.2, -.1, .5]})))
        monkeypatch.setattr(sys, "argv", ["x", "judge", "--base", base, "--arm", arm, "--peak", str(pk), "--score", str(sc), "--out", str(out)])
        P.main(); return json.loads(out.read_text())
    good, bad = run("b5e_R", "b5e_A", [.9, .85, .95]), run("b5e_A", "b5e_R", [1.1, 1.0, 1.2])
    assert good["verdict"] == "PASS" and bad["verdict"] == "FAIL"
    assert not bad["met"]["1 roughness at most 1.25"] and not bad["met"]["2 peak shear better, range clear"] and bad["met"]["3 no cell worse"]
