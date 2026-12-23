# Block C net-swap verdict from a stack_modef.py log (2026-12-12, after the 0nh misread: the log's last RULE line is the stack
# rule full vs base, not the swap). Rule (set before, run_mf_stage2.sh): on the "== net swap: full vs ref_full" block, no cell
# worse with CI > 0 and at least one headline cell (240 h u or T, 0-1 km) better with CI < 0.
# Usage: python swap_verdict.py LOG [LOG ...]  -> one line per log ending in "SWAP PASS" / "SWAP FAIL".
# Self-check: python swap_verdict.py --selftest (the 0nh/0nk plain-retrain logs must both FAIL).
import re
import sys

CELL = re.compile(r"([uvT])(0-1|1-5|5-12|12-18) ([+-][\d.]+)\[([+-][\d.]+),([+-][\d.]+)\]")


def verdict(path):
    L = open(path, encoding="utf-8").read().split("\n")
    i = next(k for k, l in enumerate(L) if l.startswith("== net swap: full vs ref_full"))
    cells = {}
    for l in L[i + 1:i + 4]:
        m = re.match(r"\s*(\d+) h:", l)
        assert m, (path, l[:40])
        for v, bn, e, lo, hi in CELL.findall(l):
            cells[(int(m.group(1)), v, bn)] = (float(e), float(lo), float(hi))
    assert len(cells) == 36, (path, len(cells))
    worse = [k for k, (e, lo, hi) in cells.items() if lo > 0]
    head = [k for k in ((240, "u", "0-1"), (240, "T", "0-1")) if cells[k][2] < 0]
    ok = not worse and bool(head)
    better = sum(hi < 0 for e, lo, hi in cells.values())
    return f"{path}: better {better}/36, worse {worse or 'none'}, headline CI<0 {head or 'none'}  SWAP {'PASS' if ok else 'FAIL'}", ok


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        for s in (0, 1):
            line, ok = verdict(f"data/kit/rebuild/final_combo/fc_C_mf2g_plain_s{s}.log")
            assert not ok, line
        print("selftest ok: plain s0 and s1 both SWAP FAIL (as 0nk)")
    else:
        for p in sys.argv[1:]:
            print(verdict(p)[0])
