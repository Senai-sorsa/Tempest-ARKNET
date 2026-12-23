"""F1a variant pass rule (V3 spool, set 2026-12-16 before any use). Read-only: compares two f1a_train.py result JSONs.

Cells = net CRPS for T / U / V x 36-50 / 50-64 / 66-76 km on the check years (9 cells). Both runs must share train and check years.
Noise: seed 0 vs seed 1 of the same config (f1a_smoke1 vs f1a_v_seed1) differ by at most 1.4 % per cell -> NOISE = 1.5 %.
  better = arm < base by more than 1.5 %; worse = arm > base by more than 1.5 %.
  PASS      = >= 2 cells better and 0 cells worse
  POTENTIAL = FAIL with >= 2 cells better and <= 2 worse (worth the next ladder variant)
  else NONE
Usage: python scripts/global/f1a_rule.py <arm.json> <base.json>      prints one line: PASS|FAIL ... (POTENTIAL|NONE)
       python scripts/global/f1a_rule.py --test                      self-check
"""
import json
import sys

NOISE = 1.5
VARS, BANDS = ("T", "U", "V"), ("36-50", "50-64", "66-76")


def cells(d):
    return {(v, b): d["net"][v][b][1] for v in VARS for b in BANDS}


def judge(arm, base):
    if (arm.get("train_years"), arm.get("check_years")) != (base.get("train_years"), base.get("check_years")):
        return False, "FAIL years differ (not comparable) NONE"
    a, b = cells(arm), cells(base)
    rel = {k: 100 * (a[k] / b[k] - 1) for k in a}
    win = sum(r < -NOISE for r in rel.values())
    bad = sum(r > NOISE for r in rel.values())
    txt = " ".join(f"{v}{bd} {rel[(v, bd)]:+.1f}" for v in VARS for bd in BANDS)
    ok = win >= 2 and bad == 0
    tail = "" if ok else (" POTENTIAL" if win >= 2 and bad <= 2 else " NONE")
    return ok, f"{'PASS' if ok else 'FAIL'} win {win}/9 bad {bad} | {txt} %{tail}"


def _fake(vals, years=(1991,)):
    it = iter(vals)
    return {"train_years": list(years), "check_years": [2009], "net": {v: {b: [0, next(it), 1] for b in BANDS} for v in VARS}}


def selftest():
    base = _fake([1.0] * 9)
    assert judge(_fake([0.97, 0.97] + [1.0] * 7), base)[0]
    ok, s = judge(_fake([0.97, 0.97, 1.02] + [1.0] * 6), base)
    assert not ok and s.endswith("POTENTIAL"), s
    ok, s = judge(_fake([0.97] + [1.0] * 8), base)
    assert not ok and s.endswith("NONE"), s
    assert not judge(_fake([0.5] * 9, years=(1992,)), base)[0]
    assert not judge(_fake([0.99] * 9), base)[0]          # inside noise: no win
    print("f1a_rule selftest ok")


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        selftest()
    else:
        ok, line = judge(*(json.load(open(p, encoding="utf-8")) for p in sys.argv[1:3]))
        print(line)
