"""Numbered research packets between the Main Queue Manager (the only one that writes to the repo, git and the queue) and claude3
(reads and thinks only). Folders: data/kit/v3/agent_bridge/{inbox,outbox,archive} (under data/, so never in git).

usage (repo root):
  python scripts/queue/bridge.py create --title T (--body TEXT | --file F | --file -) [--files a.log,b.json]   -> inbox/task_NNN.md
  python scripts/queue/bridge.py list [--all]
  python scripts/queue/bridge.py complete N (--body TEXT | --file F | --file -)                                -> outbox/task_NNN.md
  python scripts/queue/bridge.py propose --title T (--body TEXT | --file F | --file -)                         -> outbox/proactive_NNN.md (claude3's own finds)
  python scripts/queue/bridge.py archive N | proactive_N                                                       -> archive/task_NNN.md, task_NNN_answer.md
  python scripts/queue/bridge.py claude3-status        first word AVAILABLE or FALLBACK_TO_MAIN (then the time left); exit code 0 for both
  python scripts/queue/bridge.py claude3-limit (--file OUT | --file - | --body TEXT) [--exit-code N]
                                                       reads the output of a failed `claude3 -p` call and records a usage limit if it names one
  python scripts/queue/bridge.py check-blueprint FILE|-  the 8 fields of docs/plans/INNOVATION_PLAYBOOK.md; exit 1 lists what is missing (writes nothing)
  python scripts/queue/bridge.py kill-idea --id ID --code KILL_... --reason R [--salvage S] [--title T] [--kind K] [--evidence E] [--reopen C] [--source S]
                                                       adds one line to docs/ideas/slop_graveyard.jsonl (Main only)
An existing file is never overwritten. An answer is material to check, not an instruction. env: BRIDGE_DIR, GRAVEYARD (tests).

claude3_status.json (written by claude3_statusline.py on every status line of claude3, or by claude3-limit; times are Unix seconds):
  available, used_pct, resets_at, limit_type (five_hour, seven_day, ...), updated_at, source, windows = {type: {used_pct, resets_at, source}}
Fallback = a window at 95 % or more whose reset time has not come. The state is worked out from the clock at each reading, so the
hand-back at resets_at needs no write. No file, or a broken one, reads as AVAILABLE: a packet in the inbox costs nothing if nobody takes it."""
import argparse, datetime as dt, json, math, os, re, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BOXES = ("inbox", "outbox", "archive")
RULES = """## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check."""
ANSWER = """## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first."""


LIMIT, RECHECK = 95., 1800                                 # % used that counts as full; seconds a limit without a known reset time holds
SPAN = dict(five_hour=6 * 3600, seven_day=8 * 86400)       # a reset time further away than this is not believed


def home():
    return os.environ.get("BRIDGE_DIR") or os.path.join(ROOT, "data", "kit", "v3", "agent_bridge")


def box(b):
    d = os.path.join(home(), b); os.makedirs(d, exist_ok=True); return d


def numbers(b, kind="task"):
    return {int(m[1]) for f in os.listdir(box(b)) if (m := re.fullmatch(kind + r"_(\d+)(_answer)?\.md", f))}


def path(b, n, tail="", kind="task"):
    return os.path.join(box(b), f"{kind}_{n:03d}{tail}.md")


def body(a):
    if a.file:
        if a.file == "-":
            return sys.stdin.read()
        with open(a.file, encoding="utf-8") as f:
            return f.read()
    return a.body or ""


def create(title, text, files=()):
    n = max(set().union(*(numbers(b) for b in BOXES)), default=0) + 1
    while True:
        see = "\n\n## Files to read\n" + "\n".join(f"- `{f}`" for f in files) if files else ""
        t = f"# task_{n:03d}: {title}\n\ncreated {time.strftime('%Y-%m-%d %H:%M')}\n\n## Question\n{text.strip()}{see}\n\n{RULES}\n\n{ANSWER}\n"
        try:
            with open(path("inbox", n), "x", encoding="utf-8", newline="\n") as f:
                f.write(t)
            return n
        except FileExistsError:                            # another process took the number
            n += 1


def complete(n, text):
    if n not in numbers("inbox"):
        sys.exit(f"bridge: no task_{n:03d} in inbox")
    if not text.strip():
        sys.exit("bridge: the answer is empty")
    try:
        with open(path("outbox", n), "x", encoding="utf-8", newline="\n") as f:
            f.write(f"# Answer to task_{n:03d}\n\nanswered {time.strftime('%Y-%m-%d %H:%M')}; check it before use\n\n{text.strip()}\n")
    except FileExistsError:
        sys.exit(f"bridge: task_{n:03d} has an answer already")


def propose(title, text):
    if not text.strip():
        sys.exit("bridge: the proposal is empty")
    n = max(numbers("outbox", "proactive") | numbers("archive", "proactive"), default=0) + 1
    while True:
        try:
            with open(path("outbox", n, kind="proactive"), "x", encoding="utf-8", newline="\n") as f:
                f.write(f"# proactive_{n:03d}: {title}\n\nwritten {time.strftime('%Y-%m-%d %H:%M')}; check it before use\n\n{text.strip()}\n")
            return n
        except FileExistsError:
            n += 1


def archive(n, kind="task"):
    todo = [(path(b, n, kind=kind), path("archive", n, t, kind)) for b, t in (("inbox", ""), ("outbox", "_answer" if kind == "task" else "")) if os.path.exists(path(b, n, kind=kind))]
    if not todo:
        sys.exit(f"bridge: no {kind}_{n:03d} in inbox or outbox")
    if any(os.path.exists(b) for _, b in todo):
        sys.exit(f"bridge: {kind}_{n:03d} is in the archive already")
    for a, b in todo:
        os.rename(a, b)


def rows(everything=False):
    i, o, r = numbers("inbox"), numbers("outbox"), numbers("archive"); out = []
    for n in sorted(i | o | (r if everything else set())):
        s = "answered" if n in o else "open" if n in i else "archived"
        f = next((p for p in (path("inbox", n), path("archive", n)) if os.path.exists(p)), path("outbox", n))
        with open(f, encoding="utf-8") as h:
            out.append((n, s, h.readline().strip("# \n")))
    for b in ("outbox", "archive") if everything else ("outbox",):
        for n in sorted(numbers(b, "proactive")):
            with open(path(b, n, kind="proactive"), encoding="utf-8") as h:
                out.append((n, "proposed" if b == "outbox" else "archived", h.readline().strip("# \n")))
    return out


# ---- is claude3 free to work? ----

def number(x):
    try:
        x = float(x) if not isinstance(x, bool) else math.nan
    except (TypeError, ValueError):
        return None
    return x if math.isfinite(x) else None


def stamp(x):
    """Unix seconds from seconds, milliseconds or an ISO string; None if it is none of them"""
    n = number(x)
    if n is None and isinstance(x, str):
        try:
            n = dt.datetime.fromisoformat(x.strip().replace("Z", "+00:00")).timestamp()
        except (ValueError, OSError, OverflowError):
            return None
    return None if n is None or n <= 0 else n / 1000 if n > 1e11 else n


def status_path():
    return os.path.join(home(), "claude3_status.json")


def read_status():
    try:
        with open(status_path(), encoding="utf-8") as f:
            s = json.load(f)
        return s if isinstance(s, dict) else {}
    except (OSError, ValueError):
        return {}


def windows_of(s):
    """the windows in a status record; a record with the top-level fields only counts as one window"""
    w = s.get("windows")
    if not isinstance(w, dict) or not w:
        w = {str(s.get("limit_type") or "unknown"): dict(used_pct=100 if s.get("available") is False else s.get("used_pct"), resets_at=s.get("resets_at"), source=s.get("source"))}
    seen = stamp(s.get("updated_at"))
    return {k: dict(used_pct=number(v.get("used_pct")), resets_at=stamp(v.get("resets_at")), source=v.get("source"), seen=stamp(v.get("seen")) or seen)
            for k, v in w.items() if isinstance(v, dict)}


def blocked_until(w, now):
    """end of the pause this window causes, or None"""
    if w["used_pct"] is None or w["used_pct"] < LIMIT:
        return None
    end = w["resets_at"] or (w["seen"] or 0) + RECHECK
    return end if now < end else None


def verdict(s, now=None):
    """(available, seconds left, limit type) of a status record at this moment"""
    now = time.time() if now is None else now
    ends = [(e, k) for k, w in windows_of(s).items() if (e := blocked_until(w, now))] if s else []
    return (False, max(ends)[0] - now, max(ends)[1]) if ends else (True, 0, None)


def update_status(new, source, now=None):
    """merge {type: (used_pct, resets_at)} into the record and write it whole (os.replace). Kept from the old record: a window the new report
    does not name, a limit that a failed call named and whose reset time has not come, and a later reset time (another session's old figures)."""
    now = time.time() if now is None else now; old = read_status(); w = {k: v for k, v in windows_of(old).items() if v["used_pct"] is not None and (v["resets_at"] or (v["seen"] or 0) + RECHECK) > now}
    for k, (used, reset) in new.items():
        used, reset = number(used), stamp(reset)
        if used is None:
            continue
        if reset and reset > now + SPAN.get(k, 32 * 86400):
            reset = None
        was = w.get(k)
        if was and source == "statusline" and (was["source"] == "headless" and blocked_until(was, now) or (was["resets_at"] or 0) > (reset or 0) + 60):
            continue
        w[k] = dict(used_pct=used if not reset or reset > now else 0., resets_at=reset, source=source, seen=now)
    full = {k: e for k, v in w.items() if (e := blocked_until(v, now))}
    top = max(full, key=full.get) if full else max(w, key=lambda k: w[k]["used_pct"]) if w else None
    s = dict(available=not full, used_pct=w[top]["used_pct"] if top else None, resets_at=w[top]["resets_at"] if top else None, limit_type=top, updated_at=int(now), source=source, windows=w)
    if {k: {f: v[f] for f in ("used_pct", "resets_at")} for k, v in w.items()} == {k: {f: v[f] for f in ("used_pct", "resets_at")} for k, v in windows_of(old).items()} and now - (stamp(old.get("updated_at")) or 0) < 60:
        return old                                         # the status line runs often; the same figures are written once a minute
    os.makedirs(home(), exist_ok=True); tmp = f"{status_path()}.{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        json.dump(s, f, indent=1)
    for i in range(10):
        try:
            os.replace(tmp, status_path()); break
        except PermissionError:                            # Windows: somebody is reading it
            if i == 9:
                raise
            time.sleep(.03)
    return s


def clock(text, now, kind):
    """the reset time a limit message names, as Unix seconds, or None"""
    if m := re.search(r"(?:\||resets?_?at\W{1,4})(\d{10,13})\b", text, re.I):
        return stamp(m[1])
    if m := re.search(r"resets?(?:_?at)?\W{1,4}(\d{4}-\d\d-\d\dT[\d:.]+(?:Z|[+-]\d\d:?\d\d)?)", text, re.I):
        return stamp(m[1])
    if m := re.search(r"(?:resets?|try again|retry) (?:in|after) (?:(\d+) ?d\w*[ ,]*)?(?:(\d+) ?h\w*[ ,]*)?(?:(\d+) ?m\w*[ ,]*)?(?:(\d+) ?s\w*)?", text, re.I):
        n = sum(int(v or 0) * f for v, f in zip(m.groups(), (86400, 3600, 60, 1)))
        return now + n if n else None
    m = re.search(r"resets? (?:on |at )?(?:([A-Z][a-z]{2})[a-z]* (\d{1,2})(?:,? at|,)? )?(\d{1,2})(?::(\d\d))? ?([ap]m)?(?: \(([\w/+-]+)\))?", text, re.I)
    if not m or not (m[4] or m[5]):
        return None
    zone = None
    if m[6]:
        try:
            from zoneinfo import ZoneInfo
            zone = ZoneInfo(m[6])
        except Exception:                                  # no zone data on this PC: the message shows the PC's own zone
            pass
    here = dt.datetime.fromtimestamp(now, zone); h = int(m[3]) % 12 + 12 * (m[5].lower() == "pm") if m[5] else int(m[3])
    try:
        t = here.replace(hour=h, minute=int(m[4] or 0), second=0, microsecond=0)
        if m[1]:
            t = t.replace(month="jan feb mar apr may jun jul aug sep oct nov dec".split().index(m[1].lower()) + 1, day=int(m[2]))
            return (t if t.timestamp() > now - 30 * 86400 else t.replace(year=t.year + 1)).timestamp()
    except ValueError:
        return None
    if t.timestamp() <= now:
        t += dt.timedelta(days=1)
    return t.timestamp() - (86400 if kind == "five_hour" and t.timestamp() - now > SPAN["five_hour"] else 0)     # "resets 3pm" read at 3:01 pm


def parse_limit(text, now=None):
    """(limit type, reset time or None) if the output of a failed headless call is a usage or rate limit message, else None"""
    now = time.time() if now is None else now
    for line in re.sub(r"\x1b\[[0-9;]*m", "", text or "").splitlines():
        if len(line) > 2000 or not re.search(r"(usage|session|weekly|5-hour|rate|opus|sonnet|your)[ _]limit|limit reached|too many requests|\b429\b", line, re.I):
            continue
        low = line.lower()
        kind = ("model_weekly" if re.search(r"opus|sonnet|fable|seven_day_\w+", low) else "seven_day" if re.search(r"week|seven_day|7-day", low) else
                "rate_limit" if re.search(r"429|too many requests|rate_limit_error", low) else "five_hour")
        return kind, clock(line, now, kind)
    return None


def left(s):
    s = int(s) // 60 + 1; return f"{s // 1440} d {s % 1440 // 60} h" if s >= 1440 else f"{s // 60} h {s % 60:02d} min"


def status_line(now=None):
    now = time.time() if now is None else now; s = read_status(); ok, secs, kind = verdict(s, now); seen = stamp(s.get("updated_at"))
    r = [x[1] for x in rows()]; note = f"open packets {r.count('open')}, answers to read {r.count('answered')}, proposals to read {r.count('proposed')}"
    known = ", ".join(f"{k} {w['used_pct']:.0f} %" for k, w in windows_of(s).items() if w["used_pct"] is not None and (w["resets_at"] or now + 1) > now) if s else ""
    report = f"last report {left(now - seen)} ago from {s.get('source')}" if seen else "no report yet (status line hook not seen)"
    return (f"AVAILABLE; {known or 'use not known'}; " if ok else f"FALLBACK_TO_MAIN; back in {left(secs)} ({kind}, {time.strftime('%m-%d %H:%M', time.localtime(now + secs))}); ") + f"{report}; {note}"


# ---- innovation: blueprint check and graveyard (docs/plans/INNOVATION_PLAYBOOK.md) ----

FIELDS = dict(id_and_title=("id", "title"), target_bottleneck=("target", "gap"), thinking_move=("move",), exact_math_and_mechanism=("equation", "shapes", "fixes"),
              code_insertion_point_and_shipping=("insertion", "flag", "onnx", "bundle_mb", "latency_ms", "parity"), graveyard_clearance=("nearest", "difference"),
              falsifiable_prediction=("metric", "flight", "why"), discriminating_screen_2019_21=("data", "hours", "pass", "fail"))
MOVES = ("ASSUMPTION_DELETER", "EQUATION_IMPORTER", "CONFOUNDED_RESCUER")
CODES = ("KILL_GRAVEYARD", "KILL_SLOP", "KILL_POSTHOC_OR_BLOAT", "KILL_MATH_OR_LEAK", "KILL_UNTESTABLE")
KINDS = ("TRUE_DEAD_END", "HIDES_BACKUP", "SUPERSEDED", "KILLED_ON_PAPER")            # a CONFOUNDED_TEST can still be rescued: it stays in ideas.jsonl
EVIDENCE = ("repo", "handoff", "paper")                                              # paper = argued by the critic, not run
EMPTY = re.compile(r"(?i)(tbd|tba|todo|fixme|xxx|n/?a|none|null|unknown|later|same|yes|no|ok|see above|\W*)[\s.!?]*|.*(<[^<>\n]*\bFILL\b[^<>\n]*>|\b(TBD|TODO|FIXME)\b).*", re.S)
PRIVATE = re.compile(r"(?i)[a-z]:[\\/]+users[\\/]+\w|/(home|Users)/\w|[\w.+-]+@[\w-]+\.[a-z]{2,}|\b(hf_|ghp_|github_pat_|sk-)\w{12,}|BEGIN [A-Z ]*PRIVATE KEY")


def graveyard_path():
    return os.environ.get("GRAVEYARD") or os.path.join(ROOT, "docs", "ideas", "slop_graveyard.jsonl")


def jsonl(p):
    if not os.path.exists(p):
        return []
    with open(p, encoding="utf-8") as f:
        try:
            return [json.loads(l) for l in f if l.strip()]
        except ValueError as e:
            sys.exit(f"bridge: {os.path.basename(p)} holds a broken line ({e}); repair it first")


def parse_blueprint(text):
    """{field: {key: value}}: a heading that names the field, then `key: value` lines; further lines belong to the key above them"""
    out, field, key, fence = {}, None, None, False
    for l in text.splitlines():
        fence ^= l.lstrip().startswith("```")
        if not fence and (h := re.match(r"#{1,6}\s+(?:\d+[.)]?\s+)?`?(\w+)`?", l)):
            field, key = (h[1].lower() if h[1].lower() in FIELDS else None), None
            if field in out:
                sys.exit(f"bridge: field {field} appears twice; check one blueprint at a time")
            if field:
                out[field] = {}
            continue
        if not field:
            continue
        m = re.match(r"\s*(?:[-*]\s+)?[`*]*(\w+)[`*]*\s*:[`*]*\s*(.*)", l)
        if m and m[1].lower() in FIELDS[field]:
            key = m[1].lower(); out[field][key] = m[2]
        elif key:
            out[field][key] += "\n" + l
    return {f: {k: v.strip() for k, v in d.items()} for f, d in out.items()}


def check_blueprint(text):
    """what is wrong with a blueprint; [] = complete. It checks form and the hard limits only: whether the idea is any good is the critic's job"""
    b = parse_blueprint(text); bad = []; get = lambda f, k: b.get(f, {}).get(k, "")
    for f, keys in FIELDS.items():
        if f not in b:
            bad.append(f"{f}: heading missing"); continue
        bad += [f"{f}.{k}: missing or empty" for k in keys if EMPTY.fullmatch(get(f, k))]
    full = lambda f, k: not EMPTY.fullmatch(get(f, k))
    if full("id_and_title", "id"):
        i = get("id_and_title", "id").strip("` ")
        if not re.fullmatch(r"[a-z0-9][a-z0-9._-]+", i):
            bad.append("id_and_title.id: one lower-case slug")
        elif g := next((g for g in jsonl(graveyard_path()) if g["id"] == i), None):
            bad.append(f"id_and_title.id: {i} lies in the graveyard ({g['code']})")
    if full("target_bottleneck", "target"):
        known = {x["id"] for x in jsonl(os.path.join(ROOT, "docs", "ideas", "issues.jsonl"))}; said = set(re.findall(r"\biss\.\d+", get("target_bottleneck", "target")))
        if said - known:
            bad.append(f"target_bottleneck.target: unknown issue {', '.join(sorted(said - known))}")
    if full("target_bottleneck", "gap") and not re.search(r"\d", get("target_bottleneck", "gap")):
        bad.append("target_bottleneck.gap: give the measured numbers")
    if full("thinking_move", "move") and sum(m in get("thinking_move", "move") for m in MOVES) != 1:
        bad.append(f"thinking_move.move: exactly one of {', '.join(MOVES)}")
    if full("exact_math_and_mechanism", "equation") and "=" not in get("exact_math_and_mechanism", "equation"):
        bad.append("exact_math_and_mechanism.equation: no equation in it")
    if full("exact_math_and_mechanism", "fixes") and not re.match(r"\W*FIXES\b", get("exact_math_and_mechanism", "fixes")):
        bad.append("exact_math_and_mechanism.fixes: start with FIXES and prove it (a HIDES idea is a backup in plan row mr.77, not a blueprint)")
    c = "code_insertion_point_and_shipping"
    if full(c, "insertion"):
        spots = re.findall(r"([\w./-]+\.\w+):(\d+)(?:-(\d+))?", get(c, "insertion"))
        if not spots:
            bad.append(f"{c}.insertion: give file:line or file:line-line")
        for f, a, z in spots:
            p = os.path.join(ROOT, f)
            if f.startswith("/") or ".." in f.split("/") or not os.path.isfile(p):
                bad.append(f"{c}.insertion: no file {f}"); continue
            with open(p, encoding="utf-8", errors="replace") as h:
                n = sum(1 for _ in h)
            if not 1 <= int(a) <= int(z or a) <= n:
                bad.append(f"{c}.insertion: {f} has {n} lines")
    for f, k, top, word in ((c, "bundle_mb", 75, "whole bundle after the change, below 75 MB"), (c, "latency_ms", 250, "whole call after the change, 250 ms or less"),
                            ("discriminating_screen_2019_21", "hours", 1, "screen below 1 hour")):
        if full(f, k):
            m = re.match(r"[\s<=~`]*(\d*\.?\d+)", get(f, k)); v = float(m[1]) if m else math.inf
            if v > top or v == top and k != "latency_ms" and "<" not in get(f, k)[:m.end()]:
                bad.append(f"{f}.{k}: starts with a number; {word}")
    d = "discriminating_screen_2019_21"
    if full(d, "data") and (not re.search(r"2019|2020|2021", get(d, "data")) or re.search(r"202[2-9]", get(d, "data"))):
        bad.append(f"{d}.data: score on 2019-21 only")
    if full(d, "pass") and not re.search(r"\d", get(d, "pass")):
        bad.append(f"{d}.pass: a rule with a number")
    if PRIVATE.search(text):
        bad.append("text: holds a home path, an e-mail address or a token")
    return bad


def alike(text, n=3):
    """the graveyard entries that share most words with this text, for the critic to read"""
    words = lambda s: set(re.findall(r"[a-z][a-z0-9-]{4,}", s.lower())); w = words(text)
    r = sorted(((len(w & (v := words(f"{g['id']} {g['title']} {g['reason']}"))) / (len(v) + 1), g["id"], g["code"]) for g in jsonl(graveyard_path())), reverse=True)
    return [f"{i} ({c})" for s, i, c in r[:n] if s > 0]


def try_lock(p):
    """an open locked file, or None if another process holds it; the system frees it when the process ends"""
    f = open(p, "a+")
    try:
        try:
            import msvcrt
            f.seek(0); msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        except ImportError:
            import fcntl
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return f
    except OSError:
        f.close(); return None


def kill_idea(id, code, reason, salvage="", title="", kind="KILLED_ON_PAPER", evidence="paper", reopen="", source=""):
    """one new line in the graveyard: under a lock, the whole file is written beside the old one and swapped in"""
    r = dict(id=id.strip(), title=title.strip() or id.strip(), code=code, kind=kind, evidence=evidence, reason=reason.strip(), salvage=salvage.strip(), reopen_if=reopen.strip(),
             source=source.strip() or "bridge kill-idea, no source given", date=time.strftime("%Y-%m-%d"))
    if not re.fullmatch(r"[a-z0-9][a-z0-9._-]+", r["id"]):
        sys.exit("bridge: --id is one lower-case slug")
    if code not in CODES or kind not in KINDS or evidence not in EVIDENCE:
        sys.exit(f"bridge: code is one of {', '.join(CODES)}; kind one of {', '.join(KINDS)}; evidence one of {', '.join(EVIDENCE)}")
    if EMPTY.fullmatch(r["reason"]):
        sys.exit("bridge: say why it was killed (--reason)")
    if PRIVATE.search(" ".join(r.values())):
        sys.exit("bridge: the text holds a home path, an e-mail address or a token")
    p = graveyard_path(); os.makedirs(home(), exist_ok=True); end = time.time() + 20
    while (lock := try_lock(os.path.join(home(), "graveyard.lock"))) is None:
        if time.time() > end:
            sys.exit("bridge: the graveyard is locked by another process")
        time.sleep(.05)
    try:
        old = jsonl(p)
        if any(g["id"] == r["id"] for g in old):
            sys.exit(f"bridge: {r['id']} lies in the graveyard already")
        tmp = f"{p}.{os.getpid()}.tmp"
        with open(tmp, "w", encoding="utf-8", newline="\n") as f:
            f.writelines(json.dumps(g, ensure_ascii=False) + "\n" for g in old + [r])
        for i in range(10):
            try:
                os.replace(tmp, p); break
            except PermissionError:                        # Windows: somebody is reading it
                if i == 9:
                    raise
                time.sleep(.05)
        return len(old) + 1
    finally:
        lock.close()


def main(argv=None):
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); s = a.add_subparsers(dest="c", required=True)
    q = s.add_parser("create"); q.add_argument("--title", required=True); q.add_argument("--body"); q.add_argument("--file"); q.add_argument("--files", default="")
    q = s.add_parser("list"); q.add_argument("--all", action="store_true")
    q = s.add_parser("complete"); q.add_argument("n", type=int); q.add_argument("--body"); q.add_argument("--file")
    q = s.add_parser("propose"); q.add_argument("--title", required=True); q.add_argument("--body"); q.add_argument("--file")
    q = s.add_parser("archive"); q.add_argument("n"); s.add_parser("claude3-status")
    q = s.add_parser("claude3-limit"); q.add_argument("--body"); q.add_argument("--file"); q.add_argument("--exit-code", type=int, default=1)
    q = s.add_parser("check-blueprint"); q.add_argument("file")
    q = s.add_parser("kill-idea"); q.add_argument("--id", required=True); q.add_argument("--code", required=True, choices=CODES); q.add_argument("--reason", required=True)
    for k in ("salvage", "title", "reopen", "source"):
        q.add_argument(f"--{k}", default="")
    q.add_argument("--kind", choices=KINDS, default="KILLED_ON_PAPER"); q.add_argument("--evidence", choices=EVIDENCE, default="paper"); x = a.parse_args(argv)
    if x.c == "create":
        t = body(x)
        if not t.strip():
            sys.exit("bridge: give the question with --body or --file")
        print(path("inbox", create(x.title, t, [f for f in x.files.split(",") if f])))
    elif x.c == "list":
        print("\n".join(f"{n:03d}  {s:<9} {t}" for n, s, t in rows(x.all)) or "no open tasks")
    elif x.c == "complete":
        complete(x.n, body(x)); print(path("outbox", x.n))
    elif x.c == "propose":
        print(path("outbox", propose(x.title, body(x)), kind="proactive"))
    elif x.c == "claude3-status":
        print(status_line())
    elif x.c == "claude3-limit":
        hit = parse_limit(body(x)) if x.exit_code else None           # exit 0: the text is an answer, which may talk about limits
        if hit:
            update_status({hit[0]: (100, hit[1])}, "headless")
        print(status_line() if hit else "no usage limit in this output; nothing recorded")
    elif x.c == "check-blueprint":
        x.body = None
        try:
            t = body(x)
        except OSError as e:
            sys.exit(f"bridge: cannot read {x.file} ({e.strerror})")
        bad = check_blueprint(t)
        if near := alike(t):
            print("closest in the graveyard: " + ", ".join(near))
        if bad:
            sys.exit(f"INCOMPLETE, {len(bad)} to repair:\n" + "\n".join(f"- {b}" for b in bad))
        print("COMPLETE: 8 of 8 fields and the shipping checks are filled. Next: the Crucible, by the other agent.")
    elif x.c == "kill-idea":
        n = kill_idea(x.id, x.code, x.reason, x.salvage, x.title, x.kind, x.evidence, x.reopen, x.source); print(f"{x.id} buried ({x.code}); {n} in the graveyard")
    else:
        m = re.fullmatch(r"(?:(task|proactive)_)?(\d+)", x.n)
        if not m:
            sys.exit("bridge: archive takes N, task_N or proactive_N")
        archive(int(m[2]), m[1] or "task"); print(f"{m[1] or 'task'}_{int(m[2]):03d} archived")


if __name__ == "__main__":
    for f in (sys.stdin, sys.stdout):
        if hasattr(f, "reconfigure"):
            f.reconfigure(encoding="utf-8", errors="replace")
    main()
