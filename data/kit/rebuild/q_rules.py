"""Bag-mode queue (2026-12-11): applies the pass rules written before each run (headers of run_stack_MS1.sh, run_C2.sh, run_B4.sh)
to finished judge logs, so the unattended queue can pick twins / next variants. Prints PASS or FAIL (+ reason) on one line. Read-only.
  python q_rules.py house <judge log>            house rule (the judge's own RULE line)
  python q_rules.py ms1 <tag>                    MS1 stack rule (vs dp6_G + vs _b1a, _c1c)
  python q_rules.py c2 <tag>                     house rule AND RH 12-18 km better (CI < 0) in >= 2 of 4 lead bands
  python q_rules.py b4 <tag>                     targeted B4 rule on the censored judge (judgec_G<tag>.log)
  python q_rules.py potential <kind> <arg>       (spool, set 2026-12-11 16:4x before any use) for a FAILed arm: POTENTIAL if a variant is worth it
                                                 = >= 4/16 cells at 8-10 d better (CI < 0) and <= 3 cells > 0.5 % worse (CI > 0); for b4: >= 3/16 RH
                                                 cells better and <= 3 worse; else NONE"""
import re, sys
R = "data/kit/rebuild/"
CELL = re.compile(r"(u|v|T|RH)(\d+-\d+) ([+-]\d+\.\d+)\[([+-]\d+\.\d+),([+-]\d+\.\d+)\]")


def cells(path):
    """{(lead, var, band): (e, lo, hi)} from a judge_ab-style log."""
    out = {}
    for line in open(path, encoding="utf-8", errors="replace"):
        m = re.match(r"(\d+-\d+ d)\s", line)
        if m and "CRPS %" in line:
            for v, b, e, lo, hi in CELL.findall(line):
                out[(m.group(1), v, b)] = (float(e), float(lo), float(hi))
    assert len(out) == 64, f"{path}: {len(out)} cells, want 64"
    return out


def counts(c):
    win = sum(hi < 0 for (L, _, _), (e, lo, hi) in c.items() if L == "8-10 d")
    bad = sum(e > 0.5 and lo > 0 for e, lo, hi in c.values())
    return win, bad, c[("0-2 d", "RH", "12-18")][0]


def house(c):
    win, bad, rh = counts(c)
    return win >= 8 and bad == 0 and rh <= 0.3, f"win {win}/16 bad {bad} RH12-18@0-2d {rh:+.2f}"


def main(kind, arg):
    if kind == "house":
        ok, why = house(cells(arg))
    elif kind == "ms1":
        ok, why = house(cells(f"{R}judge_G{arg}.log"))
        for b in ("_b1a", "_c1c"):
            w, bad, _ = counts(cells(f"{R}judge_G{arg}_vs{b}.log"))
            ok = ok and w >= 4 and bad == 0
            why += f" | vs{b}: win {w}/16 bad {bad}"
    elif kind == "c2":
        c = cells(f"{R}judge_G{arg}.log")
        ok, why = house(c)
        n = sum(c[(L, "RH", "12-18")][2] < 0 for L in ("0-2 d", "2-5 d", "5-8 d", "8-10 d"))
        ok, why = ok and n >= 2, why + f" | RH12-18 better in {n}/4 leads"
    elif kind == "b4":
        c = cells(f"{R}judgec_G{arg}.log")
        _, bad, rh = counts(c)
        n = sum(hi < 0 for (L, v, b), (e, lo, hi) in c.items() if v == "RH")
        ok, why = bad == 0 and n >= 6 and rh <= 0.3, f"bad {bad} RH cells better {n}/16 RH12-18@0-2d {rh:+.2f}"
    else:
        sys.exit(__doc__)
    print(f"{'PASS' if ok else 'FAIL'} {kind} {arg}: {why}")


def potential(kind, arg):
    if kind == "b4":
        c = cells(f"{R}judgec_G{arg}.log")
        _, bad, _ = counts(c)
        n = sum(hi < 0 for (L, v, b), (e, lo, hi) in c.items() if v == "RH")
        ok, why = n >= 3 and bad <= 3, f"RH cells better {n}/16 bad {bad}"
    else:
        win, bad, _ = counts(cells(arg if kind == "house" else f"{R}judge_G{arg}.log"))
        ok, why = win >= 4 and bad <= 3, f"win {win}/16 bad {bad}"
    print(f"{'POTENTIAL' if ok else 'NONE'} {kind} {arg}: {why}")


def selfcheck():
    import os, tempfile
    lines = []
    for L in ("0-2 d", "2-5 d", "5-8 d", "8-10 d"):
        row = [f"{v}{b} {-0.6:+.1f}[{-0.9:+.1f},{-0.2:+.1f}]" for v in ("u", "v", "T", "RH") for b in ("0-1", "1-5", "5-12", "12-18")]
        lines.append(f"{L:6s} Gx vs G CRPS %: " + "  ".join(row))
    p = os.path.join(tempfile.mkdtemp(), "j.log")
    open(p, "w").write("\n".join(lines) + "\n")
    c = cells(p)
    assert counts(c) == (16, 0, -0.6) and house(c)[0]


if __name__ == "__main__":
    selfcheck()
    if len(sys.argv) >= 4 and sys.argv[1] == "potential":
        potential(*sys.argv[2:4])
    else:
        main(*sys.argv[1:3]) if len(sys.argv) >= 3 else sys.exit(__doc__)
