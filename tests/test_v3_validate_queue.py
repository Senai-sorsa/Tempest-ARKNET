"""scripts/queue/validate_queue.py finds each kind of mismatch; no job is started."""
import importlib.util
import os

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location("validate_queue", os.path.join(ROOT, "scripts", "queue", "validate_queue.py")); V = importlib.util.module_from_spec(spec); spec.loader.exec_module(V)
PY = ".venv/Scripts/python -W ignore -u "


def job(i, cmd, dep=(), **k):
    return dict(dict(id=i, out=f"data/x/{i}", cmd=PY + cmd, depends_on=list(dep), env={}, artifact=None), **k)


GOOD = [job("a", "scripts/global/v3_mr49_subgrid.py fit --last-year 2018 --table data/x/t.npz --out $OUT.json"),
        job("b", "scripts/global/v3_mr49_subgrid.py judge --years 2019 2021 --table data/x/t.npz --out $OUT.json", ["a"])]


def found(jobs):
    return {(i, k) for i, k, _ in V.check(jobs, parse=False)[0]}


def test_good_queue_passes():
    assert found(GOOD) == set()


@pytest.mark.parametrize("change, letter", [
    (dict(depends_on=[]), "a"),                                                                       # the table is made by a job it does not wait for
    (dict(depends_on=["a", "zz"]), "d"), (dict(depends_on=["a", "b"]), "d"), (dict(out="data/x/a"), "d"), (dict(id="a"), "d"),
    (dict(cmd=PY + "scripts/global/no_such.py --out $OUT.json"), "a"), (dict(cmd=PY + "scripts/global/v3_mr49_subgrid.py judge --years 2019 2021"), "c"),
    (dict(cmd=PY + "scripts/global/v3_mr49_subgrid.py judge --years 2019 2024 --out $OUT.json"), "e"), (dict(env={"TEMPEST_FINAL_GLOBAL": "1"}), "e"),
    (dict(cmd=PY + "scripts/global/v3_mr49_subgrid.py fit --last-year 2021 --table data/x/u.npz --out $OUT.json"), "e"),
    (dict(cmd=PY + "scripts/global/v3_sl_step0_checks.py sl03 $OUT --kinds=nope --screen-only"), "b"),
    (dict(cmd=PY + "-m tempest.generator.train --data tempest --out data/x/m.pt --max-year 2018"), "c")])
def test_each_fault_is_found(change, letter):
    assert letter in {k for _, k in found([GOOD[0], {**GOOD[1], **change}])}


def test_real_parser_catches_a_bad_value_and_a_shortened_flag():
    bad = [job("a", "scripts/global/v3_mr11_crps.py --years 2019 2021 --seeds a b c --out $OUT.json"), job("b", "scripts/global/v3_mr11_crps.py --year 2019 2021 --out $OUT.json"),
           job("c", "scripts/global/v3_mr11_crps.py --years 2019 2021 --seeds 100 200 300 --out $OUT.json")]
    assert {(i, k) for i, k, _ in V.check(bad)[0]} == {("a", "b"), ("b", "b")}
