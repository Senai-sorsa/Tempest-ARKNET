"""Checks every job of scripts/queue/queue.jsonl before the dispatcher is started. Starts no job and writes nothing.

usage: python scripts/queue/validate_queue.py [--queue FILE] [--no-parse]        exit 0 = all pass, 1 = the list of mismatches

(a) every script, config and input file is there, or an earlier job of its own chain makes it
(b) the arguments go through the script's real parser (its main block is run up to parse_args and stopped there), no shortened flag
(c) a train job names its artifact; every other job writes $OUT.json
(d) no id, output or artifact twice (the seeds' b5 names too), no broken, repeated or circular depends_on
(e) no TEMPEST_FINAL_GLOBAL, --confirm-test, holdout / locked path, or year after 2023; training and fits end at 2018 at the latest"""
import argparse, collections, concurrent.futures as cf, json, os, re, runpy, shlex, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FORBIDDEN = ("TEMPEST_FINAL_GLOBAL", "--confirm-test", "<locked-years>", "nexrad_nvw_t3", "STRAT_strat_v1", "s6_condition_eval", "holdout", "GRACE_SCALE",
             "dl_gruan", ".cdsapirc", "earthdata_token")
PATH = re.compile(r"^(?:data|models|configs|scripts|tests|tempest|tempest_arknet)(?:/[\w.\-+]+)*$")
OUTPUT = {"--out", "--model-out", "--table", "--stations", "--points"}         # --table: an output of `fit` only; --stations / --points: of `--step lso` only
FIXED = {"v3_s1194_joint_v5_judge.py": lambda a: len(a) == 6 or "needs 6 arguments",
         "v3_sl_step0_checks.py": lambda a: _sl(a)}                             # scripts without argparse: their own rule


def _sl(a):
    kinds = dict(sl01={"nearpause", "twoaxes", "belts"}, sl02={"tk"}, sl03={"scale", "covloss"}, sl04={"vmix", "var2", "vsea", "vmsea"}, sl05={"aexp", "asinc", "ssinc"})
    if len(a) < 2 or not re.fullmatch("sl0[1-7]", a[0]) or a[1].startswith("-"):
        return "usage: sl01..sl07 OUT"
    for x in a[2:]:
        if x.startswith("--kinds="):
            if not set(x[8:].split(",")) <= kinds.get(a[0], set()):
                return f"{x} is not a kind of {a[0]}"
        elif x not in ("--smoke", "--screen-only", "--subsets"):
            return f"unknown argument {x}"
    return True


def commands(j):
    """the job's simple commands: [(env words, words)], split at &&, redirections left in"""
    lex = shlex.shlex(j["cmd"].replace("$OUT", j["out"]), posix=True, punctuation_chars="&;|"); lex.whitespace_split = True; lex.commenters = ""
    out = [[]]
    for w in lex:
        if set(w) <= set("&;|"):
            out.append([])
        else:
            out[-1].append(w)
    res = []
    for c in out:
        n = next((i for i, w in enumerate(c) if not re.match(r"^\w+=", w)), len(c)); res.append((c[:n], c[n:]))
    return res


def target(c):
    """(kind, script file or module, its arguments) of a python command, else None"""
    if not c or not os.path.basename(c[0]).startswith("python"):
        return None
    i = 1
    while i < len(c) and c[i].startswith("-") and c[i] != "-m":
        i += 2 if c[i] in ("-W", "-X") else 1
    if i >= len(c):
        return None
    return ("module", c[i + 1], c[i + 2:]) if c[i] == "-m" else ("script", c[i], c[i + 1:])


def source(kind, name):
    return name if kind == "script" else name.replace(".", "/") + ".py"


# ---------- (b) the real parser ----------
class Parsed(BaseException):
    pass


def flags(p):
    f = set(p._option_string_actions)
    for a in p._actions:
        if isinstance(a, argparse._SubParsersAction):
            for q in a.choices.values():
                f |= flags(q)
    return f


def parse_worker():
    """stdin: {kind, name, args: {id: [...]}} -> last line of stdout {id: "" or the complaint}"""
    d = json.loads(sys.stdin.read()); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]; real, res, said = argparse.ArgumentParser.parse_args, {}, []

    def parse(self, args=None, namespace=None):
        given = sys.argv[1:] if args is None else list(args); real(self, args, namespace); known = flags(self)
        odd = [w for w in given if re.match(r"^--[a-z]", w) and w.split("=", 1)[0] not in known]
        raise Parsed(f"shortened or unknown: {odd}" if odd else "")
    argparse.ArgumentParser.parse_args = parse
    argparse.ArgumentParser.error = lambda self, m: (_ for _ in ()).throw(Parsed(m))
    for k, a in d["args"].items():
        try:
            if d["kind"] == "module":
                sys.argv = [d["name"], *a]; runpy.run_module(d["name"], run_name="__main__", alter_sys=False)
            else:
                sys.argv = [d["name"], *a]; runpy.run_path(d["name"], run_name="__main__")
            res[k] = "ended without reaching parse_args"
        except Parsed as e:
            res[k] = str(e)
        except BaseException as e:
            res[k] = f"{type(e).__name__}: {e}"[:300]
    print("\n@@" + json.dumps(res))


def parse_all(groups):
    env = {**os.environ, "CUDA_VISIBLE_DEVICES": "-1", "TEMPEST_RUNINFO": "0", "OMP_NUM_THREADS": "2", "PYTHONUTF8": "1", "PYTHONPATH": ROOT}

    def one(g):
        (kind, name), args = g
        r = subprocess.run([sys.executable, "-W", "ignore", os.path.abspath(__file__), "--worker"], input=json.dumps(dict(kind=kind, name=name, args=args)), capture_output=True,
                           text=True, encoding="utf8", cwd=ROOT, env=env, timeout=600)
        line = next((l for l in reversed(r.stdout.splitlines()) if l.startswith("@@")), None)
        return json.loads(line[2:]) if line else {k: f"the check itself failed: {r.stderr[-300:]}" for k in args}
    with cf.ThreadPoolExecutor(4) as ex:
        return [(i, m) for r in ex.map(one, groups.items()) for i, m in r.items() if m]


# ---------- all ----------
def check(jobs, parse=True):
    """-> [(job id, letter, what is wrong)]"""
    bad, ids, by = [], collections.Counter(j["id"] for j in jobs), {j["id"]: j for j in jobs}; groups = collections.defaultdict(dict)
    bad += [(k, "d", f"id used {n} times") for k, n in ids.items() if n > 1]
    made = collections.defaultdict(list)
    for j in jobs:
        for p in {j["out"], j.get("artifact")} - {None}:
            made[p.lower()].append(j["id"])
    bad += [(v[0], "d", f"{p} is written by {v}") for p, v in made.items() if len(v) > 1]
    mo = collections.defaultdict(list)

    def chain(i, seen):
        for d in by[i].get("depends_on") or []:
            if d in by and d not in seen:
                seen.add(d); chain(d, seen)
        return seen
    for j in jobs:
        i, dep = j["id"], j.get("depends_on") or []; say = lambda k, m: bad.append((i, k, m))
        for d in dep:
            if d not in by:
                say("d", f"depends on {d}, which is not in the queue")
        if len(set(dep)) < len(dep):
            say("d", "names a job twice in depends_on")
        up = chain(i, set())
        if i in up:
            say("d", "depends on itself in a circle"); up.discard(i)
        text = j["cmd"] + " " + json.dumps(j.get("env") or {})
        for f in FORBIDDEN:
            if f.lower() in text.lower():
                say("e", f"forbidden: {f}")
        upt = " ".join(by[u]["cmd"].replace("$OUT", by[u]["out"]) + " " + (by[u].get("artifact") or "") + " " + by[u]["out"] + ".json" for u in up); upt = set(re.split(r"[\s=]+", upt)) | {by[u]["out"] for u in up}
        cs = commands(j); fit = train = False; js = "$OUT.json" in j["cmd"]
        for _, c in cs:
            t = target(c)
            if t:
                kind, name, a = t; src = source(kind, name); base = os.path.basename(src)
                if name == "pytest":
                    for p in a:
                        if PATH.match(p) and not os.path.exists(os.path.join(ROOT, p)):
                            say("a", f"missing {p}")
                    continue
                if not os.path.exists(os.path.join(ROOT, src)):
                    say("a", f"missing script {src}"); continue
                if base in FIXED:
                    r = FIXED[base](a)
                    if r is not True:
                        say("b", r)
                    if base == "v3_sl_step0_checks.py":
                        js = True                                                # OUT is its second argument, it writes OUT.json
                else:
                    groups[(kind, name)][i] = a
                train |= name == "tempest.generator.train"; fit |= train or (a[:1] == ["fit"]) or name == "tempest.calibrate.balloon_cov"
            k = 0
            new = {w.split("=", 1)[1] for w in c if PATH.match(w.split("=")[0]) and "=" in w}      # IN=OUT pairs
            words = [x for w in c for x in w.split("=")] if t else c
            while k < len(words):
                w = words[k]; prev = words[k - 1] if k else ""
                own = w in new or prev in OUTPUT and (prev != "--table" or "fit" in words) and (prev not in ("--stations", "--points") or "lso" in words)
                if prev == "--model-out":
                    mo[w].append(i)
                if PATH.match(w) and not own and not w.startswith(j["out"]) and w != j.get("artifact") and not os.path.exists(os.path.join(ROOT, w)):
                    hit = w in upt or any(u.startswith(w + "/") or u.startswith(w + ".") or (u.count("/") > 2 and w.startswith(u + "/")) for u in upt) or any(w.startswith(by[u]["out"]) for u in up)
                    mine = any(w.startswith(words[q + 1]) for q, x in enumerate(words[:-1]) if x == "--out")
                    if not (hit or mine or w.replace(".json", "") == j["out"] or any(w.startswith(x + "/") for _, c2 in cs for x in c2)):
                        say("a", f"{w} is not there and no job of its chain names it")
                k += 1
            for k, w in enumerate(c):
                f = w.split("=")[0]
                if f in ("--years", "--max-year", "--last-year", "--min-year", "--first-year"):
                    ys = []
                    for x in c[k + 1:]:
                        if not re.fullmatch(r"\d{4}", x):
                            break
                        ys.append(int(x))
                    if not ys or max(ys) > 2023:
                        say("e", f"{f} {ys}")
                    elif f in ("--max-year", "--last-year") and fit and max(ys) > 2018:
                        say("e", f"fits on {f} {max(ys)}, screens fit to 2018")
        for y in re.findall(r"(?<!\d)(20(?:2[4-9]|3\d))(?!\d)", re.sub(r"docs/ideas/\w+?_2026-\d\d-\d\d/(?=[\w/]+\.py(?: |$))", "", j["cmd"])):  # the date in a script's own folder name is no data year
            say("e", f"names the year {y}")
        if train and not j.get("artifact"):
            say("c", "a train job without artifact")
        if not js and not j.get("artifact"):
            say("c", "writes no $OUT.json and has no artifact")
        if j.get("artifact") and j["artifact"].split("/")[-1].rsplit(".", 1)[0] not in re.sub(r"(rebuild_bench\.py cases .*--tag (\w+))", r"\1 \2_cases", j["cmd"]):   # cases --tag X writes X_cases.csv
            say("c", f"its command never names the artifact {j['artifact']}")
        if "v3_screen_score.py" in j["cmd"]:
            a = next(t[2] for _, c in cs if (t := target(c)))
            for f in ("--base", "--arm"):
                if f in a:
                    for w in a[a.index(f) + 1:]:
                        if w.startswith("--"):
                            break
                        n = os.path.basename(w).replace(".npz", ""); n = n if n.startswith(("b5_", "b5e_")) else "b5_" + n
                        if not any(os.path.basename(by[u].get("artifact") or "") == n + ".npz" for u in up) and not os.path.exists(os.path.join(ROOT, "data/kit/rebuild", n + ".npz")):
                            say("a", f"{f} {w}: no job of its chain makes {n}.npz")
    bad += [(v[0], "d", f"--model-out {k} is written by {v}") for k, v in mo.items() if len(v) > 1]
    return bad + ([(i, "b", m) for i, m in parse_all(groups)] if parse else []), dict(jobs=len(jobs), scripts=len(groups), parsed=sum(map(len, groups.values())))


if __name__ == "__main__":
    if sys.argv[1:] == ["--worker"]:
        parse_worker(); sys.exit()
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument("--queue", default=os.path.join(ROOT, "scripts", "queue", "queue.jsonl"))
    p.add_argument("--no-parse", action="store_true", help="skip (b), which loads every script once"); a = p.parse_args()
    with open(a.queue, encoding="utf8") as f:
        jobs = [json.loads(l) for l in f if l.strip()]
    bad, n = check(jobs, not a.no_parse); ko = {b[0] for b in bad}
    for i, k, m in sorted(set(bad)):
        print(f"({k}) {i}: {m}")
    print(f"{n['jobs'] - len(ko)} of {n['jobs']} jobs pass; {n['parsed']} command lines of {n['scripts']} scripts " + ("not put through the parsers" if a.no_parse else "put through the real parsers") + f"; {len(set(bad))} mismatches")
    sys.exit(bool(bad))
