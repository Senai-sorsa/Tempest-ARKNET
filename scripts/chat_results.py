"""V3 0wl (N2): verdicts said in past session transcripts that never reached the plan docs.

Reads Claude Code transcript folders (*.jsonl, given as arguments; they live outside the repo) and keeps assistant text
lines that name a plan id (0xx, s1.NN, s2.NN, g.NN) and an upper-case verdict (PASS, FAIL, TIE, CONFIRMED). Each hit is
checked against data/kit/plan_rows.jsonl (scripts/plan_rows.py): `documented` when that id has the same verdict there.

Output: data/kit/chat_results.jsonl (not in git), one line per (id, verdict, session), with fields
  id, verdict, documented (same | other:<verdict> | missing), time, session (transcript file stem), text
`text` is a 240-character cut of the line with paths under the user folder, e-mail addresses and the user name pattern
replaced (shortcut: generic patterns only; the full secret scan still runs before any commit). Read the row in the
transcript before citing it: a chat line can be a plan ("would FAIL if ...") as well as a result.

  python scripts/chat_results.py DIR [DIR ...] [--selftest]
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data/kit/chat_results.jsonl"
PLAN_ROWS = ROOT / "data/kit/plan_rows.jsonl"
ID = re.compile(r"(?<![\w.,-])(0[0-9a-z]{2}|s[12]\.\d+[a-z]?\d?|g\.\d+[a-z]?)(?![\w])")
VERDICT = re.compile(r"(?<![-\w])(PASS|FAIL|TIE|CONFIRMED)\b(?! if\b)")
HYPOTHETICAL = re.compile(r"\b(would|if it|if the|PASS if|FAIL if|rule:|set before|needs to)\b", re.I)
SCRUB = [(re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+"), "<email>"),
         (re.compile(r"(?i)([a-z]:[\\/]+users[\\/]+|/c/users/|/home/)[^\\/\s]+"), r"\1<user>"),
         (re.compile(r"(?i)\bsenai\w*"), "<user>")]


def scrub(t):
    for rx, rep in SCRUB:
        t = rx.sub(rep, t)
    return t


def texts(path):
    """(time, text) of assistant text blocks in one transcript."""
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                continue
            if r.get("type") != "assistant":
                continue
            content = (r.get("message") or {}).get("content")
            if isinstance(content, str):
                content = [dict(type="text", text=content)]
            for c in content or []:
                if isinstance(c, dict) and c.get("type") == "text":
                    yield r.get("timestamp", ""), c["text"]


def hits(text):
    """(id, verdict, line) for lines that pair one plan id with one verdict and do not read as a plan."""
    for ln in text.splitlines():
        ids, vs = set(ID.findall(ln)), set(VERDICT.findall(ln))
        if len(ids) == 1 and len(vs) == 1 and not HYPOTHETICAL.search(ln):
            yield ids.pop(), vs.pop(), ln.strip()


def build(dirs, out_path=OUT, plan_path=PLAN_ROWS):
    known = {}
    if plan_path.exists():
        for line in plan_path.read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            for i in [r["id"]] + r.get("refs", []):   # a MASTER row naming s1.97e also documents s1.97e
                known.setdefault(i, set()).add(r["verdict"])
    seen, out = set(), []
    for d in dirs:
        for p in sorted(Path(d).glob("*.jsonl")):
            for t, text in texts(p):
                for i, v, ln in hits(text):
                    if (i, v, p.stem) in seen:
                        continue
                    seen.add((i, v, p.stem))
                    k = known.get(i)
                    doc = "missing" if k is None else "same" if v in k or (v == "CONFIRMED" and "PASS" in k) else "other:" + ",".join(sorted(k))
                    out.append(dict(id=i, verdict=v, documented=doc, time=t[:19], session=p.stem[:8], text=scrub(ln)[:240]))
    out.sort(key=lambda r: r["time"])
    tmp = Path(str(out_path) + ".tmp")
    tmp.write_text("".join(json.dumps(r) + "\n" for r in out), encoding="utf-8")
    tmp.replace(out_path)
    return out


def selftest():
    import tempfile
    assert list(hits("training 12,000 steps is a FAIL")) == [] and list(hits("S1-001 fix: FAIL gone")) == []
    assert list(hits("0k8 result: FAIL, crps v tie")) == [("0k8", "FAIL", "0k8 result: FAIL, crps v tie")]
    assert list(hits("0k8 would FAIL if v is worse")) == []
    assert list(hits("0k8 and 0k9 both PASS")) == []            # two ids: cannot tell which verdict is whose
    assert list(hits("s1.90c FAIL on 2 seeds"))[0][:2] == ("s1.90c", "FAIL")
    assert list(hits("NEAR-MISS on 0k8")) == [] and list(hits("version 1.002 PASS")) == []
    assert scrub(r"C:\Users\Someone\x senai.x@uni.edu /c/users/abc/y") == r"C:\Users\<user>\x <email> /c/users/<user>/y"
    with tempfile.TemporaryDirectory() as t:
        d = Path(t)
        rows = [dict(type="assistant", timestamp="2026-12-01T10:00:00Z", message=dict(content=[dict(type="text", text="0k8: FAIL (tie)\n0zz: PASS")])),
                dict(type="user", message=dict(content="0aa PASS")), {"bad": 1}]
        (d / "abcdef1234.jsonl").write_text("\n".join(json.dumps(r) for r in rows) + "\nnot json\n", encoding="utf-8")
        (d / "plan.jsonl").write_text(json.dumps(dict(id="0k8", verdict="FAIL")) + "\n", encoding="utf-8")
        out = build([d], d / "out.jsonl", d / "plan.jsonl")
        assert [(r["id"], r["documented"]) for r in out] == [("0k8", "same"), ("0zz", "missing")], out
        assert out[0]["session"] == "abcdef12"
    print("chat_results selftest ok")


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        selftest()
    else:
        dirs = [a for a in sys.argv[1:] if not a.startswith("--")]
        if not dirs:
            sys.exit(__doc__)
        out = build(dirs)
        c = Counter(r["documented"].split(":")[0] for r in out)
        print(f"chat_results: {len(out)} hits -> {OUT.relative_to(ROOT)}; {dict(c)}")
