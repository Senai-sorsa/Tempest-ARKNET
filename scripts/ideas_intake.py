"""Take a Gemini (or other outside) idea list into docs/ideas/ideas.jsonl, tied to the issues in docs/ideas/issues.jsonl.

  python scripts/ideas_intake.py ANSWER.json|ANSWER.md            # dry run: checks, duplicates, draft plan rows
  python scripts/ideas_intake.py ANSWER.json --apply              # also appends the new ideas (status open, source gemini)
  python scripts/ideas_intake.py --selftest

The answer is untrusted input. It is read as data only: a JSON list of objects (or {"ideas": [...]}), or a markdown table
whose header row names the fields. Fields per idea (docs/ideas/GEMINI_BRIEF_TEMPLATE.md, section H):
  title, issues (iss ids), evidence, mechanism, targets, levers, change (lever and dose), cost, pass_rule, kind, overlap, risk
An idea with no issue id, or an issue id not in issues.jsonl, is refused. An idea whose levers overlap an existing idea, or
whose title or mechanism reads like one (ideas list or V3_CLOSED_IDEAS.md), is held as a duplicate and not added.
"""
import difflib
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ledger_report import CLOSED, IDEAS, ISSUES, check_ideas, check_issues, closed_rows  # noqa: E402

KINDS = {"training", "noise", "arch", "post", "ensemble", "data", "calibration", "scoring", "analysis", "other"}
LISTS = ("issues", "targets", "levers")
TEXT = ("title", "evidence", "mechanism", "change", "cost", "pass_rule", "kind", "overlap", "risk")
ALIAS = {"issue": "issues", "issue id": "issues", "pass rule": "pass_rule", "lever": "levers", "target": "targets", "dose": "change"}
CAP = 1500  # characters per text field; longer answers are cut
SIM = 0.6   # difflib ratio at which two titles or mechanisms count as the same idea
SEED_RULE = ("1-seed screen; 2-seed judge only if the target moves by at least half the rule; the arm holds on the seed mean and no seed "
             "has a cell > 0.5 pt worse with CI > 0; close call: `E_RNG_PER_ARM=1` (rulebook §6.3-§6.4)")


def clean(s):
    """One line of plain text: no control characters, no table pipes, capped."""
    s = re.sub(r"[\x00-\x1f\x7f]+", " ", str(s)).replace("|", "/").strip()
    return s[:CAP]


def as_list(v):
    if isinstance(v, list):
        return [clean(x) for x in v if clean(x)]
    return [clean(x) for x in re.split(r"[,;]", str(v or "")) if clean(x)]


def parse(text):
    """Raw idea dicts from JSON or a markdown table."""
    t = text.strip()
    if t.startswith(("[", "{")) or t.startswith("```"):
        t = re.sub(r"^```\w*\s*|\s*```$", "", t)
        d = json.loads(t)
        d = d.get("ideas", d) if isinstance(d, dict) else d
        if not isinstance(d, list) or not all(isinstance(x, dict) for x in d):
            raise ValueError("JSON answer must be a list of objects, or {\"ideas\": [...]}")
        return d
    rows = [l.strip() for l in t.splitlines() if l.strip().startswith("|")]
    if len(rows) < 3:
        raise ValueError("no JSON list and no markdown table found")
    cut = lambda l: [c.strip() for c in l.strip().strip("|").split("|")]
    head = [ALIAS.get(h.lower().strip("* `"), h.lower().strip("* `").replace(" ", "_")) for h in cut(rows[0])]
    return [dict(zip(head, cut(l))) for l in rows[2:] if not set(l) <= set("|-: ")]


def normalise(raw):
    d = {ALIAS.get(str(k).lower(), str(k).lower().replace(" ", "_")): v for k, v in raw.items()}
    out = {k: as_list(d.get(k)) for k in LISTS}
    out.update({k: clean(d.get(k, "")) for k in TEXT})
    out["issues"] = [x.lower() for x in out["issues"]]
    out["kind"] = out["kind"].lower() if out["kind"].lower() in KINDS else "other"
    return out


def slug(title, taken):
    ws = [w for w in re.sub(r"[^a-z0-9 ]", " ", title.lower()).split() if w not in STOP]
    base = "-".join(ws[:4]) or "idea"
    s, n = base, 2
    while s in taken:
        s, n = f"{base}-{n}", n + 1
    taken.add(s)
    return s


STOP = {"a", "an", "the", "of", "for", "and", "to", "on", "in", "with", "by", "per"}


def words(s):
    return {w for w in re.sub(r"[^a-z0-9 ]", " ", s.lower()).split() if w not in STOP}


def sim(a, b):
    """Character ratio, or the share of the shorter text's words found in the longer one (a short title inside a long one)."""
    if not (a and b):
        return 0.0
    wa, wb = words(a), words(b)
    share = len(wa & wb) / min(len(wa), len(wb)) if min(len(wa), len(wb)) >= 2 else 0.0
    return max(difflib.SequenceMatcher(None, a.lower(), b.lower()).ratio(), share)


def duplicates(x, ideas, closed):
    """Why x looks like an idea already listed (empty list: new)."""
    why = []
    for i in ideas:
        same = sorted(set(x["levers"]) & set(i["levers"]))
        if same:
            why.append(f"`{i['id']}` ({i['status']}): same lever {', '.join(same)}")
        elif max(sim(x["title"], i["title"]), sim(x["mechanism"], i["mechanism"])) >= SIM:
            why.append(f"`{i['id']}` ({i['status']}): similar title or mechanism")
    why += [f"closed list: {name[:60]}" for name, _ in closed if sim(x["title"], name) >= SIM]
    return why


def intake(raws, ideas, issues, closed, src_name):
    """(new idea rows, refused [(title, reason)], duplicates [(title, reasons)], draft plan rows)."""
    known = {x["id"] for x in issues}
    taken = {i["id"] for i in ideas}
    new, refused, dup, rows = [], [], [], []
    for raw in raws:
        x = normalise(raw)
        if not x["title"]:
            refused.append(("(no title)", "no title"))
            continue
        if not x["issues"]:
            refused.append((x["title"], "no issue id: name the iss.NN it targets"))
            continue
        bad = [i for i in x["issues"] if i not in known]
        if bad:
            refused.append((x["title"], f"unknown issue ids {bad} (not in issues.jsonl)"))
            continue
        why = duplicates(x, ideas + new, closed)
        if why:
            dup.append((x["title"], why))
            continue
        ev = "; ".join(f"{k}: {x[k]}" for k in ("evidence", "change", "cost", "pass_rule", "overlap", "risk") if x[k])
        new.append(dict(id=slug(x["title"], taken), title=x["title"], kind=x["kind"], status="open", mechanism=x["mechanism"],
                        targets=x["targets"], levers=x["levers"], plan_ids=[], evidence=ev, sources=[f"gemini:{src_name}"],
                        reason="", next_variant="", source="gemini", issues=x["issues"]))
        rows.append(f"| <tag>.{len(rows) + 1:02d} | {x['title']}: {x['change'] or '(change not given)'} (idea `{new[-1]['id']}`, "
                    f"{', '.join(x['issues'])}) | {x['pass_rule'] or '(write the pass rule before the run)'}; seeds: {SEED_RULE} | | "
                    f"{x['evidence'][:200] or '-'} | todo |")
    return new, refused, dup, rows


def main(argv):
    path = Path(argv[0])
    ideas = [json.loads(l) for l in open(IDEAS, encoding="utf-8") if l.strip()]
    issues = [json.loads(l) for l in open(ISSUES, encoding="utf-8") if l.strip()]
    check_issues(issues, ideas)
    closed = closed_rows(CLOSED.read_text(encoding="utf-8")) if CLOSED.exists() else []
    new, refused, dup, rows = intake(parse(path.read_text(encoding="utf-8")), ideas, issues, closed, path.name)
    for t, r in refused:
        print(f"REFUSED  {t[:80]}: {r}")
    for t, why in dup:
        print(f"DUPLICATE {t[:80]}: " + "; ".join(why[:4]))
    for i in new:
        print(f"NEW      {i['id']} -> {', '.join(i['issues'])}")
    if rows:
        print("\nDraft rows for the plan's session section (replace <tag>, check each pass rule against LEDGER_REPORT §2):\n")
        print("| id | what (config / script) | pass rule (set before) | result | evidence | status |\n|---|---|---|---|---|---|")
        print("\n".join(rows))
    if "--apply" in argv and new:
        check_ideas(ideas + new)
        old = IDEAS.read_text(encoding="utf-8")
        tmp = IDEAS.with_suffix(".tmp")
        tmp.write_text(old.rstrip("\n") + "\n" + "".join(json.dumps(i) + "\n" for i in new), encoding="utf-8", newline="\n")
        tmp.replace(IDEAS)
        print(f"\nadded {len(new)} ideas to {IDEAS.name}; run `bash scripts/ideas_refresh.sh` to update LEDGER_REPORT")
    elif new:
        print("\ndry run: nothing written (add --apply)")


def selftest():
    ideas = [dict(id="studt-noise", title="Student-t latent noise", kind="noise", status="adopted", mechanism="heavy tails on some latent dims",
                  targets=[], levers=["noise_t_dims"], plan_ids=[], evidence="", sources=[], source="repo", issues=[])]
    issues = [dict(id="iss.01", title="v mid", cell="crps v 5-12 km", evidence="§3", plan_now="", status="open")]
    closed = [("Climate blend variants", "0r9 FAIL")]
    js = json.dumps({"ideas": [
        {"title": "Shear-aware loss weight", "issue": "ISS.01", "levers": "shear_w", "mechanism": "weights the 5-12 km shear", "pass rule": "crps v 5-12 km -1%",
         "change": "shear_w 0.1, 0.3", "kind": "training", "targets": ["crps v 5-12 km"], "evidence": "§3b: nothing moved it\x07"},
        {"title": "No issue here", "levers": ["x"]},
        {"title": "Bad issue", "issues": ["iss.99"]},
        {"title": "More t dims", "issues": ["iss.01"], "levers": ["noise_t_dims"]},
        {"title": "Climate blend variants again", "issues": ["iss.01"]},
        {"title": "Shear aware loss weight", "issues": ["iss.01"], "mechanism": "other"}]})
    new, ref, dup, rows = intake(parse(js), ideas, issues, closed, "brief.md")
    assert [i["id"] for i in new] == ["shear-aware-loss-weight"] and new[0]["issues"] == ["iss.01"] and new[0]["source"] == "gemini"
    assert new[0]["sources"] == ["gemini:brief.md"] and "\x07" not in new[0]["evidence"] and "pass_rule: crps v 5-12 km -1%" in new[0]["evidence"]
    assert [r[0] for r in ref] == ["No issue here", "Bad issue"] and "no issue id" in ref[0][1]
    assert [d[0] for d in dup] == ["More t dims", "Climate blend variants again", "Shear aware loss weight"]
    assert "same lever noise_t_dims" in dup[0][1][0] and dup[1][1][0].startswith("closed list") and "shear-aware-loss-weight" in dup[2][1][0]
    assert rows[0].startswith("| <tag>.01 | Shear-aware loss weight: shear_w 0.1, 0.3 (idea `shear-aware-loss-weight`, iss.01) | crps v 5-12 km -1%; seeds:")
    check_ideas(ideas + new)
    check_issues(issues, ideas + new)
    md = "Some text\n\n| Title | Issue | Levers | Pass rule |\n|---|---|---|---|\n| Wider init | iss.01 | init_w; init_b | v -1% |\n"
    p = parse(md)
    assert p == [{"title": "Wider init", "issues": "iss.01", "levers": "init_w; init_b", "pass_rule": "v -1%"}], p
    assert normalise(p[0])["levers"] == ["init_w", "init_b"] and normalise({"title": "x", "kind": "weird"})["kind"] == "other"
    assert sim("Student-t latent noise wider", "Student-t latent noise (heavy-tailed draws on part of the noise vector)") >= SIM
    assert sim("Shear-aware loss weight", "Wider init") < SIM and sim("", "x") == 0.0
    assert slug("The shear weight", {"shear-weight"}) == "shear-weight-2" and clean("a|b\nc") == "a/b c"
    for bad in ("just prose", '{"ideas": "x"}'):
        try:
            parse(bad)
        except ValueError:
            continue
        raise AssertionError(f"parse accepted {bad!r}")
    print("ideas_intake selftest ok")


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        selftest()
    elif len(sys.argv) > 1 and not sys.argv[1].startswith("--"):
        main(sys.argv[1:])
    else:
        sys.exit(__doc__)
