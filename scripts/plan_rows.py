"""V3 0wl (N2): every planned or run experiment written in the docs, one JSON line per row, so verdicts, levers and
failure reasons can be counted across the whole project and not only across the paired score rows in the ledger.

Sources (read-only):
  docs/plans/MASTER_PLAN.md       rows `| 0xx | ...` (V2 and V3 experiment ids)
  docs/plans/V3_SPRINT_PLAN.md    rows `| s1.NN | ...`, `| s2.NN | ...`, `| g.NN | ...`
  docs/results/ALL_EXPERIMENTS.md tables with a Verdict column (V2 era, Nov 4 - Dec 4)

Output: data/kit/plan_rows.jsonl (not in git; rebuilt from the docs any time). Fields:
  id, source, what, rule, result, status, verdict, levers, ideas, reason_tags, line
verdict: the first verdict word in the result (PASS, FAIL, TIE, CONFIRMED, KEPT, ADOPTED, MIXED, REJECTED, DROPPED,
  BORDERLINE; V2 tables also FINDING, MISS, KILL), else "open" when the status says so, else "other".
levers: train.py DEFAULTS keys named in the row. ideas: docs/ideas/ideas.jsonl ids whose plan_ids hold this row id.
reason_tags: regex tags on rows with a verdict in BAD (shortcut: keyword match, not a reading of the row;
  good enough to count failure modes by family; read the row before citing one).

  TEMPEST_RUNINFO=0 PYTHONPATH=. .venv/Scripts/python scripts/plan_rows.py [--selftest]
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data/kit/plan_rows.jsonl"
MP = ROOT / "docs/plans/MASTER_PLAN.md"
SP = ROOT / "docs/plans/V3_SPRINT_PLAN.md"
AE = ROOT / "docs/results/ALL_EXPERIMENTS.md"
IDEAS = ROOT / "docs/ideas/ideas.jsonl"

MP_ID = re.compile(r"^\| (0[0-9a-z]{2}) \|")
SP_ID = re.compile(r"^\| ((?:s1|s2|g)\.\d+\w*|[a-z]{1,6}\.\d{2}[a-z]?) \|")   # also session-section ids <tag>.NN (plan header rule)
MP_BULLET = re.compile(r"^- \*\*(0[0-9a-z]{2}) \(([^)]*)\) (.*?)\*\*(.*)")   # older MASTER rows (V2 era): bold headline + prose
SP_REF = re.compile(r"(?<![\w.])((?:s1|s2|g)\.\d+[a-z]?\d?)(?![\w])")
WORDS = "PASS|FAIL|TIE|CONFIRMED|KEPT|ADOPTED|MIXED|REJECTED|DROPPED"
STRONG = re.compile(rf"(?<![-\w])({WORDS})\b(?! if\b)")                     # upper case only: prose "kept" / "tie" is not a verdict
STRONG_V2 = re.compile(rf"(?<![-\w])({WORDS}|FINDING|MISS|KILL)\b(?! if\b)")  # V2 tables use three more words
REASONS = {
    "noise": r"seed noise|seed spread|sampling noise|inside (?:the )?noise|within noise|noise floor|seed-to-seed",
    "cell_worse": r"CI > 0|CI upper > |cells? worse \(|worse \(CI",
    "no_gain": r"\btie\b|no gain|no target|needs -\d|no cell better|nothing better",
    "overfit": r"overfit|over-fit|fits? 2022.*(?:fails?|worse) (?:on )?2023",
    "bug": r"\bbug\b|wrong sign|leak",
    "memory": r"\bOOM\b|out of memory|memory kill",
    "unstable": r"diverg|\bNaN\b|unstable training|collapse",
    "tradeoff": r"trade-?off|at the cost of|but .{0,40}worse",
}
REASONS = {k: re.compile(v, re.I) for k, v in REASONS.items()}
BAD = {"FAIL", "TIE", "REJECTED", "MIXED", "DROPPED", "MISS", "KILL"}


def cells(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def verdict_of(result, status, words=STRONG):
    m = words.search(result) or words.search(status)
    if m:
        v = m.group(1).upper()
        return "BORDERLINE" if re.search(r"borderline", m.string[:m.end() + 20], re.I) and v == "PASS" else v
    s = status.lower()
    if re.search(r"\b(open|todo|queued|next|planned|not run)\b", s):
        return "open"
    return "other"


def lever_keys():
    try:
        sys.path.insert(0, str(ROOT))
        from tempest.generator.train import DEFAULTS
    except Exception:   # torch missing etc.: rows still build, without lever links
        return set()
    return {k for k in DEFAULTS if "_" in k and len(k) >= 5}


def row(rid, source, c, keys, idea_by_plan):
    if len(c) >= 6:
        what, rule, result, status = c[1], c[2], " | ".join(c[3:-1]), c[-1]
    elif len(c) >= 4:
        what, rule, result, status = c[1], "", " | ".join(c[2:-1]), c[-1]
    else:
        what, rule, result, status = (c[1] if len(c) > 1 else ""), "", "", (c[2] if len(c) > 2 else "")
    v = verdict_of(result, status)
    text = f"{what} {rule}"
    refs = sorted(set(SP_REF.findall(what)) - {rid})
    tags = sorted(k for k, rx in REASONS.items() if rx.search(result)) if v in BAD else []
    return dict(id=rid, source=source, what=what[:300], rule=rule[:300], result=result[:600], status=status[:200],
                verdict=v, levers=sorted(k for k in keys if re.search(rf"\b{re.escape(k)}\b", text)),
                ideas=sorted(idea_by_plan.get(rid, [])), reason_tags=tags, refs=refs)


def parse_plan(path, rx, keys, idea_by_plan, source):
    out = []
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if m := rx.match(line):
            r = row(m.group(1), source, cells(line), keys, idea_by_plan)
            r["line"] = n
            out.append(r)
    return out


def parse_bullets(path, keys, idea_by_plan):
    """`- **0cb (date) headline with verdict.** prose`: the headline verdict wins, the prose is the fallback."""
    out = []
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if m := MP_BULLET.match(line):
            head, rest = m.group(3), m.group(4)
            r = row(m.group(1), "MASTER_PLAN.md", [m.group(1), head, "", head, rest[:2000]], keys, idea_by_plan)
            r["result"] = (head + " " + rest)[:600]
            if r["verdict"] in BAD:
                r["reason_tags"] = sorted(k for k, rx in REASONS.items() if rx.search(head + " " + rest))
            r["line"] = n
            out.append(r)
    return out


def parse_all_experiments(path, keys, idea_by_plan):
    out, header = [], None
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.startswith("|"):
            header = None
            continue
        c = cells(line)
        if header is None:
            header = [h.lower() for h in c]
            continue
        if set("".join(c)) <= set("-: ") or "verdict" not in header:
            continue
        get = lambda h: c[header.index(h)] if h in header and header.index(h) < len(c) else ""
        result, verdict = get("result"), get("verdict")
        r = row(c[0], "ALL_EXPERIMENTS.md", [c[0], get("what") or get("item") or get("idea"), "", result, verdict],
                keys, idea_by_plan)
        r["verdict"] = verdict_of(verdict, verdict, STRONG_V2) if verdict else r["verdict"]
        if r["verdict"] in BAD:
            r["reason_tags"] = sorted(k for k, rx in REASONS.items() if rx.search(result))
        r["line"] = n
        out.append(r)
    return out


def load_ideas(path=IDEAS):
    by_plan = {}
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                i = json.loads(line)
                for p in i.get("plan_ids", []):
                    by_plan.setdefault(p, []).append(i["id"])
    return by_plan


def build(out_path=OUT):
    keys, ideas = lever_keys(), load_ideas()
    rows = (parse_plan(MP, MP_ID, keys, ideas, "MASTER_PLAN.md")
            + parse_bullets(MP, keys, ideas)
            + parse_plan(SP, SP_ID, keys, ideas, "V3_SPRINT_PLAN.md")
            + parse_all_experiments(AE, keys, ideas))
    tmp = Path(str(out_path) + ".tmp")
    tmp.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    tmp.replace(out_path)
    return rows


def selftest():
    import tempfile
    assert verdict_of("FAIL: crps v 0-1 +0.0 % tie", "done") == "FAIL"
    assert verdict_of("**Borderline PASS on the light set**", "done") == "BORDERLINE"
    assert verdict_of("PASS if crps better", "open") == "open"       # a rule, not a result
    assert verdict_of("ran", "done") == "other"
    assert SP_ID.match("| s1.93b | x |") and SP_ID.match("| rt.01 | x |") and not SP_ID.match("| 0wl | x |") and not SP_ID.match("| a.1 | x |")
    assert verdict_of("ran", "**PASS** all 3 seeds") == "PASS" and verdict_of("x", "KILL / MISS", STRONG_V2) == "KILL"
    assert verdict_of("NEAR-MISS (rule FAIL), miss rates kept", "done") == "FAIL"
    c = cells("| 0k8 | GX22j cross_low_weight 0.3 | PASS if v better | FAIL: crps v 0-1 tie (needs -0.3, CI < 0) | log | done |")
    r = row("0k8", "MASTER_PLAN.md", c, {"cross_low_weight", "low_weight"}, {"0k8": ["cross-low"]})
    assert r["verdict"] == "FAIL" and r["levers"] == ["cross_low_weight"] and r["ideas"] == ["cross-low"]
    assert "no_gain" in r["reason_tags"] and "cell_worse" not in r["reason_tags"]
    r = row("0zz", "MASTER_PLAN.md", cells("| 0zz | x | rule | PASS: vario u -1 % | e | done |"), set(), {})
    assert r["verdict"] == "PASS" and r["reason_tags"] == []
    assert row("0w1", "MASTER_PLAN.md", cells("| 0w1 | V3 s1.97e cond jitter | r | FAIL x | e | done |"), set(), {})["refs"] == ["s1.97e"]
    with tempfile.TemporaryDirectory() as t:
        b = Path(t) / "m.md"
        b.write_text("- **0cb (2026-12-07 12:1x) BR4 FAIL (rung 1), BR1b PARTIAL.** prose PASS later\n"
                     "- **0dj (2026-12-07) BR10d speed scale.** Gate PASS (narrow).\n- not a row\n", encoding="utf-8")
        assert [(r["id"], r["verdict"]) for r in parse_bullets(b, set(), {})] == [("0cb", "FAIL"), ("0dj", "PASS")]
        p = Path(t) / "a.md"
        p.write_text("## A\n| ID | What | Result | Verdict |\n|---|---|---|---|\n| P-4 | balloon cal | worse 0.98 | FAIL |\n"
                     "| P-1 | sp departure | better | KEPT |\n\n| x | y |\n|---|---|\n| 1 | 2 |\n", encoding="utf-8")
        rs = parse_all_experiments(p, set(), {})
        assert [(r["id"], r["verdict"]) for r in rs] == [("P-4", "FAIL"), ("P-1", "KEPT")], rs
    print("plan_rows selftest ok")


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        selftest()
    else:
        rows = build()
        by = Counter((r["source"], r["verdict"]) for r in rows)
        print(f"plan_rows: {len(rows)} rows -> {OUT.relative_to(ROOT)}")
        for s in sorted({r["source"] for r in rows}):
            print(f"  {s}: " + ", ".join(f"{v} {n}" for (src, v), n in sorted(by.items()) if src == s))
        print(f"  with levers {sum(bool(r['levers']) for r in rows)}, with ideas {sum(bool(r['ideas']) for r in rows)}, "
              f"reason tags {dict(Counter(t for r in rows for t in r['reason_tags']))}")
