"""V3 0wl: copy the pattern-finding evidence into git, so a fresh clone or a cloud session can read it.

  data/kit/ledger.jsonl     -> docs/results/evidence/ledger.jsonl      (scripts/ledger_build.py)
  data/kit/plan_rows.jsonl  -> docs/results/evidence/plan_rows.jsonl   (scripts/plan_rows.py)

data/ stays out of git; these copies are the public part. Scored numbers in them are relative (paired rel and CI, verdicts).
Two scrubs keep the repo rules: any free-text field that mentions Earth-GRAM is replaced (older notes quote absolute GRAM
scores, and the rule is ratios or W/T/L only), and user folders / emails become <user> / <email>.
chat_results.jsonl is not exported: it quotes chat text.
Run: python scripts/evidence_export.py   (scripts/ideas_refresh.sh runs it last)   |   --selftest
Scan a file before it leaves the machine (a Gemini brief, a pasted report):  python scripts/evidence_export.py --scan FILE ...
  flags emails, user folders, secret-looking lines, and Earth-GRAM lines that carry a bare number (maybe an absolute score);
  it also applies the private patterns of the local .git/hooks/pre-commit, read at run time so they never enter the repo. Exit 1 on a hit.
"""
import json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "docs/results/evidence"
SRC = {"ledger.jsonl": ROOT / "data/kit/ledger.jsonl", "plan_rows.jsonl": ROOT / "data/kit/plan_rows.jsonl"}
TEXT = ("note", "what", "rule", "result", "status")     # free-text fields; names, ids and cells are kept as they are
GRAM = re.compile(r"(?<![A-Za-z])GRAM|Earth.?GRAM", re.I)  # not "variogram" / "histogram"
GRAM_NOTE = "[mentions Earth-GRAM: read the source row]"
SCRUB = [(re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+"), "<email>"),
         (re.compile(r"(?i)([a-z]:[\\/]+users[\\/]+|/c/users/|/home/)[^\\/\s\"]+"), r"\1<user>")]


def clean(r):
    r = dict(r)
    for k in TEXT:
        if isinstance(r.get(k), str):
            v = GRAM_NOTE if GRAM.search(r[k]) else r[k]
            for rx, rep in SCRUB:
                v = rx.sub(rep, v)
            r[k] = v
    return r


def export(src=SRC, dest=DEST):
    dest.mkdir(parents=True, exist_ok=True)
    counts = {}
    for name, path in src.items():
        if not path.exists():
            print(f"skip {name}: {path} missing (run its builder first)", file=sys.stderr)
            continue
        rows = [clean(json.loads(l)) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]
        tmp = dest / (name + ".tmp")
        with open(tmp, "w", encoding="utf-8", newline="\n") as f:
            f.writelines(json.dumps(r) + "\n" for r in rows)
        tmp.replace(dest / name)
        counts[name] = (len(rows), sum(any(r.get(k) == GRAM_NOTE for k in TEXT) for r in rows))
    return counts


SECRET = re.compile(r"(?i)password|api[_-]?key|secret|token\s*[=:]|cookie|BEGIN [A-Z ]*PRIVATE KEY|earthdata_token|cdsapirc")
BARE = re.compile(r"(?<![\w./-])\d*\.\d+(?![\d%x])")    # 0.188, .110; not 1.2 %, 0.95x, file.v2


def hook_patterns(hook=ROOT / ".git/hooks/pre-commit"):
    """The blocking regex of the local pre-commit hook (private identifiers), or None."""
    m = re.search(r"hard=.*?grep -inE '([^']+)'", hook.read_text(encoding="utf-8")) if hook.exists() else None
    return re.compile(m.group(1), re.I) if m else None


def scan(text, private=None):
    """[(line no, why, line)] for lines a public or shared copy must not carry."""
    hits = []
    for n, l in enumerate(text.splitlines(), 1):
        why = [w for w, bad in (("email", SCRUB[0][0].search(l)), ("user folder", SCRUB[1][0].search(l)), ("secret?", SECRET.search(l)),
                                ("GRAM + bare number", GRAM.search(l) and BARE.search(l)), ("private", private and private.search(l))) if bad]
        if why:
            hits.append((n, ", ".join(why), l.strip()[:160]))
    return hits


def selftest():
    import tempfile
    r = clean(dict(note="FA .188 vs GRAM .110", what="variogram weight 1.0", base="dev_gram", result="see C:\\Users\\bob\\x",
                   cells={"crps u 0-1 km": [0.01, 0.0, 0.02, "tie"]}))
    assert r["note"] == GRAM_NOTE and r["what"] == "variogram weight 1.0" and r["base"] == "dev_gram"
    assert r["result"] == "see C:\\Users\\<user>\\x" and r["cells"]["crps u 0-1 km"][3] == "tie"
    assert clean(dict(rule="beats Earth-GRAM 2016 on 3/4"))["rule"] == GRAM_NOTE
    assert clean(dict(status="mail a@b.edu"))["status"] == "mail <email>"
    with tempfile.TemporaryDirectory() as t:
        s = Path(t) / "l.jsonl"
        s.write_text(json.dumps(dict(note="GRAM16 gap")) + "\n" + json.dumps(dict(note="ok")) + "\n", encoding="utf-8")
        c = export({"ledger.jsonl": s, "plan_rows.jsonl": Path(t) / "missing.jsonl"}, Path(t) / "out")
        assert c == {"ledger.jsonl": (2, 1)}, c
        assert [json.loads(l)["note"] for l in (Path(t) / "out/ledger.jsonl").read_text(encoding="utf-8").splitlines()] == [GRAM_NOTE, "ok"]
    h = scan("ok line\nGRAM ratio 0.93 on 3/4\nGRAM ratio 93 %\nsee C:/Users/bob/x\napi_key = 1\nvariogram .12\nname Zed", re.compile("zed", re.I))
    assert [(n, w) for n, w, _ in h] == [(2, "GRAM + bare number"), (4, "user folder"), (5, "secret?"), (7, "private")], h
    print("evidence_export selftest ok")


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        selftest()
    elif "--scan" in sys.argv:
        priv, bad = hook_patterns(), 0
        if priv is None:
            print("scan: no local pre-commit hook patterns; private identifiers are NOT checked", file=sys.stderr)
        for f in sys.argv[sys.argv.index("--scan") + 1:]:
            for n, why, l in scan(Path(f).read_text(encoding="utf-8"), priv):
                bad += 1
                # the line itself may hold the private text: print only its start
                print(f"{f}:{n}: {why}: {l[:60] if 'private' in why else l}")
        print(f"scan: {bad} lines to check")
        sys.exit(1 if bad else 0)
    else:
        for name, (n, g) in export().items():
            print(f"evidence: {name} {n} rows ({g} GRAM text fields replaced) -> {(DEST / name).relative_to(ROOT)}")
