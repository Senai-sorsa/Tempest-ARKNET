"""Pattern report from the results ledger (L5, 2026-12-21). It answers: what has worked, what never moves, which cells trade off, which levers were
never varied, how often the gate passes a pure seed swap, and where each idea in docs/ideas/ideas.jsonl stands.

  python scripts/ledger_build.py && python scripts/ledger_report.py     # writes docs/results/LEDGER_REPORT.md
  python scripts/ledger_report.py --selftest

Reads data/kit/ledger.jsonl, configs/rebuild/*.toml, train.DEFAULTS and docs/ideas/ideas.jsonl. Relative changes (%) and counts only, never absolute scores. Pairs against a reference (kind "ref":
Earth-GRAM, station climatology) are left out, so no GRAM number reaches this public file.
"""
import json, re, sys, tomllib
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median
from datetime import date

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/results/LEDGER_REPORT.md"
IDEAS = ROOT / "docs/ideas/ideas.jsonl"
# data/ is not in git: a fresh clone reads the committed copies that scripts/evidence_export.py writes
_kit = lambda n: ROOT / "data/kit" / n if (ROOT / "data/kit" / n).exists() else ROOT / "docs/results/evidence" / n
LEDGER = _kit("ledger.jsonl")
PLAN_ROWS = _kit("plan_rows.jsonl")   # scripts/plan_rows.py
CHAT = ROOT / "data/kit/chat_results.jsonl"     # scripts/chat_results.py
CLOSED = ROOT / "docs/plans/V3_CLOSED_IDEAS.md"
ISSUES = ROOT / "docs/ideas/issues.jsonl"     # main problems, iss.NN (docs/ideas/README.md)
# chat lines checked by hand (0wl, 2026-12-21): each is a sub-arm or multi-arm row (0ed, 0eh, 0nk, 0ny, 0sa = 0sab, 0uc, s1.93b,
# s1.94e), an info-only rule line (0na, 0r0), or a later re-read with its own row (0gj -> 0gn, 0ok -> 0ol / 0on). The plan rows are right.
REVIEWED = {"0ed", "0eh", "0gj", "0na", "0nk", "0ny", "0ok", "0r0", "0sa", "0uc", "s1.93b", "s1.94e"}
PID = re.compile(r"\b0[a-z0-9]{2,3}\b")
LIVE = ("open", "todo", "running", "parked")
STATUS = {"adopted", "closed", "in-code", "open", "parked", "out-of-scope"}
SOURCES = {"repo", "downloads", "chat", "gemini", "claude3"}
ISS_STATUS = {"open", "in-progress", "resolved", "parked"}
ISS_NEED = ("id", "title", "cell", "evidence", "plan_now", "status")
NEED = ("id", "title", "kind", "status", "mechanism", "targets", "levers", "plan_ids", "evidence", "sources")
ONE = ("training", "data", "arch", "post")
BOOK = {"eval_every", "keep_last", "patience", "val_rows", "train_only", "seed"}


def pct(x):
    return f"{100 * x:+.1f}%"


def corr(a, b):
    n = len(a)
    ma, mb = sum(a) / n, sum(b) / n
    va = sum((x - ma) ** 2 for x in a)
    vb = sum((y - mb) ** 2 for y in b)
    return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / (va * vb) ** 0.5 if va and vb else 0.0


def post_family(r):
    """The post step a pair adds: the first name token after whichever of base / parent config prefixes the variant; msw3a -> msw3."""
    strip = lambda n: n[3:] if n and n.startswith("b5_") else n
    v = strip(r["variant"])
    pre = [p for p in (strip(r["base"]), r["config"]) if p and v.startswith(p + "_")]
    if not pre:
        return "(unrelated names)"
    tail = v[len(max(pre, key=len)) + 1:]
    return re.sub(r"(msw\d)[a-c]$", r"\1", tail.split("_")[0])


def sim_gate(cells, targets):
    """v3_e_score.py rule on ledger cells: FAIL if a crps/tw cell is worse by > 0.5 % with CI above 0, PASS if also some target is better."""
    if any(m.startswith(("crps", "tw")) and c[3] == "worse" and c[0] > 0.005 for m, c in cells.items()):
        return "FAIL"
    return "PASS" if any(cells.get(t, [0, 0, 0, "tie"])[3] == "better" for t in targets) else "TIE"


def check_ideas(ideas):
    ids = [i.get("id") for i in ideas]
    assert len(ids) == len(set(ids)), "duplicate idea ids"
    for i in ideas:
        miss = [k for k in NEED if k not in i]
        assert not miss, f"idea {i.get('id')}: missing {miss}"
        assert i["status"] in STATUS, f"idea {i['id']}: status {i['status']!r}"
        assert all(isinstance(i[k], list) for k in ("targets", "levers", "plan_ids", "sources")), f"idea {i['id']}: list fields"
        # optional (added 2026-12-21): where the idea came from, and the iss.NN ids it targets
        assert i.get("source", "repo") in SOURCES, f"idea {i['id']}: source {i.get('source')!r}"
        assert isinstance(i.get("issues", []), list), f"idea {i['id']}: issues must be a list"


def check_issues(issues, ideas=()):
    """docs/ideas/issues.jsonl rows; every iss id an idea names must exist."""
    ids = [x.get("id") for x in issues]
    assert len(ids) == len(set(ids)), "duplicate issue ids"
    for x in issues:
        miss = [k for k in ISS_NEED if k not in x]
        assert not miss, f"issue {x.get('id')}: missing {miss}"
        assert re.fullmatch(r"iss\.\d{2,3}", x["id"]), f"issue id {x['id']!r} is not iss.NN"
        assert x["status"] in ISS_STATUS, f"issue {x['id']}: status {x['status']!r}"
    for i in ideas:
        bad = set(i.get("issues", [])) - set(ids)
        assert not bad, f"idea {i['id']}: unknown issues {sorted(bad)}"


def idea_pairs(i, rows):
    """Ledger pairs counted for an idea (see the §8 text)."""
    lv, pid = set(i["levers"]), set(i["plan_ids"])
    # a row whose note lists many ids (a range or a summary) says nothing about any one of them
    return [r for r in rows if (r["kind"] in ONE and lv & set(r["config_diff"])) or (len(r.get("plan_ids") or []) <= 3 and pid & set(r.get("plan_ids") or []))
            or i["id"] in (r.get("ideas") or [])]


def closed_rows(md):
    """(idea, evidence) rows of the "Closed on repo evidence" table in V3_CLOSED_IDEAS.md."""
    sec = md.split("## Closed on repo evidence", 1)[-1].split("\n## ", 1)[0] if "## Closed on repo evidence" in md else ""
    out = []
    for l in sec.splitlines():
        c = [x.strip() for x in l.strip().strip("|").split("|")]
        if len(c) >= 2 and l.startswith("|") and c[0] not in ("idea", "---"):
            out.append((c[0], c[1]))
    return out


def cell_name(s):
    """gate better / worse entries read "crps u 1-5 km +0.8%": drop the change."""
    return s.rsplit(" ", 1)[0]


def report(rows, configs=None, defaults=None, ideas=None, plan_rows=None, chat=None, closed=None, issues=None):
    """configs: {name: dict} of V3 configs; defaults: train.DEFAULTS; ideas: rows of ideas.jsonl; plan_rows: rows of
    data/kit/plan_rows.jsonl; chat: rows of data/kit/chat_results.jsonl; closed: closed_rows() of V3_CLOSED_IDEAS.md.
    Any of them None skips its section."""
    L = []
    w = L.append
    one = [r for r in rows if r["kind"] in ONE]
    seed = [r for r in rows if r["kind"] == "seed"]
    w("# Results ledger report")
    w("")
    w(f"Generated by `scripts/ledger_report.py` from `data/kit/ledger.jsonl` ({len(rows)} pairs; "
      f"newest {max(r['last'] for r in rows)[:10]}). Do not hand-edit: rebuild with "
      "`python scripts/ledger_build.py && python scripts/ledger_report.py`. Relative changes only; pairs against Earth-GRAM or "
      "station climatology are left out. A one-lever pair changes at most 4 config keys, or adds one post step.")
    w("")
    w("## 1. What was tried, and gate outcomes")
    w("")
    w("| kind | pairs | gated | PASS | TIE | FAIL |")
    w("|---|---|---|---|---|---|")
    for k in ("training", "data", "arch", "post", "multi", "seed", "other"):
        rs = [r for r in rows if r["kind"] == k]
        g = Counter((r["gate"] or {}).get("verdict") for r in rs)
        w(f"| {k} | {len(rs)} | {len(rs) - g[None]} | {g['PASS']} | {g['TIE']} | {g['FAIL']} |")
    w("")

    # noise band from seed-only pairs
    noise = defaultdict(list)
    for r in seed:
        for m, c in r["cells"].items():
            noise[m].append(c)
    w("## 2. Noise band: seed-only pairs (configs differ only in `seed`)")
    w("")
    w(f"{len(seed)} pairs. A change smaller than the max |seed| change on a cell is within seed noise, whatever its CI says. "
      "The last column counts cells the per-pair CI called better or worse on a pure seed swap: these are false calls.")
    w("")
    w("| cell | pairs | median abs | max abs | false calls |")
    w("|---|---|---|---|---|")
    for m in sorted(noise, key=lambda m: -max(abs(c[0]) for c in noise[m])):
        cs = noise[m]
        w(f"| {m} | {len(cs)} | {100 * median(abs(c[0]) for c in cs):.2f}% | {100 * max(abs(c[0]) for c in cs):.2f}% | "
          f"{sum(c[3] != 'tie' for c in cs)} |")
    w("")
    wide = [f"crps {v} {z} km" for v in "uvT" for z in ("0-1", "1-5", "5-12", "12-18")] + ["vario u", "vario v", "vario T"]
    real = Counter((r["gate"] or {}).get("verdict") for r in seed)
    w("**Gate on seed swaps (false-call rate).** The `v3_e_score.py` rule applied to the seed-only pairs, which should all be TIE:")
    w("")
    w("| targets | pairs | PASS | TIE | FAIL |")
    w("|---|---|---|---|---|")
    for name, t in (("default (vario u, v)", ["vario u", "vario v"]), ("wide (12 crps bands + vario u, v, T)", wide)):
        g = Counter(sim_gate(r["cells"], t) for r in seed)
        w(f"| {name}, recomputed | {len(seed)} | {g['PASS']} | {g['TIE']} | {g['FAIL']} |")
    w(f"| actual GATE rows | {len(seed) - real[None]} | {real['PASS']} | {real['TIE']} | {real['FAIL']} |")
    w("")
    w("A PASS or FAIL here is a verdict the gate gave to noise. Read one-seed verdicts with that rate in mind; it is why adoption needs 3 seeds.")
    w("")

    # per-cell scoreboard
    board = defaultdict(Counter)
    for r in one:
        for m, c in r["cells"].items():
            board[m][c[3]] += 1
    w("## 3. Cell scoreboard over one-lever pairs (better / tie / worse)")
    w("")
    w("Sorted from the cell that most rarely improves. The cells at the top are the hard ones: aim new ideas there, or accept them as a ceiling.")
    w("")
    w("| cell | pairs | better | worse | tie | better share | moved share |")
    w("|---|---|---|---|---|---|---|")
    for m in sorted(board, key=lambda m: board[m]["better"] / max(1, sum(board[m].values()))):
        b = board[m]
        n = sum(b.values())
        if n < 10:
            continue
        w(f"| {m} | {n} | {b['better']} | {b['worse']} | {b['tie']} | {b['better'] / n:.0%} | {(b['better'] + b['worse']) / n:.0%} |")
    w("")

    hard = [m for m in sorted(board, key=lambda m: board[m]["better"] / max(1, sum(board[m].values()))) if sum(board[m].values()) >= 10][:6]
    helped = defaultdict(Counter)
    for r in one:
        names = [f"post:{post_family(r)}"] if r["kind"] == "post" else [f"`{k}`" for k in set(r["config_diff"]) - BOOK]
        for m in hard:
            if m in r["cells"] and r["cells"][m][3] == "better":
                for n in names:
                    helped[m][n] += 1
    w("### 3b. What has moved the hard cells")
    w("")
    w("For the six hardest cells above: the levers and post families whose pairs improved them (count of pairs). A cell with almost nothing "
      "here has no working lever yet; that is where a new mechanism is needed.")
    w("")
    w("| cell | levers / post steps that improved it |")
    w("|---|---|")
    for m in hard:
        w(f"| {m} | {', '.join(f'{n} ({c})' for n, c in helped[m].most_common(6)) or '(nothing)'} |")
    w("")

    # trade-offs
    cells = sorted(board)
    pairs = []
    for i, a in enumerate(cells):
        for b in cells[i + 1:]:
            xs = [(r["cells"][a][0], r["cells"][b][0]) for r in one if a in r["cells"] and b in r["cells"]]
            if len(xs) >= 30:
                pairs.append((corr([x for x, _ in xs], [y for _, y in xs]), a, b, len(xs)))
    pairs.sort()
    w("## 4. Trade-offs: cell pairs that move in opposite directions")
    w("")
    w("Correlation of the relative change over one-lever pairs (at least 30 shared). A negative r means a lever that helps one cell tends to hurt the other. "
      "Look for an input or loss that breaks the link.")
    w("")
    w("| cell A | cell B | r | pairs |")
    w("|---|---|---|---|")
    for r_, a, b, n in pairs[:12]:
        if r_ < 0:
            w(f"| {a} | {b} | {r_:+.2f} | {n} |")
    w("")

    # levers
    lever = defaultdict(lambda: Counter())
    lever_cells = defaultdict(Counter)
    for r in one:
        if r["kind"] == "post":
            continue
        keys = set(r["config_diff"]) - BOOK
        g = (r["gate"] or {}).get("verdict", "ungated")
        for k in keys:
            lever[k][g] += 1
            lever[k]["pairs"] += 1
            for m, c in r["cells"].items():
                if c[3] == "better":
                    lever_cells[k][m] += 1
    w("## 5. Config levers in one-lever training / data / arch pairs")
    w("")
    w("| key | pairs | PASS | TIE | FAIL | ungated | cells it most often improved |")
    w("|---|---|---|---|---|---|---|")
    for k in sorted(lever, key=lambda k: -lever[k]["pairs"])[:30]:
        c = lever[k]
        top = ", ".join(f"{m} ({n})" for m, n in lever_cells[k].most_common(3))
        w(f"| `{k}` | {c['pairs']} | {c['PASS']} | {c['TIE']} | {c['FAIL']} | {c['ungated']} | {top} |")
    w("")

    if configs is not None:
        vals = defaultdict(set)
        for c in configs.values():
            for k, v in c.items():
                vals[k].add(json.dumps(v, sort_keys=True))
        for k in vals:  # a config that leaves a key out runs the train.py default, so that counts as a value too
            if defaults is not None and k in defaults and any(k not in c for c in configs.values()):
                vals[k].add(json.dumps(defaults[k], sort_keys=True, default=str))
        seen = defaultdict(int)
        for c in configs.values():
            for k in c:
                seen[k] += 1
        keys = set(vals) - BOOK - {"base"}
        fixed = sorted(k for k in keys if len(vals[k]) == 1 and seen[k] >= 2 and k not in lever)
        varied = sorted(k for k in keys if len(vals[k]) > 1 and k not in lever)
        w("## 6. Levers the ledger has no one-lever evidence on")
        w("")
        w(f"From {len(configs)} V3 configs (`configs/rebuild/gxs_*.toml`). Being in the recipe is not the same as being tested.")
        w("")
        w(f"**Fixed: the same value in every V3 config** ({len(fixed)}; a left-out key counts as its default). The value was inherited, never compared. "
          "A cheap 1-seed screen can move it.")
        w("")
        w(", ".join(f"`{k}` = {next(iter(vals[k]))} ({seen[k]})" for k in fixed) or "(none)")
        w("")
        w(f"**Varied, but never as a one-lever pair** ({len(varied)}). Changed only together with other keys, so its own effect is unknown.")
        w("")
        w(", ".join(f"`{k}`" for k in varied) or "(none)")
        w("")
        if defaults is not None:
            allset = set(defaults) & set().union(*(c.keys() for c in configs.values())) if configs else set()
            never = sorted(set(defaults) - allset - BOOK)
            w(f"**In code, never set in a V3 config** ({len(never)}): the `train.py` default has always been used. Some are V2-era switches.")
            w("")
            w(", ".join(f"`{k}` = {json.dumps(defaults[k], default=str)}" for k in never) or "(none)")
            w("")

    # post families
    fam = defaultdict(Counter)
    for r in one:
        if r["kind"] == "post":
            f = post_family(r)
            fam[f][(r["gate"] or {}).get("verdict", "ungated")] += 1
            for c in r["cells"].values():
                fam[f]["c_" + c[3]] += 1
    w("## 7. Post steps by family")
    w("")
    w("Post steps are backups, after model-side fixes (rulebook §2). Cell counts are summed over every pair in the family.")
    w("")
    w("| family | PASS | TIE | FAIL | ungated | cells better | cells worse |")
    w("|---|---|---|---|---|---|---|")
    npairs = lambda f: sum(v for k, v in fam[f].items() if not k.startswith("c_"))
    rest = Counter()
    for f in sorted(fam, key=lambda f: -npairs(f)):
        c = fam[f]
        if npairs(f) < 2:
            rest.update(c)
            rest["families"] += 1
            continue
        w(f"| {f} | {c['PASS']} | {c['TIE']} | {c['FAIL']} | {c['ungated']} | {c['c_better']} | {c['c_worse']} |")
    if rest:
        c = rest
        w(f"| ({c['families']} one-pair families) | {c['PASS']} | {c['TIE']} | {c['FAIL']} | {c['ungated']} | {c['c_better']} | {c['c_worse']} |")
    w("")

    if ideas is not None:
        check_ideas(ideas)
        w("## 8. Ideas list (`docs/ideas/ideas.jsonl`) against the ledger")
        w("")
        w("Pairs counted for an idea: one-lever pairs whose changed keys include one of its `levers`, plus any pair tagged with one of its "
          "`plan_ids` (rows tagged with more than 3 ids are skipped), plus any pair whose run was started with `TEMPEST_IDEA=<id>`. **Flag** marks an `open` or `in-code` idea that already has pairs (its status is stale), or an `adopted` / `closed` "
          "idea with no pairs (its evidence is outside the ledger: check `evidence`).")
        w("")
        w("| idea | status | pairs | PASS | TIE | FAIL | ungated | flag |")
        w("|---|---|---|---|---|---|---|---|")
        for i in ideas:
            if i["status"] == "out-of-scope":
                continue
            hit = idea_pairs(i, rows)
            g = Counter((r["gate"] or {}).get("verdict", "ungated") for r in hit)
            flag = ("has pairs" if hit and i["status"] in ("open", "in-code") else
                    "no pairs" if not hit and i["status"] in ("adopted", "closed") else "")
            w(f"| `{i['id']}` | {i['status']} | {len(hit)} | {g['PASS']} | {g['TIE']} | {g['FAIL']} | {g['ungated']} | {flag} |")
        w("")
        st = Counter(i["status"] for i in ideas)
        w("Status counts: " + ", ".join(f"{k} {st[k]}" for k in sorted(st)) + ". Open ideas aimed at the hard cells in §3b come first.")
        w("")

        fam_st = defaultdict(Counter)
        for i in ideas:
            fam_st[i["kind"]][i["status"]] += 1
        w("### 8b. Ideas by mechanism family")
        w("")
        w("A family with many closed ideas and nothing adopted is mined out; one with open ideas and no closed ones is untested ground.")
        w("")
        sts = ("adopted", "in-code", "open", "parked", "closed", "out-of-scope")
        w("| family | " + " | ".join(sts) + " |")
        w("|---|" + "---|" * len(sts))
        for f in sorted(fam_st, key=lambda f: (-fam_st[f]["open"], f)):
            w(f"| {f} | " + " | ".join(str(fam_st[f][k]) for k in sts) + " |")
        w("")
        rs_ = Counter(i.get("reason") for i in ideas if i.get("reason"))
        w("### 8c. Why ideas stopped, and the variant still owed")
        w("")
        w("`reason` tags of closed / parked ideas (`confounded` = the test did not isolate the idea, so it is not a clean negative): "
          + (", ".join(f"{k} {n}" for k, n in rs_.most_common()) or "none") + ".")
        w("")
        nv = [i for i in ideas if i.get("next_variant")]
        if nv:
            w("| idea | status | reason | next variant |")
            w("|---|---|---|---|")
            for i in nv:
                w(f"| `{i['id']}` | {i['status']} | {i.get('reason', '')} | {i['next_variant']} |")
            w("")
        if closed is not None:
            w("### 8d. Closed list (`docs/plans/V3_CLOSED_IDEAS.md`, repo-evidence table) against the ideas list")
            w("")
            w("Each closed-list row is matched to ideas through the plan ids in its evidence. `none` means the closure has no idea "
              "entry: add one (status closed, with `reason`) so §8 and the ideas tools see it.")
            w("")
            w("| closed-list row | plan ids | ideas |")
            w("|---|---|---|")
            for name, ev in closed:
                ids = set(PID.findall(ev))
                hit = [i["id"] for i in ideas if ids & set(i["plan_ids"])]
                w(f"| {name[:70]} | {', '.join(sorted(ids)) or '(none named)'} | {', '.join(hit) or ('none' if ids else 'cannot match')} |")
            w("")

    # dose coverage: values tried per lever in one-lever pairs
    dose = defaultdict(set)
    dose_g = defaultdict(Counter)
    for r in one:
        if r["kind"] == "post":
            continue
        for k, ab in r["config_diff"].items():
            if k in BOOK or not isinstance(ab, list) or len(ab) != 2:
                continue
            for v in ab:
                dose[k].add(json.dumps(v, sort_keys=True))
            dose_g[k][(r["gate"] or {}).get("verdict", "ungated")] += 1
    numeric = lambda vs: all(re.fullmatch(r"-?[\d.eE+-]+", v) for v in vs)
    w("## 9. Dose coverage: values tried per numeric lever")
    w("")
    w("Every value a lever took in one-lever pairs (both sides of the pair). A lever with a PASS but only two values has an unmapped "
      "dose curve: the next value up or down is a cheap, likely screen.")
    w("")
    w("| key | values tried | PASS | TIE | FAIL | note |")
    w("|---|---|---|---|---|---|")
    for k in sorted(dose, key=lambda k: (-dose_g[k]["PASS"], k)):
        vs = dose[k]
        if not numeric(vs):
            continue
        g = dose_g[k]
        srt = sorted(vs, key=float)
        note = "unmapped: try past the ends" if g["PASS"] and len(vs) <= 2 else ""
        w(f"| `{k}` | {', '.join(srt)} | {g['PASS']} | {g['TIE']} | {g['FAIL']} | {note} |")
    w("")

    # stacking: multi-key pairs against one-lever pairs
    w("## 10. Stacking: many-key pairs against one-lever pairs")
    w("")
    w("`multi` pairs change more than 4 config keys at once (stacks, recipe moves). Net cells = better minus worse per pair. Most `multi` "
      "pairs are a new recipe against an older base, so their win rate is biased upward: it does not show that stacked levers add up.")
    w("")
    w("| kind | pairs | gated | PASS share | mean net cells | share with net > 0 |")
    w("|---|---|---|---|---|---|")
    for k in ("training", "post", "multi"):
        rs = [r for r in rows if r["kind"] == k]
        if not rs:
            continue
        gated = [r for r in rs if r["gate"]]
        net = [r.get("n_better", 0) - r.get("n_worse", 0) for r in rs]
        w(f"| {k} | {len(rs)} | {len(gated)} | {sum(r['gate']['verdict'] == 'PASS' for r in gated) / max(1, len(gated)):.0%} | "
          f"{sum(net) / len(net):+.1f} | {sum(n > 0 for n in net) / len(net):.0%} |")
    w("")

    # hard cells over time
    week = lambda r: "%d-W%02d" % date.fromisoformat(r["last"][:10]).isocalendar()[:2]
    months = sorted({week(r) for r in one})
    w("## 11. Hard cells over time (one-lever pairs: improved / scored, by ISO week of the last score)")
    w("")
    w("If a hard cell never improves in any week, every lever tried so far misses its cause.")
    w("")
    w("| cell | " + " | ".join(months) + " |")
    w("|---|" + "---|" * len(months))
    for m in hard:
        row_ = []
        for mo in months:
            rs = [r for r in one if week(r) == mo and m in r["cells"]]
            row_.append(f"{sum(r['cells'][m][3] == 'better' for r in rs)}/{len(rs)}" if rs else "")
        w(f"| {m} | " + " | ".join(row_) + " |")
    w("")

    if plan_rows is not None:
        src = Counter((r["source"], r["verdict"]) for r in plan_rows)
        vs = ("PASS", "CONFIRMED", "KEPT", "BORDERLINE", "TIE", "MIXED", "FAIL", "MISS", "KILL", "FINDING", "open", "other")
        w("## 12. Every written experiment (`data/kit/plan_rows.jsonl`, from MASTER §7, the sprint plan and ALL_EXPERIMENTS)")
        w("")
        w(f"{len(plan_rows)} rows, built by `scripts/plan_rows.py`. This covers the V2 era and rows with no paired score in the ledger. "
          "Verdicts are the first upper-case verdict word in the result column; \"other\" rows are notes, code steps or prose results.")
        w("")
        w("| source | " + " | ".join(vs) + " |")
        w("|---|" + "---|" * len(vs))
        for s_ in sorted({r["source"] for r in plan_rows}):
            w(f"| {s_} | " + " | ".join(str(src[(s_, v)]) for v in vs) + " |")
        w("")
        lv = defaultdict(list)
        for r in plan_rows:
            for k in r["levers"]:
                lv[k].append(r)
        w("**Levers named in plan rows** (`train.py` keys in the row's what / rule text; at least 2 rows):")
        w("")
        w("| key | rows | PASS | TIE | FAIL | rows |")
        w("|---|---|---|---|---|---|")
        for k in sorted(lv, key=lambda k: -len(lv[k])):
            rs = lv[k]
            if len(rs) < 2:
                continue
            c = Counter(r["verdict"] for r in rs)
            w(f"| `{k}` | {len(rs)} | {c['PASS'] + c['CONFIRMED']} | {c['TIE']} | {c['FAIL']} | {', '.join(r['id'] for r in rs[:8])} |")
        w("")
        bad = [r for r in plan_rows if r["reason_tags"]]
        tags = Counter(t for r in bad for t in r["reason_tags"])
        w(f"**Why things failed** ({len(bad)} FAIL / TIE / MIXED / MISS / KILL rows with a reason tag; keyword tags, read the row before citing):")
        w("")
        w("| reason | rows | examples |")
        w("|---|---|---|")
        for t, n in tags.most_common():
            w(f"| {t} | {n} | {', '.join(r['id'] for r in bad if t in r['reason_tags'])[:80]} |")
        w("")
        if ideas is not None:
            kind = {i["id"]: i["kind"] for i in ideas}
            by = defaultdict(Counter)
            for r in plan_rows:
                for i in r["ideas"]:
                    by[kind.get(i, "?")][r["verdict"]] += 1
            w("**Plan-row verdicts by idea family** (rows linked to an idea through its `plan_ids`):")
            w("")
            w("| family | rows | PASS | TIE | FAIL | other |")
            w("|---|---|---|---|---|---|")
            for f in sorted(by, key=lambda f: -sum(by[f].values())):
                c = by[f]
                n = sum(c.values())
                p_ = c["PASS"] + c["CONFIRMED"] + c["KEPT"]
                w(f"| {f} | {n} | {p_} | {c['TIE']} | {c['FAIL']} | {n - p_ - c['TIE'] - c['FAIL']} |")
            w("")
    if chat is not None:
        c = Counter(r["documented"].split(":")[0] for r in chat)
        w("## 13. Chat cross-check (`data/kit/chat_results.jsonl`, from `scripts/chat_results.py`)")
        w("")
        w(f"{len(chat)} lines in past session transcripts name one plan id with one verdict: "
          + ", ".join(f"{k} {n}" for k, n in sorted(c.items())) + ". `missing` means the result was never written to a plan; "
          "`other` means the plan row's first verdict differs. Most `other` rows hold several comparisons or a later re-read, "
          "so check them by hand before calling a doc wrong.")
        w("")
        odd = [r for r in chat if r["documented"] != "same" and r["id"] not in REVIEWED]
        if REVIEWED:
            w(f"{sum(r['id'] in REVIEWED for r in chat if r['documented'] != 'same')} other / missing lines on ids checked by hand "
              "(`REVIEWED` in `scripts/ledger_report.py`) are left out below.")
            w("")
        if odd:
            w("| id | chat said | plan row says | date |")
            w("|---|---|---|---|")
            for r in odd:
                w(f"| {r['id']} | {r['verdict']} | {r['documented']} | {r['time'][:10]} |")
            w("")

    # fragile verdicts: every decisive cell sits near 0 or inside the seed band
    band = {m: max(abs(c[0]) for c in cs) for m, cs in noise.items()}
    frag = []
    for r in rows:
        g = r["gate"] or {}
        if r["kind"] == "seed" or g.get("verdict") not in ("PASS", "FAIL"):
            continue
        dec = [cell_name(x) for x in g.get("better" if g["verdict"] == "PASS" else "worse", [])]
        dec = [m for m in dec if m in r["cells"]]
        if not dec:
            continue
        why = []
        for m in dec:
            mu, lo, hi = r["cells"][m][:3]
            near = min(abs(lo), abs(hi)) < 0.1 * (hi - lo)
            inband = abs(mu) <= band.get(m, 0)
            if not (near or inband):
                break
            why.append(f"{m} {pct(mu)}" + (" CI edge" if near else "") + (" in seed band" if inband else ""))
        else:
            frag.append((r, why))
    w("## 14. Fragile verdicts (every decisive cell near 0 or inside the seed band)")
    w("")
    w("Gated pairs, seed swaps left out. Decisive cells are the gate's better cells for a PASS and its worse cells for a FAIL. A row is "
      "fragile when each decisive cell has a CI end within 10 % of the CI width from 0, or a change no larger than the §2 max |seed| "
      f"change for that cell. Re-score with `E_RNG_PER_ARM=1` and more seeds before building on one. {len(frag)} rows.")
    w("")
    if frag:
        w("| variant | base | verdict | last | decisive cells |")
        w("|---|---|---|---|---|")
        for r, why in sorted(frag, key=lambda t: t[0]["last"], reverse=True):
            w(f"| {r['variant']} | {r['base']} | {r['gate']['verdict']} | {r['last'][:10]} | {'; '.join(why)[:200]} |")
        w("")

    if plan_rows is not None:
        tgt = {i["id"]: i["targets"] for i in ideas or []}
        live = [r for r in plan_rows if r["source"] in ("V3_SPRINT_PLAN.md", "MASTER_PLAN.md") and r.get("status", "").lower().startswith(LIVE)]
        w("## 15. Plan now: open, todo, running and parked rows (sprint plan and MASTER §7)")
        w("")
        w(f"{len(live)} rows. Targets come from the ideas the row is linked to. Read the plan row itself before acting on one.")
        w("")
        w("| id | source | status | what | targets |")
        w("|---|---|---|---|---|")
        for r in live:
            t = sorted({x for i in r["ideas"] for x in tgt.get(i, [])})
            w(f"| {r['id']} | {r['source'].split('.')[0]} | {r['status'][:40]} | {r['what'][:110].replace('|', '/')} | {', '.join(t)[:80]} |")
        w("")
        vw = re.compile(r"\b(PASS|FAIL|TIE)\b")
        fix = [r for r in plan_rows if r.get("status", "").lower().startswith("done")
               and (r["verdict"] == "other" or len(set(vw.findall(r.get("result", "")))) > 1)]
        w("## 16. Result rows to fix (done, but no single verdict)")
        w("")
        w(f"{len(fix)} done rows whose result has no verdict word, or more than one of PASS / FAIL / TIE. Rulebook §2 asks for one verdict per "
          "result row: when one of these is next touched, lead its result with the verdict that counts (diagnostic rows may say FINDING).")
        w("")
        if fix:
            w("| id | source | verdict found | result starts |")
            w("|---|---|---|---|")
            for r in fix:
                w(f"| {r['id']} | {r['source'].split('.')[0]} | {','.join(sorted(set(vw.findall(r['result'])))) or 'none'} | "
                  f"{r['result'][:90].replace('|', '/')} |")
            w("")
    if issues is not None and ideas is not None:
        check_issues(issues, ideas)
        w("## 17. Issues (`docs/ideas/issues.jsonl`) and the ideas aimed at them")
        w("")
        w("Each issue with the ideas whose `issues` field names it: status, ledger pairs (PASS / TIE / FAIL, as in §8) and plan-row verdicts. "
          "**Unlinked** lists ideas whose `targets` match the issue cell but that do not name the issue: link them, or say why not. "
          "Rerun after the Gemini ideas run to see which issues moved.")
        w("")
        w("| issue | status | cell / symptom | linked ideas (status) | pairs P/T/F | plan rows | unlinked | plan now |")
        w("|---|---|---|---|---|---|---|---|")
        for x in issues:
            lk = [i for i in ideas if x["id"] in i.get("issues", [])]
            g = Counter((r["gate"] or {}).get("verdict", "ungated") for i in lk for r in idea_pairs(i, rows))
            lab = [f"`{i['id']}` ({i['status']})" for i in lk]
            pv = Counter(r["verdict"] for r in plan_rows or [] if {i["id"] for i in lk} & set(r.get("ideas") or []))
            c = x["cell"].lower()
            un = [i["id"] for i in ideas if i not in lk and any(t.lower() and (c.startswith(t.lower()) or t.lower().startswith(c)) for t in i["targets"])]
            w(f"| {x['id']} | {x['status']} | {x['cell']} | {', '.join(lab) or 'none'} | "
              f"{g['PASS']}/{g['TIE']}/{g['FAIL']} | {', '.join(f'{k} {pv[k]}' for k in sorted(pv)) or '-'} | {', '.join(un)[:80] or '-'} | {x['plan_now'][:60] or '(not filled)'} |")
        w("")
        src = Counter(i.get("source", "repo") for i in ideas)
        gem = [i["id"] for i in ideas if i.get("source") == "gemini"]
        w("Ideas by source: " + ", ".join(f"{k} {src[k]}" for k in sorted(src)) + (f". From Gemini: {', '.join(gem)}." if gem else "."))
        w("")
    return "\n".join(L) + "\n"


def selftest():
    assert abs(corr([1, 2, 3], [3, 2, 1]) + 1) < 1e-9 and corr([1, 1], [1, 2]) == 0.0
    assert post_family(dict(variant="lr_msw3b", config=None, base="lr")) == "msw3"
    assert post_family(dict(variant="gxs_a_s100_lqm70s50_sshigh", config="gxs_a_s100", base="gxs_a_s100_lqm70s50")) == "sshigh"
    assert post_family(dict(variant="x", config=None, base="y")) == "(unrelated names)"
    assert post_family(dict(variant="b5_gxs_a_s100_lqm70s50", config="gxs_a_s100", base="gxs_a_s100")) == "lqm70s50"
    cell = lambda v: [v, v - 0.01, v + 0.01, "better" if v < -0.005 else "worse" if v > 0.005 else "tie"]
    rows = [dict(kind="seed", variant="a2", base="a1", config="a2", gate=None, last="2026-01-01", config_diff={"seed": [1, 2]},
                 cells={"crps u 0-1 km": cell(0.003)})]
    rows += [dict(kind="training", variant=f"v{i}", base="a1", config=f"v{i}", last="2026-01-02", gate={"verdict": "PASS"},
                  config_diff={"lr": [1, 2]}, cells={"crps u 0-1 km": cell(-0.01 * i), "crps T 0-1 km": cell(0.01 * i)}) for i in range(40)]
    rows += [dict(kind="multi", variant="m", base="a1", config="m", gate={"verdict": "PASS"}, last="2026-01-01", config_diff={"x": [1, 2]},
                  plan_ids=["0zz", "0z1", "0z2", "0z3"], cells={})]
    rows += [dict(kind="seed", variant="a3", base="a1", config="a3", gate={"verdict": "FAIL"}, last="2026-01-01", config_diff={"seed": [1, 3]},
                  cells={"crps u 0-1 km": cell(0.02), "vario u": cell(-0.01)})]
    cfgs = {"a1": {"lr": 1, "noise_t_dims": 8, "seed": 1}, "a2": {"lr": 2, "noise_t_dims": 8, "ema": 1}, "a3": {"lr": 2, "ema": 2}}
    ideas = [dict(id="t", title="t", kind="noise", status="in-code", mechanism="", targets=[], levers=["lr"], plan_ids=[], evidence="", sources=[]),
             dict(id="u", title="u", kind="noise", status="closed", mechanism="", targets=[], levers=["zz"], plan_ids=["0zz"], evidence="", sources=[])]
    md = report(rows, cfgs, {"lr": 1, "noise_t_dims": 0, "noise_t_clip": 8.0, "seed": 0}, ideas)
    assert "| `lr` | 40 | 40 |" in md and "base_mean" not in md
    assert "`noise_t_dims` = 8 (2)" not in md and "**Varied, but never as a one-lever pair** (2)" in md and "`ema`, `noise_t_dims`" in md
    md2 = report(rows, cfgs, None, None)
    assert "`noise_t_dims` = 8 (2)" in md2 and "In code, never set" not in md2 and "## 8." not in md2
    assert "`noise_t_clip` = 8.0" in md and "`seed` =" not in md
    assert "| default (vario u, v), recomputed | 2 | 0 | 1 | 1 |" in md and "| actual GATE rows | 1 | 0 | 0 | 1 |" in md
    assert "| `t` | in-code | 40 | 40 | 0 | 0 | 0 | has pairs |" in md and "| `u` | closed | 0 | 0 | 0 | 0 | 0 | no pairs |" in md
    assert "| crps T 0-1 km | `lr` (" not in md and "| crps T 0-1 km | (nothing) |" in md
    assert sim_gate({"vario u": cell(-0.01)}, ["vario u"]) == "PASS" and sim_gate({"tw T<q10 0-1 km": cell(0.004)}, ["vario u"]) == "TIE"
    for bad in ([ideas[0], ideas[0]], [dict(ideas[0], status="maybe")], [{"id": "x"}]):
        try:
            check_ideas(bad)
        except AssertionError:
            continue
        raise AssertionError(f"check_ideas accepted {bad}")
    assert "| crps T 0-1 km | crps u 0-1 km | -1.00 | 40 |" in md
    assert "| `lr` | 1, 2 | 40 | 0 | 0 | unmapped: try past the ends |" in md and "### 8b." in md and "| noise | 0 | 1 | 0 | 0 | 1 | 0 |" in md
    assert "## 11." in md and "| crps T 0-1 km | 0/40 |" in md and "2026-W01" in md and "## 12." not in md
    pr = [dict(id="0a1", source="MASTER_PLAN.md", verdict="FAIL", levers=["lr"], ideas=["t"], reason_tags=["no_gain"]),
          dict(id="0a2", source="MASTER_PLAN.md", verdict="PASS", levers=["lr"], ideas=["t"], reason_tags=[])]
    md3 = report(rows, cfgs, None, ideas, pr)
    assert "| MASTER_PLAN.md | 1 | 0 | 0 | 0 | 0 | 0 | 1 |" in md3 and "| `lr` | 2 | 1 | 0 | 1 | 0a1, 0a2 |" in md3
    assert "| no_gain | 1 | 0a1 |" in md3 and "| noise | 2 | 1 | 0 | 1 | 0 |" in md3
    md4 = report(rows, None, None, None, None, [dict(id="0a1", verdict="PASS", documented="other:FAIL", time="2026-12-01T00"),
                                                 dict(id="0a2", verdict="FAIL", documented="same", time="2026-12-01T00")])
    assert "## 13." in md4 and "other 1, same 1" in md4 and "| 0a1 | PASS | other:FAIL | 2026-12-01 |" in md4 and "| 0a2 |" not in md4
    # 14: a PASS whose only decisive cell has its CI edge at 0 is fragile; a clear PASS is not
    fr = rows + [dict(kind="training", variant="fz", base="a1", config="fz", last="2026-01-03", config_diff={"lr": [1, 3]},
                      gate={"verdict": "PASS", "better": ["vario u -1.0%"], "worse": []}, cells={"vario u": [-0.01, -0.02, -0.0005, "better"]}),
                 dict(kind="training", variant="fc", base="a1", config="fc", last="2026-01-03", config_diff={"lr": [1, 4]},
                      gate={"verdict": "PASS", "better": ["vario u -5.0%"], "worse": []}, cells={"vario u": [-0.05, -0.06, -0.04, "better"]})]
    md5 = report(fr, None, None, None)
    assert "## 14." in md5 and "| fz | a1 | PASS | 2026-01-03 | vario u -1.0% CI edge in seed band |" in md5 and "| fc |" not in md5
    assert "## 15." not in md5 and cell_name("crps u 1-5 km +0.8%") == "crps u 1-5 km"
    pr2 = [dict(id="s9.1", source="V3_SPRINT_PLAN.md", status="open", what="try x", result="", verdict="open", ideas=["t"], levers=[], reason_tags=[]),
           dict(id="0b1", source="MASTER_PLAN.md", status="done", what="y", result="PASS on u, FAIL on T", verdict="PASS", ideas=[], levers=[], reason_tags=[]),
           dict(id="0b2", source="MASTER_PLAN.md", status="done", what="z", result="FAIL: worse", verdict="FAIL", ideas=[], levers=[], reason_tags=[]),
           dict(id="0b3", source="MASTER_PLAN.md", status="done (0b1)", what="w", result="code step", verdict="other", ideas=[], levers=[], reason_tags=[])]
    ideas2 = [dict(ideas[0], targets=["crps u 0-1 km"], reason="confounded", next_variant="solo screen"), ideas[1]]
    cl = closed_rows("x\n## Closed on repo evidence\n\n| idea | evidence | reopen if |\n| --- | --- | --- |\n| A | 0zz FAIL | |\n| B | 0q1 FAIL | |\n| C | many rows | |\n\n## Closed by rule\n| R | lock |\n")
    assert cl == [("A", "0zz FAIL"), ("B", "0q1 FAIL"), ("C", "many rows")], cl
    md6 = report(rows, None, None, ideas2, pr2, None, cl)
    assert "| s9.1 | V3_SPRINT_PLAN | open | try x | crps u 0-1 km |" in md6 and "| 0b1 | MASTER_PLAN | FAIL,PASS |" in md6
    assert "| 0b3 | MASTER_PLAN | none |" in md6 and "| 0b2 |" not in md6.split("## 16.")[1]
    assert "confounded 1" in md6 and "| `t` | in-code | confounded | solo screen |" in md6
    assert "| A | 0zz | u |" in md6 and "| B | 0q1 | none |" in md6 and "| C | (none named) | cannot match |" in md6
    # 17: linked idea, unlinked target match, gemini source line; bad issue rows refused
    iss = [dict(id="iss.01", title="u low", cell="crps u 0-1 km", evidence="§3", plan_now="0a1 queued", status="open")]
    ideas3 = [dict(ideas[0], issues=["iss.01"], source="gemini"), dict(ideas[1], targets=["crps u"])]
    md7 = report(rows, None, None, ideas3, pr, None, None, iss)
    assert "| iss.01 | open | crps u 0-1 km | `t` (in-code) | 40/0/0 | FAIL 1, PASS 1 | u | 0a1 queued |" in md7, md7.split("## 17.")[1]
    assert "Ideas by source: gemini 1, repo 1. From Gemini: t." in md7 and "## 17." not in md6
    for bad_i, bad_d in (([dict(iss[0], id="x1")], ideas), ([dict(iss[0], status="done")], ideas), (iss, [dict(ideas[0], issues=["iss.09"])])):
        try:
            check_issues(bad_i, bad_d)
        except AssertionError:
            continue
        raise AssertionError(f"check_issues accepted {bad_i} / {bad_d}")
    try:
        check_ideas([dict(ideas[0], source="blog")])
        raise RuntimeError("check_ideas accepted source blog")
    except AssertionError:
        pass
    print("ledger_report selftest ok")


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        selftest()
    else:
        rows = [json.loads(l) for l in open(LEDGER, encoding="utf-8")]
        configs = {}
        for p in sorted((ROOT / "configs/rebuild").glob("gxs_*.toml")):
            try:
                configs[p.stem] = tomllib.loads(p.read_text(encoding="utf-8"))
            except tomllib.TOMLDecodeError as e:
                print(f"skip {p.name}: {e}", file=sys.stderr)
        sys.path.insert(0, str(ROOT))
        from tempest.generator.train import DEFAULTS
        ideas = [json.loads(l) for l in open(IDEAS, encoding="utf-8") if l.strip()]
        plan_rows = [json.loads(l) for l in open(PLAN_ROWS, encoding="utf-8")] if PLAN_ROWS.exists() else None
        chat = [json.loads(l) for l in open(CHAT, encoding="utf-8")] if CHAT.exists() else None
        closed = closed_rows(CLOSED.read_text(encoding="utf-8")) if CLOSED.exists() else None
        issues = [json.loads(l) for l in open(ISSUES, encoding="utf-8") if l.strip()] if ISSUES.exists() else None
        md = report(rows, configs, DEFAULTS, ideas, plan_rows, chat, closed, issues)
        tmp = OUT.with_suffix(".tmp")
        tmp.write_text(md, encoding="utf-8")
        tmp.replace(OUT)
        print(f"wrote {OUT.relative_to(ROOT)} ({len(md.splitlines())} lines)")
